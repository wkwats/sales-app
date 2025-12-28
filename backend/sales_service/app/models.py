import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from app.db import Base


class Sale(Base):
    __tablename__ = "sales"

    __table_args__ = (
        sa.UniqueConstraint(
            "company_id",
            "location_id",
            "qbo_doc_number",
            name="uq_company_location_doc",
        ),
        sa.Index(
            "ix_sales_company_location",
            "company_id",
            "location_id",
        ),
    )

    id: Mapped[str] = mapped_column(sa.Text, primary_key=True)  # UUID

    company_id: Mapped[str] = mapped_column(sa.Text, index=True)
    location_id: Mapped[str] = mapped_column(
        sa.String(64),
        nullable=False,
        default="default",
        index=True,
    )

    status: Mapped[str] = mapped_column(
        sa.Text,
        default="pending",
        index=True,
    )  # pending | synced | failed

    total: Mapped[float] = mapped_column(sa.Float, default=0.0)

    qbo_salesreceipt_id: Mapped[str | None] = mapped_column(
        sa.Text,
        nullable=True,
        index=True,
    )
    qbo_doc_number: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    error: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    payload_json: Mapped[str] = mapped_column(sa.Text)
    qbo_response_json: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        onupdate=sa.func.now(),
    )


class PaymentMethod(Base):
    __tablename__ = "payment_methods"

    id: Mapped[str] = mapped_column(sa.Text, primary_key=True)  # company_id:qbo_payment_method_id
    company_id: Mapped[str] = mapped_column(sa.Text, index=True)
    qbo_payment_method_id: Mapped[str] = mapped_column(sa.Text, index=True)
    name: Mapped[str] = mapped_column(sa.Text, index=True)
    active: Mapped[bool] = mapped_column(sa.Boolean, default=True)
    type: Mapped[str | None] = mapped_column(sa.Text, nullable=True)  # CREDIT_CARD, NON_CREDIT_CARD, etc.
    
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        onupdate=sa.func.now(),
    )

    __table_args__ = (
        sa.UniqueConstraint("company_id", "qbo_payment_method_id", name="uq_company_qbo_payment_method"),
    )
