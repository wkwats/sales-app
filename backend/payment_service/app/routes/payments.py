from __future__ import annotations

import uuid
import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone

from app.db import get_db
from app.models import Payment
from app.schemas import (
    CreatePaymentIn,
    PaymentOut,
    CreatePaymentOut,
    ConfirmPaymentIn,
    PaymentMethod,
    FlowType,
    PaymentStatus,
    PaymentInstructions,
)
from app.providers.mpesa_stub import MpesaStubProvider
from app.utils import generate_reference_code, calculate_expires_at, format_phone_number

router = APIRouter(prefix="/v1/payments", tags=["payments"])

# Initialize provider (in production, use factory pattern)
mpesa_provider = MpesaStubProvider()

# Payment method to flow type mapping
METHOD_FLOW_MAP = {
    PaymentMethod.MPESA_STK: FlowType.PUSH,
    PaymentMethod.QBO_MANUAL: FlowType.MANUAL,
    PaymentMethod.MPESA_EQUITY_MANUAL: FlowType.MANUAL,
    PaymentMethod.BANK_TRANSFER: FlowType.MANUAL,
    PaymentMethod.CARD_PESAPAL: FlowType.PUSH,
}

# Expiration times (in minutes) per method
EXPIRATION_MINUTES: dict[PaymentMethod, int] = {
    PaymentMethod.MPESA_STK: 5,
    PaymentMethod.QBO_MANUAL: 60,  # QBO methods (Cash, Check, etc.)
    PaymentMethod.MPESA_EQUITY_MANUAL: 30,
    PaymentMethod.BANK_TRANSFER: 60,
    PaymentMethod.CARD_PESAPAL: 15,
}


def generate_instructions_mpesa_equity(
    reference_code: str, amount: float, business_number: str = "247247"
) -> PaymentInstructions:
    """Generate instructions for M-PESA → Equity manual payment."""
    return PaymentInstructions(
        title="Pay via M-PESA to Equity",
        steps=[
            "Go to M-PESA",
            "Select Lipa na M-PESA",
            "Select Paybill",
            f"Enter Business Number: {business_number}",
            f"Enter Account Number: {reference_code}",
            f"Enter Amount: {amount:.2f}",
            "Enter your M-PESA PIN",
            "Wait for confirmation SMS",
        ],
        business_number=business_number,
        account_number=reference_code,
        reference=reference_code,
    )


def generate_instructions_bank_transfer(
    reference_code: str,
    amount: float,
    bank_name: str = "Equity Bank",
    account_name: str = "Your Business Ltd",
    account_number: str = "01XXXXXXXXX",
    branch: str = "Westlands",
) -> PaymentInstructions:
    """Generate instructions for bank transfer."""
    return PaymentInstructions(
        title="Direct bank transfer",
        bank_name=bank_name,
        account_name=account_name,
        account_number=account_number,
        branch=branch,
        reference=reference_code,
        steps=[
            f"Transfer exactly {amount:.2f} KES to the account above",
            f"Use reference: {reference_code}",
            "Complete the transfer via your bank app or branch",
            "Share the confirmation slip if requested",
        ],
    )


