"""Business logic for Inventory catalog management and transactional stock adjustments."""

import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessValidationError, ConflictError, NotFoundError
from app.models.business_user import BusinessUser
from app.models.inventory_movement import InventoryMovement
from app.models.product import Product
from app.repositories.inventory_repository import InventoryRepository
from app.schemas.inventory import (
    InventoryMovementListResponse,
    InventoryMovementResponse,
    ProductCreate,
    ProductListResponse,
    ProductResponse,
    ProductSortField,
    ProductUpdate,
    SortOrder,
    StockAdjustmentRequest,
    StockAdjustmentResponse,
    StockStatus,
)


class InventoryService:
    """Enforces SKU uniqueness, stock invariants, and audit logging."""

    @staticmethod
    def list_products(
        db: Session,
        actor: BusinessUser,
        *,
        search: str | None = None,
        category: str | None = None,
        stock_status: StockStatus | None = None,
        sort_by: ProductSortField = "updated_at",
        sort_order: SortOrder = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> ProductListResponse:
        items, total, categories, summary = InventoryRepository.list_products(
            db,
            actor.business_id,
            search=search,
            category=category,
            stock_status=stock_status,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )
        return ProductListResponse(
            items=[ProductResponse.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=InventoryRepository.compute_total_pages(total, page_size),
            categories=categories,
            summary=summary,
        )

    @staticmethod
    def get_product(
        db: Session, actor: BusinessUser, product_id: uuid.UUID
    ) -> ProductResponse:
        product = InventoryRepository.get_product_by_id(db, actor.business_id, product_id)
        if product is None:
            raise NotFoundError("Product not found.")
        return ProductResponse.model_validate(product)

    @staticmethod
    def create_product(
        db: Session, actor: BusinessUser, payload: ProductCreate
    ) -> ProductResponse:
        existing = InventoryRepository.get_product_by_sku(db, actor.business_id, payload.sku)
        if existing is not None:
            raise ConflictError(f"A product with SKU '{payload.sku}' already exists.")

        product = Product(
            business_id=actor.business_id,
            name=payload.name,
            sku=payload.sku,
            category=payload.category,
            unit=payload.unit,
            purchase_price=payload.purchase_price,
            selling_price=payload.selling_price,
            stock_quantity=payload.stock_quantity,
            minimum_stock_level=payload.minimum_stock_level,
        )
        db.add(product)

        try:
            db.flush()
            if payload.stock_quantity > 0:
                movement = InventoryMovement(
                    business_id=actor.business_id,
                    product_id=product.id,
                    performed_by_user_id=actor.id,
                    movement_type="initial_stock",
                    quantity=payload.stock_quantity,
                    previous_stock=0,
                    new_stock=payload.stock_quantity,
                    reason="Initial stock recorded on product creation",
                )
                db.add(movement)
            db.commit()
            db.refresh(product)
        except IntegrityError as exc:
            db.rollback()
            raise ConflictError(f"A product with SKU '{payload.sku}' already exists.") from exc

        return ProductResponse.model_validate(product)

    @staticmethod
    def update_product(
        db: Session,
        actor: BusinessUser,
        product_id: uuid.UUID,
        payload: ProductUpdate,
    ) -> ProductResponse:
        product = InventoryRepository.get_product_by_id(db, actor.business_id, product_id)
        if product is None:
            raise NotFoundError("Product not found.")

        updates = payload.model_dump(exclude_unset=True)
        if "sku" in updates and updates["sku"] is not None:
            duplicate = InventoryRepository.get_product_by_sku(
                db,
                actor.business_id,
                updates["sku"],
                exclude_product_id=product.id,
            )
            if duplicate is not None:
                raise ConflictError(f"A product with SKU '{updates['sku']}' already exists.")

        for field, value in updates.items():
            setattr(product, field, value)

        try:
            db.commit()
            db.refresh(product)
        except IntegrityError as exc:
            db.rollback()
            raise ConflictError("Product update violated a uniqueness or validation constraint.") from exc

        return ProductResponse.model_validate(product)

    @staticmethod
    def delete_product(
        db: Session, actor: BusinessUser, product_id: uuid.UUID
    ) -> None:
        product = InventoryRepository.get_product_by_id(
            db, actor.business_id, product_id, for_update=True
        )
        if product is None:
            raise NotFoundError("Product not found.")

        if InventoryRepository.has_order_references(db, actor.business_id, product.id):
            raise ConflictError(
                "Cannot delete this product because it is referenced by existing orders."
            )

        if product.stock_quantity > 0:
            raise ConflictError(
                "Cannot delete a product with remaining stock. Record a stock-out adjustment to 0 first."
            )

        InventoryRepository.delete_movements_for_product(db, actor.business_id, product.id)
        db.delete(product)
        db.commit()

    @staticmethod
    def adjust_stock(
        db: Session,
        actor: BusinessUser,
        product_id: uuid.UUID,
        payload: StockAdjustmentRequest,
    ) -> StockAdjustmentResponse:
        product = InventoryRepository.get_product_by_id(
            db, actor.business_id, product_id, for_update=True
        )
        if product is None:
            raise NotFoundError("Product not found.")

        previous_stock = product.stock_quantity
        if payload.movement_type == "stock_in":
            new_stock = previous_stock + payload.quantity
        else:
            new_stock = previous_stock - payload.quantity
            if new_stock < 0:
                raise BusinessValidationError(
                    f"Insufficient stock: available {previous_stock}, requested deduction {payload.quantity}."
                )

        product.stock_quantity = new_stock
        movement = InventoryMovement(
            business_id=actor.business_id,
            product_id=product.id,
            performed_by_user_id=actor.id,
            movement_type=payload.movement_type,
            quantity=payload.quantity,
            previous_stock=previous_stock,
            new_stock=new_stock,
            reason=payload.reason,
        )
        db.add(movement)
        db.commit()
        db.refresh(product)
        db.refresh(movement)

        return StockAdjustmentResponse(
            product=ProductResponse.model_validate(product),
            movement=InventoryMovementResponse.model_validate(movement),
        )

    @staticmethod
    def list_movements(
        db: Session,
        actor: BusinessUser,
        product_id: uuid.UUID,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> InventoryMovementListResponse:
        product = InventoryRepository.get_product_by_id(db, actor.business_id, product_id)
        if product is None:
            raise NotFoundError("Product not found.")

        items, total = InventoryRepository.list_movements(
            db, actor.business_id, product_id, page=page, page_size=page_size
        )
        return InventoryMovementListResponse(
            items=[InventoryMovementResponse.model_validate(m) for m in items],
            total=total,
            page=page,
            page_size=page_size,
        )
