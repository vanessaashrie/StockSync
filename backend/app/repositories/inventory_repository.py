"""Repository layer for tenant-scoped Product and InventoryMovement queries."""

import math
import uuid

from sqlalchemy import asc, case, delete, desc, func, or_, select
from sqlalchemy.orm import Session

from app.models.inventory_movement import InventoryMovement
from app.models.order import OrderItem
from app.models.product import Product
from app.schemas.inventory import InventorySummary, ProductSortField, SortOrder, StockStatus

SORT_COLUMN_MAP = {
    "name": Product.name,
    "sku": Product.sku,
    "category": Product.category,
    "purchase_price": Product.purchase_price,
    "selling_price": Product.selling_price,
    "stock_quantity": Product.stock_quantity,
    "updated_at": Product.updated_at,
}


class InventoryRepository:
    """Encapsulates all SQLAlchemy queries for products and stock movements."""

    @staticmethod
    def list_products(
        db: Session,
        business_id: uuid.UUID,
        *,
        search: str | None = None,
        category: str | None = None,
        stock_status: StockStatus | None = None,
        sort_by: ProductSortField = "updated_at",
        sort_order: SortOrder = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Product], int, list[str], InventorySummary]:
        filters = [Product.business_id == business_id, Product.is_active.is_(True)]

        if search:
            pattern = f"%{search.strip()}%"
            filters.append(or_(Product.name.ilike(pattern), Product.sku.ilike(pattern)))

        if category:
            filters.append(Product.category == category.strip())

        if stock_status == "out_of_stock":
            filters.append(Product.stock_quantity <= 0)
        elif stock_status == "low_stock":
            filters.append(
                Product.stock_quantity > 0,
            )
            filters.append(Product.stock_quantity <= Product.minimum_stock_level)
        elif stock_status == "in_stock":
            filters.append(Product.stock_quantity > Product.minimum_stock_level)
            filters.append(Product.stock_quantity > 0)

        total = db.execute(select(func.count()).select_from(Product).where(*filters)).scalar_one()

        sort_column = SORT_COLUMN_MAP[sort_by]
        order_expr = asc(sort_column) if sort_order == "asc" else desc(sort_column)

        offset = (page - 1) * page_size
        items = list(
            db.execute(
                select(Product)
                .where(*filters)
                .order_by(order_expr, asc(Product.name))
                .offset(offset)
                .limit(page_size)
            )
            .scalars()
            .all()
        )

        categories = list(
            db.execute(
                select(Product.category)
                .where(
                    Product.business_id == business_id,
                    Product.is_active.is_(True),
                    Product.category.is_not(None),
                )
                .distinct()
                .order_by(asc(Product.category))
            )
            .scalars()
            .all()
        )

        summary_row = db.execute(
            select(
                func.count(Product.id).label("total_products"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                (Product.stock_quantity > 0)
                                & (Product.stock_quantity > Product.minimum_stock_level),
                                1,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("in_stock_count"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                (Product.stock_quantity > 0)
                                & (Product.stock_quantity <= Product.minimum_stock_level),
                                1,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("low_stock_count"),
                func.coalesce(
                    func.sum(case((Product.stock_quantity <= 0, 1), else_=0)),
                    0,
                ).label("out_of_stock_count"),
            ).where(Product.business_id == business_id, Product.is_active.is_(True))
        ).one()

        summary = InventorySummary(
            total_products=int(summary_row.total_products or 0),
            in_stock_count=int(summary_row.in_stock_count or 0),
            low_stock_count=int(summary_row.low_stock_count or 0),
            out_of_stock_count=int(summary_row.out_of_stock_count or 0),
        )

        return items, int(total), [c for c in categories if c], summary

    @staticmethod
    def compute_total_pages(total: int, page_size: int) -> int:
        return max(1, math.ceil(total / page_size)) if total > 0 else 1

    @staticmethod
    def get_product_by_id(
        db: Session,
        business_id: uuid.UUID,
        product_id: uuid.UUID,
        *,
        for_update: bool = False,
    ) -> Product | None:
        stmt = select(Product).where(
            Product.id == product_id,
            Product.business_id == business_id,
            Product.is_active.is_(True),
        )
        if for_update:
            stmt = stmt.with_for_update()
        return db.execute(stmt).scalar_one_or_none()

    @staticmethod
    def get_product_by_sku(
        db: Session,
        business_id: uuid.UUID,
        sku: str,
        *,
        exclude_product_id: uuid.UUID | None = None,
    ) -> Product | None:
        stmt = select(Product).where(
            Product.business_id == business_id,
            func.upper(Product.sku) == sku.strip().upper(),
        )
        if exclude_product_id is not None:
            stmt = stmt.where(Product.id != exclude_product_id)
        return db.execute(stmt).scalar_one_or_none()

    @staticmethod
    def has_order_references(
        db: Session, business_id: uuid.UUID, product_id: uuid.UUID
    ) -> bool:
        count = db.execute(
            select(func.count())
            .select_from(OrderItem)
            .where(
                OrderItem.business_id == business_id,
                OrderItem.product_id == product_id,
            )
        ).scalar_one()
        return int(count) > 0

    @staticmethod
    def delete_movements_for_product(
        db: Session, business_id: uuid.UUID, product_id: uuid.UUID
    ) -> None:
        db.execute(
            delete(InventoryMovement).where(
                InventoryMovement.business_id == business_id,
                InventoryMovement.product_id == product_id,
            )
        )

    @staticmethod
    def list_movements(
        db: Session,
        business_id: uuid.UUID,
        product_id: uuid.UUID,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[InventoryMovement], int]:
        filters = [
            InventoryMovement.business_id == business_id,
            InventoryMovement.product_id == product_id,
        ]
        total = db.execute(
            select(func.count()).select_from(InventoryMovement).where(*filters)
        ).scalar_one()

        offset = (page - 1) * page_size
        items = list(
            db.execute(
                select(InventoryMovement)
                .where(*filters)
                .order_by(desc(InventoryMovement.created_at))
                .offset(offset)
                .limit(page_size)
            )
            .scalars()
            .all()
        )
        return items, int(total)