@router.post("", response_model=CreatePaymentOut)
async def create_payment(
    body: CreatePaymentIn,
    db: AsyncSession = Depends(get_db),
):
    """
    Create and initiate a payment (supports all payment methods).
    
    For PUSH methods: initiates payment immediately
    For MANUAL methods: generates reference code and instructions
    """
    payment_id = str(uuid.uuid4())
    try:
        method = PaymentMethod(body.method)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid payment method: {body.method}. Valid methods: {[m.value for m in PaymentMethod]}"
        )
    flow_type = METHOD_FLOW_MAP[method]
    
    # Check for duplicate payment (idempotency)
    existing = await db.execute(
        select(Payment).where(
            Payment.company_id == body.company_id,
            Payment.location_id == body.location_id,
            Payment.external_ref == body.external_ref,
            Payment.method == body.method,
        )
    )
    existing_payment = existing.scalars().first()
    if existing_payment:
        # Return existing payment
        instructions = None
        if existing_payment.instructions:
            instructions = PaymentInstructions(**json.loads(existing_payment.instructions))
        
        return CreatePaymentOut(
            payment_id=existing_payment.id,
            status=existing_payment.status,
            method=existing_payment.method,
            flow_type=existing_payment.flow_type,
            instructions=instructions,
            payment_url=existing_payment.payment_url,
            checkout_id=existing_payment.provider_checkout_id,
            reference_code=existing_payment.reference_code,
            expires_at=existing_payment.expires_at,
        )
    
    # Validate required fields based on method
    if method in [PaymentMethod.MPESA_STK, PaymentMethod.MPESA_EQUITY_MANUAL]:
        if not body.customer_phone:
            raise HTTPException(
                status_code=400, detail="customer_phone is required for M-PESA methods"
            )
    
    # Generate reference code for manual methods
    reference_code = None
    instructions = None
    checkout_id = None
    payment_url = None
    
    if flow_type == FlowType.MANUAL:
        reference_code = generate_reference_code()
        
        if method == PaymentMethod.QBO_MANUAL:
            # QBO payment methods don't need specific instructions
            # The reference will be entered by the user and used in the sales receipt
            instructions = PaymentInstructions(
                title="Complete Payment",
                steps=[
                    f"Complete payment using your selected method (amount: {body.amount:.2f} KES)",
                    "Enter the payment reference number below",
                    "Click 'Mark Payment as Confirmed' when payment is received",
                ],
                reference=reference_code,
            )
        elif method == PaymentMethod.MPESA_EQUITY_MANUAL:
            instructions = generate_instructions_mpesa_equity(
                reference_code, body.amount
            )
        elif method == PaymentMethod.BANK_TRANSFER:
            instructions = generate_instructions_bank_transfer(
                reference_code, body.amount
            )
    
    # Initiate payment for PUSH methods
    raw_response = {}
    if flow_type == FlowType.PUSH:
        if method == PaymentMethod.MPESA_STK:
            try:
                formatted_phone = format_phone_number(body.customer_phone)
                mpesa_response = await mpesa_provider.initiate_payment(
                    amount=body.amount,
                    currency=body.currency,
                    customer_phone=formatted_phone,
                    external_ref=body.external_ref,
                )
                checkout_id = mpesa_response.get("CheckoutRequestID")
                # Store full response for later
                raw_response = mpesa_response
            except Exception as e:
                raise HTTPException(
                    status_code=502, detail=f"Failed to initiate M-PESA STK Push: {str(e)}"
                )
        # CARD_PESAPAL would be handled here in the future
    
    # Add QBO payment method ID to raw response for tracking
    if body.qbo_payment_method_id:
        if raw_response and raw_response != {}:
            raw_response["qbo_payment_method_id"] = body.qbo_payment_method_id
        else:
            raw_response = {"qbo_payment_method_id": body.qbo_payment_method_id}
    
    # Calculate expiration
    expiration_minutes = EXPIRATION_MINUTES.get(method, 30)
    expires_at = calculate_expires_at(expiration_minutes)
    
    # Set provider field
    provider_value = None
    if method == PaymentMethod.MPESA_STK or method == PaymentMethod.MPESA_EQUITY_MANUAL:
        provider_value = "mpesa"
    elif method == PaymentMethod.CARD_PESAPAL:
        provider_value = "pesapal"
    
    # Create payment record
    payment = Payment(
        id=payment_id,
        company_id=body.company_id,
        location_id=body.location_id,
        amount=body.amount,
        currency=body.currency,
        method=body.method,
        flow_type=flow_type.value,
        status=PaymentStatus.PENDING.value,
        external_ref=body.external_ref,
        reference_code=reference_code,
        customer_phone=body.customer_phone,
        customer_email=body.customer_email,
        instructions=json.dumps(instructions.model_dump()) if instructions else None,
        provider=provider_value,
        provider_checkout_id=checkout_id,
        payment_url=payment_url,
        expires_at=expires_at,
        raw_initiate_json=json.dumps({
            **(raw_response if raw_response and raw_response != {} else {}),
            "method": body.method,
            "flow_type": flow_type.value,
            "qbo_payment_method_id": body.qbo_payment_method_id if body.qbo_payment_method_id else None,
        }),
    )
    
    # Store M-PESA checkout ID in legacy field for STK
    if method == PaymentMethod.MPESA_STK and checkout_id:
        payment.mpesa_checkout_request_id = checkout_id
        payment.mpesa_merchant_request_id = raw_response.get("MerchantRequestID") if raw_response and raw_response != {} else None
    
    db.add(payment)
    await db.commit()
    await db.refresh(payment)
    
    return CreatePaymentOut(
        payment_id=payment.id,
        status=payment.status,
        method=payment.method,
        flow_type=payment.flow_type,
        instructions=instructions,
        payment_url=payment.payment_url,
        checkout_id=payment.provider_checkout_id,
        reference_code=payment.reference_code,
        expires_at=payment.expires_at,
    )


