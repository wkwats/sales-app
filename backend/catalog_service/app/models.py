import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from app.db import Base

class Item(Base):
    __tablename__ = "items"

    id: Mapped[str] = mapped_column(sa.Text, primary_key=True)  # local UUID or composite key; we'll use company_id:qbo_item_id
    company_id: Mapped[str] = mapped_column(sa.Text, index=True)

    qbo_item_id: Mapped[str] = mapped_column(sa.Text, index=True)
    sku: Mapped[str | None] = mapped_column(sa.Text, nullable=True, index=True)
    name: Mapped[str] = mapped_column(sa.Text, index=True)

    type: Mapped[str | None] = mapped_column(sa.Text, nullable=True)  # Inventory/Service/NonInventory
    unit_price: Mapped[float | None] = mapped_column(sa.Float, nullable=True)
    qty_on_hand: Mapped[float | None] = mapped_column(sa.Float, nullable=True)

    active: Mapped[bool] = mapped_column(sa.Boolean, default=True)
    income_account_ref: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    expense_account_ref: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    asset_account_ref: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    updated_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now())

    __table_args__ = (
        sa.UniqueConstraint("company_id", "qbo_item_id", name="uq_company_qbo_item"),
    )
