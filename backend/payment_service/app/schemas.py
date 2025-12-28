from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
from enum import Enum

# Enums
class PaymentMethod(str, Enum):
    MPESA_STK = "MPESA_STK"
    QBO_MANUAL = "QBO_MANUAL"  # Generic QBO payment method (Cash, Check, Credit Card, etc.)
    # Deprecated methods (keeping for backwards compatibility)
    MPESA_EQUITY_MANUAL = "MPESA_EQUITY_MANUAL"
    BANK_TRANSFER = "BANK_TRANSFER"
    CARD_PESAPAL = "CARD_PESAPAL"

class FlowType(str, Enum):
    PUSH = "PUSH"
    MANUAL = "MANUAL"

class PaymentStatus(str, Enum):
    CREATED = "CREATED"
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"

# Request Schemas
class CreatePaymentIn(BaseModel):
    company_id: str
    location_id: str = "default"
    amount: float = Field(..., gt=0, description="Payment amount")
    currency: str = Field(default="KES", description="Currency code")
    external_ref: str = Field(..., description="Reference to sale/doc_number")
    method: Literal[
        "MPESA_STK",
        "QBO_MANUAL",
        "MPESA_EQUITY_MANUAL",
        "BANK_TRANSFER",
        "CARD_PESAPAL"
    ] = Field(default="MPESA_STK", description="Payment method")
    customer_phone: Optional[str] = Field(None, description="Customer phone number (required for M-PESA)")
    customer_email: Optional[str] = Field(None, description="Customer email (for Pesapal)")
    qbo_payment_method_id: Optional[str] = Field(None, description="QBO PaymentMethod.Id when method is QBO_MANUAL")
    idempotency_key: Optional[str] = Field(None, description="Idempotency key")

class ConfirmPaymentIn(BaseModel):
    confirmed_by: str = Field(..., description="User ID or email of person confirming")
    confirmed_note: Optional[str] = Field(None, description="Optional note about confirmation")
    receipt_no: Optional[str] = Field(None, description="Receipt number if available")
    amount_received: Optional[float] = Field(None, description="Amount received (if different)")

# Response Schemas
class PaymentInstructions(BaseModel):
    """Instructions for manual payment methods"""
    title: str
    steps: list[str]
    business_number: Optional[str] = None
    account_number: Optional[str] = None
    bank_name: Optional[str] = None
    account_name: Optional[str] = None
    branch: Optional[str] = None
    reference: Optional[str] = None

class PaymentOut(BaseModel):
    payment_id: str
    status: str
    method: str
    flow_type: str
    amount: float
    currency: str
    external_ref: str
    reference_code: Optional[str] = None
    customer_phone: Optional[str] = None
    customer_email: Optional[str] = None
    instructions: Optional[PaymentInstructions] = None
    payment_url: Optional[str] = None
    checkout_id: Optional[str] = None  # provider_checkout_id
    expires_at: Optional[datetime] = None
    confirmed_at: Optional[datetime] = None
    provider_info: Optional[dict] = None  # Provider-specific info
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

class CreatePaymentOut(BaseModel):
    """Response when creating/initiating a payment"""
    payment_id: str
    status: str
    method: str
    flow_type: str
    instructions: Optional[PaymentInstructions] = None
    payment_url: Optional[str] = None
    checkout_id: Optional[str] = None
    reference_code: Optional[str] = None
    expires_at: Optional[datetime] = None