@router.get("/{payment_id}", response_model=PaymentOut)
async def get_payment(
    payment_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get payment status by payment_id."""
    payment = await db.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    # Parse instructions if present
    instructions = None
    if payment.instructions:
        try:
            instructions = PaymentInstructions(**json.loads(payment.instructions))
        except:
            pass
    
    # Build provider info
    provider_info = {}
    if payment.method == PaymentMethod.MPESA_STK.value:
        provider_info = {
            "checkout_request_id": payment.mpesa_checkout_request_id or payment.provider_checkout_id,
            "merchant_request_id": payment.mpesa_merchant_request_id,
            "receipt_number": payment.mpesa_receipt_number or payment.provider_receipt_no,
            "result_code": payment.mpesa_result_code,
            "result_desc": payment.mpesa_result_desc,
        }
    
    return PaymentOut(
        payment_id=payment.id,
        status=payment.status,
        method=payment.method,
        flow_type=payment.flow_type,
        amount=payment.amount,
        currency=payment.currency,
        external_ref=payment.external_ref,
        reference_code=payment.reference_code,
        customer_phone=payment.customer_phone,
        customer_email=payment.customer_email,
        instructions=instructions,
        payment_url=payment.payment_url,
        checkout_id=payment.provider_checkout_id,
        expires_at=payment.expires_at,
        confirmed_at=payment.confirmed_at,
        provider_info=provider_info if provider_info else None,
        created_at=payment.created_at,
        updated_at=payment.updated_at,
    )


@router.post("/{payment_id}/confirm", response_model=PaymentOut)
async def confirm_payment(
    payment_id: str,
    body: ConfirmPaymentIn,
    db: AsyncSession = Depends(get_db),
):
    """
    Manually confirm a payment (for MANUAL flow types).
    
    Requires admin/cashier authentication (add auth middleware in production).
    """
    payment = await db.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    if payment.flow_type != FlowType.MANUAL.value:
        raise HTTPException(
            status_code=400,
            detail="Manual confirmation only allowed for MANUAL flow type payments",
        )
    
    if payment.status == PaymentStatus.CONFIRMED.value:
        raise HTTPException(status_code=400, detail="Payment already confirmed")
    
    if payment.status in [PaymentStatus.CANCELLED.value, PaymentStatus.EXPIRED.value]:
        raise HTTPException(
            status_code=400, detail=f"Cannot confirm payment with status: {payment.status}"
        )
    
    # Update payment
    payment.status = PaymentStatus.CONFIRMED.value
    payment.confirmed_by = body.confirmed_by
    payment.confirmed_note = body.confirmed_note
    payment.confirmed_at = datetime.now(timezone.utc)
    
    if body.receipt_no:
        payment.provider_receipt_no = body.receipt_no
    
    if body.amount_received:
        # Store original amount and received amount difference if needed
        payment.amount = body.amount_received
    
    await db.commit()
    await db.refresh(payment)
    
    # Return updated payment
    instructions = None
    if payment.instructions:
        try:
            instructions = PaymentInstructions(**json.loads(payment.instructions))
        except:
            pass
    
    return PaymentOut(
        payment_id=payment.id,
        status=payment.status,
        method=payment.method,
        flow_type=payment.flow_type,
        amount=payment.amount,
        currency=payment.currency,
        external_ref=payment.external_ref,
        reference_code=payment.reference_code,
        customer_phone=payment.customer_phone,
        customer_email=payment.customer_email,
        instructions=instructions,
        payment_url=payment.payment_url,
        checkout_id=payment.provider_checkout_id,
        expires_at=payment.expires_at,
        confirmed_at=payment.confirmed_at,
        provider_info=None,
        created_at=payment.created_at,
        updated_at=payment.updated_at,
    )


@router.get("", response_model=list[PaymentOut])
async def list_payments(
    company_id: str = Query(...),
    location_id: str | None = Query(None),
    status: str | None = Query(None),
    method: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List payments with optional filters."""
    stmt = select(Payment).where(Payment.company_id == company_id)
    
    if location_id:
        stmt = stmt.where(Payment.location_id == location_id)
    if status:
        stmt = stmt.where(Payment.status == status)
    if method:
        stmt = stmt.where(Payment.method == method)
    
    stmt = stmt.order_by(Payment.created_at.desc()).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()
    
    result = []
    for r in rows:
        instructions = None
        if r.instructions:
            try:
                instructions = PaymentInstructions(**json.loads(r.instructions))
            except:
                pass
        
        provider_info = {}
        if r.method == PaymentMethod.MPESA_STK.value:
            provider_info = {
                "checkout_request_id": r.mpesa_checkout_request_id or r.provider_checkout_id,
                "receipt_number": r.mpesa_receipt_number or r.provider_receipt_no,
            }
        
        result.append(
            PaymentOut(
                payment_id=r.id,
                status=r.status,
                method=r.method,
                flow_type=r.flow_type,
                amount=r.amount,
                currency=r.currency,
                external_ref=r.external_ref,
                reference_code=r.reference_code,
                customer_phone=r.customer_phone,
                customer_email=r.customer_email,
                instructions=instructions,
                payment_url=r.payment_url,
                checkout_id=r.provider_checkout_id,
                expires_at=r.expires_at,
                confirmed_at=r.confirmed_at,
                provider_info=provider_info if provider_info else None,
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
        )
    
    return result
