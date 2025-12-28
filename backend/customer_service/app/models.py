import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from app.db import Base

class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(sa.Text, primary_key=True)  # company_id:qbo_customer_id
    company_id: Mapped[str] = mapped_column(sa.Text, index=True)

    qbo_customer_id: Mapped[str] = mapped_column(sa.Text, index=True)
    display_name: Mapped[str] = mapped_column(sa.Text, index=True)
    company_name: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    given_name: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    family_name: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    email: Mapped[str | None] = mapped_column(sa.Text, nullable=True, index=True)
    phone: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    mobile: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    # Address fields
    bill_address_line1: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    bill_address_line2: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    bill_city: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    bill_state: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    bill_postal_code: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    bill_country: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    active: Mapped[bool] = mapped_column(sa.Boolean, default=True, index=True)
    balance: Mapped[float | None] = mapped_column(sa.Float, nullable=True)  # Total balance owed

    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        onupdate=sa.func.now(),
    )

    __table_args__ = (
        sa.UniqueConstraint("company_id", "qbo_customer_id", name="uq_company_qbo_customer"),
        sa.Index("ix_customers_company_display_name", "company_id", "display_name"),
    )

