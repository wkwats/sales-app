import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timedelta
from app.db import Base

class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[str] = mapped_column(sa.Text, primary_key=True)  # UUID
    company_id: Mapped[str] = mapped_column(sa.Text, index=True)
    location_id: Mapped[str] = mapped_column(
        sa.Text, default="default", index=True
    )

    # Amount & Currency
    amount: Mapped[float] = mapped_column(sa.Float)
    currency: Mapped[str] = mapped_column(sa.Text, default="KES")

    # Payment Method & Flow Type
    method: Mapped[str] = mapped_column(
        sa.Text, default="MPESA_STK", index=True
    )  # MPESA_STK|MPESA_EQUITY_MANUAL|BANK_TRANSFER|CARD_PESAPAL
    flow_type: Mapped[str] = mapped_column(
        sa.Text, default="PUSH", index=True
    )  # PUSH|MANUAL
    
    # Status
    status: Mapped[str] = mapped_column(
        sa.Text, default="CREATED", index=True
    )  # CREATED|PENDING|CONFIRMED|FAILED|CANCELLED|EXPIRED

    # External Reference (links to sale/doc_number)
    external_ref: Mapped[str] = mapped_column(sa.Text, index=True)
    
    # Reference Code (for manual payments - what customer must use)
    reference_code: Mapped[str | None] = mapped_column(
        sa.Text, nullable=True, unique=True, index=True
    )

    # Customer Info
    customer_phone: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    customer_email: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    # Instructions (JSON for manual payments)
    instructions: Mapped[str | None] = mapped_column(sa.Text, nullable=True)  # JSON

    # Provider Fields (generic)
    provider: Mapped[str | None] = mapped_column(sa.Text, nullable=True)  # mpesa|pesapal|...
    provider_checkout_id: Mapped[str | None] = mapped_column(
        sa.Text, nullable=True, index=True
    )  # CheckoutRequestID, Pesapal order ID, etc.
    provider_txn_id: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    provider_receipt_no: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    
    # Payment URL (for Pesapal checkout links)
    payment_url: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    # M-PESA Specific Fields (legacy, can be migrated to provider_*)
    mpesa_checkout_request_id: Mapped[str | None] = mapped_column(
        sa.Text, nullable=True, unique=True, index=True
    )
    mpesa_merchant_request_id: Mapped[str | None] = mapped_column(
        sa.Text, nullable=True
    )
    mpesa_receipt_number: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    mpesa_result_code: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    mpesa_result_desc: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    # Manual Confirmation Fields
    confirmed_by: Mapped[str | None] = mapped_column(sa.Text, nullable=True)  # user_id/email
    confirmed_note: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True), nullable=True
    )
    
    # Expiration
    expires_at: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True), nullable=True, index=True
    )

    # Raw JSON for debugging/audit
    raw_initiate_json: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    raw_callback_json: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        onupdate=sa.func.now(),
    )

    __table_args__ = (
        sa.UniqueConstraint(
            "company_id",
            "location_id",
            "external_ref",
            "method",
            name="uq_payment_company_location_ref_method",
        ),
        sa.Index("ix_payments_status_created", "status", "created_at"),
        sa.Index("ix_payments_reference_code", "reference_code"),
    )

