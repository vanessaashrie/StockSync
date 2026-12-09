"""Business logic for Retailer directory, validation, and profile financials."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.business_user import BusinessUser
from app.models.retailer import Retailer
from app.repositories.retailer_repository import RetailerRepository
from app.schemas.retailer import (
    BalanceStatusFilter,
    RetailerActivityItem,
    RetailerCreate,
    RetailerListResponse,
    RetailerOrderHistoryItem,
    RetailerPaymentHistoryItem,
    RetailerProfileResponse,
    RetailerResponse,
    RetailerSortField,
    RetailerSummary,
    RetailerUnpaidOrderItem,
    RetailerUpdate,
    SortOrder,
)


def _to_retailer_response(
    retailer: Retailer,
    *,
    total_purchases: Decimal = Decimal("0.00"),
    total_payments_received: Decimal = Decimal("0.00"),
    outstanding_balance: Decimal = Decimal("0.00"),
    last_order_date: datetime | None = None,
) -> RetailerResponse:
    return RetailerResponse(
        id=retailer.id,
        business_id=retailer.business_id,
        shop_name=retailer.shop_name,
        owner_name=retailer.owner_name,
        phone_number=retailer.phone_number,
        email=retailer.email,
        address=retailer.address,
        total_purchases=total_purchases,
        total_payments_received=total_payments_received,
        outstanding_balance=outstanding_balance,
        last_order_date=last_order_date,
        is_active=retailer.is_active,
        created_at=retailer.created_at,
        updated_at=retailer.updated_at,
    )


class RetailerService:
    """Enforces retailer uniqueness, tenant isolation, and backend financial calculations."""

    @staticmethod
    def list_retailers(
        db: Session,
        actor: BusinessUser,
        *,
        search: str | None = None,
        balance_status: BalanceStatusFilter = "all",
        sort_by: RetailerSortField = "shop_name",
        sort_order: SortOrder = "asc",
        page: int = 1,
        page_size: int = 20,
    ) -> RetailerListResponse:
        rows, total, summary_tuple = RetailerRepository.list_retailers(
            db,
            actor.business_id,
            search=search,
            balance_status=balance_status,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )

        items = [
            _to_retailer_response(
                retailer,
                total_purchases=total_purchases,
                total_payments_received=total_payments,
                outstanding_balance=outstanding_balance,
                last_order_date=last_order_date,
            )
            for retailer, total_purchases, total_payments, outstanding_balance, last_order_date in rows
        ]

        summary = RetailerSummary(
            total_retailers=summary_tuple[0],
            retailers_with_balance=summary_tuple[1],
            total_purchases=summary_tuple[2],
            total_outstanding=summary_tuple[3],
        )

        return RetailerListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=RetailerRepository.compute_total_pages(total, page_size),
            summary=summary,
        )

    @staticmethod
    def create_retailer(
        db: Session, actor: BusinessUser, payload: RetailerCreate
    ) -> RetailerResponse:
        existing = RetailerRepository.get_retailer_by_phone(
            db, actor.business_id, payload.phone_number
        )
        if existing is not None:
            raise ConflictError(
                f"A retailer with phone number '{payload.phone_number}' already exists."
            )

        retailer = Retailer(
            business_id=actor.business_id,
            shop_name=payload.shop_name,
            owner_name=payload.owner_name,
            phone_number=payload.phone_number,
            email=payload.email,
            address=payload.address,
        )
        db.add(retailer)
        try:
            db.commit()
            db.refresh(retailer)
        except IntegrityError as exc:
            db.rollback()
            raise ConflictError(
                f"A retailer with phone number '{payload.phone_number}' already exists."
            ) from exc

        return _to_retailer_response(retailer)

    @staticmethod
    def get_retailer_profile(
        db: Session, actor: BusinessUser, retailer_id: uuid.UUID
    ) -> RetailerProfileResponse:
        retailer = RetailerRepository.get_retailer_by_id(
            db, actor.business_id, retailer_id
        )
        if retailer is None:
            raise NotFoundError("Retailer not found.")

        total_purchases, payments_received, outstanding, confirmed_count, last_order_date = (
            RetailerRepository.get_retailer_financials(
                db, actor.business_id, retailer.id
            )
        )
        orders = RetailerRepository.list_retailer_orders(
            db, actor.business_id, retailer.id
        )
        payments = RetailerRepository.list_retailer_payments(
            db, actor.business_id, retailer.id
        )
        unpaid_order_rows = RetailerRepository.list_unpaid_confirmed_orders(
            db, actor.business_id, retailer.id
        )

        order_history = [
            RetailerOrderHistoryItem(
                id=order.id,
                order_number=order.order_number,
                status=order.status,
                source=order.source,
                total_amount=Decimal(str(order.total_amount)).quantize(Decimal("0.01")),
                created_at=order.created_at,
            )
            for order in orders
        ]

        unpaid_orders = [
            RetailerUnpaidOrderItem(
                order_id=order.id,
                order_number=order.order_number,
                status=order.status,
                total_amount=Decimal(str(order.total_amount)).quantize(Decimal("0.01")),
                paid_amount=paid_amount,
                remaining_due=remaining_due,
                created_at=order.created_at,
            )
            for order, paid_amount, remaining_due in unpaid_order_rows
        ]

        payment_history = [
            RetailerPaymentHistoryItem(
                id=p.id,
                order_id=p.order_id,
                order_number=p.order.order_number if p.order else None,
                amount=Decimal(str(p.amount)).quantize(Decimal("0.01")),
                method=p.payment_method,
                reference=p.reference_id,
                payment_date=p.payment_date,
                received_at=p.created_at,
            )
            for p in payments
        ]

        activity: list[RetailerActivityItem] = [
            RetailerActivityItem(
                id=f"order-{order.id}",
                event_type="order_created",
                title=f"Order {order.order_number} ({order.status.replace('_', ' ')})",
                description=f"Total INR {Decimal(str(order.total_amount)).quantize(Decimal('0.01'))} via {order.source}",
                timestamp=order.created_at,
            )
            for order in orders[:10]
        ]
        for p in payments[:10]:
            target = f" for {p.order.order_number}" if p.order else ""
            activity.append(
                RetailerActivityItem(
                    id=f"payment-{p.id}",
                    event_type="payment_received",
                    title=f"Payment received ({p.payment_method.replace('_', ' ').upper()})",
                    description=f"INR {Decimal(str(p.amount)).quantize(Decimal('0.01'))}{target}",
                    timestamp=p.created_at,
                )
            )
        activity.append(
            RetailerActivityItem(
                id=f"retailer-created-{retailer.id}",
                event_type="retailer_created",
                title="Retailer profile created",
                description=f"{retailer.shop_name} registered with {retailer.phone_number}",
                timestamp=retailer.created_at,
            )
        )
        activity.sort(key=lambda item: item.timestamp, reverse=True)

        return RetailerProfileResponse(
            retailer=_to_retailer_response(
                retailer,
                total_purchases=total_purchases,
                total_payments_received=payments_received,
                outstanding_balance=outstanding,
                last_order_date=last_order_date,
            ),
            order_count=confirmed_count,
            order_history=order_history,
            unpaid_orders=unpaid_orders,
            payment_history=payment_history,
            recent_activity=activity,
        )

    @staticmethod
    def update_retailer(
        db: Session,
        actor: BusinessUser,
        retailer_id: uuid.UUID,
        payload: RetailerUpdate,
    ) -> RetailerResponse:
        retailer = RetailerRepository.get_retailer_by_id(
            db, actor.business_id, retailer_id
        )
        if retailer is None:
            raise NotFoundError("Retailer not found.")

        updates = payload.model_dump(exclude_unset=True)
        if "phone_number" in updates and updates["phone_number"] is not None:
            duplicate = RetailerRepository.get_retailer_by_phone(
                db,
                actor.business_id,
                updates["phone_number"],
                exclude_retailer_id=retailer.id,
            )
            if duplicate is not None:
                raise ConflictError(
                    f"A retailer with phone number '{updates['phone_number']}' already exists."
                )

        for field, value in updates.items():
            setattr(retailer, field, value)

        try:
            db.commit()
            db.refresh(retailer)
        except IntegrityError as exc:
            db.rollback()
            raise ConflictError(
                "Retailer update violated a uniqueness or validation constraint."
            ) from exc

        total_purchases, payments_received, outstanding, _, last_order_date = (
            RetailerRepository.get_retailer_financials(
                db, actor.business_id, retailer.id
            )
        )
        return _to_retailer_response(
            retailer,
            total_purchases=total_purchases,
            total_payments_received=payments_received,
            outstanding_balance=outstanding,
            last_order_date=last_order_date,
        )

    @staticmethod
    def delete_retailer(
        db: Session, actor: BusinessUser, retailer_id: uuid.UUID
    ) -> None:
        retailer = RetailerRepository.get_retailer_by_id(
            db, actor.business_id, retailer_id
        )
        if retailer is None:
            raise NotFoundError("Retailer not found.")

        if RetailerRepository.has_orders(db, actor.business_id, retailer.id):
            raise ConflictError(
                "Cannot delete this retailer because they have existing order records."
            )
        if RetailerRepository.has_payments(db, actor.business_id, retailer.id):
            raise ConflictError(
                "Cannot delete this retailer because they have existing payment records."
            )

        db.delete(retailer)
        db.commit()
