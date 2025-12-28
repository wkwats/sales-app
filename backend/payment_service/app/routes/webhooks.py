from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone

from app.db import get_db
from app.models import Payment
from app.schemas import PaymentStatus
from app.providers.mpesa_stub import MpesaStubProvider

router = APIRouter(prefix="/v1/webhooks", tags=["webhooks"])

mpesa_provider = MpesaStubProvider()


@router.post("/mpesa/stk")
async def mpesa_stk_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Handle M-PESA STK Push callback webhook.
    
    This endpoint receives callbacks from Safaricom M-PESA when payment status changes.
    In production, validate the callback signature for security.
    """
    try:
        payload = await request.json()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON payload: {str(e)}")
    
    # Parse M-PESA callback
    try:
        webhook_data = await mpesa_provider.handle_webhook(payload)
    except Exception as e:
        # Log error but return success to M-PESA (they'll retry)
        import sys
        print(f"[ERROR] Failed to process M-PESA webhook: {e}", file=sys.stderr)
        return {"ResultCode": 0, "ResultDesc": "Accepted"}
    
    # Find payment by CheckoutRequestID
    stk_callback = payload.get("Body", {}).get("stkCallback", {})
    checkout_request_id = stk_callback.get("CheckoutRequestID")
    
    if not checkout_request_id:
        return {"ResultCode": 0, "ResultDesc": "Accepted"}
    
    # Try to find payment by checkout_request_id (check both fields)
    payment = await db.execute(
        select(Payment).where(
            (Payment.mpesa_checkout_request_id == checkout_request_id) |
            (Payment.provider_checkout_id == checkout_request_id)
        )
    )
    payment = payment.scalars().first()
    
    if not payment:
        # Payment not found, but accept webhook (M-PESA will retry)
        return {"ResultCode": 0, "ResultDesc": "Accepted"}
    
    # Update payment based on webhook data
    payment.raw_callback_json = json.dumps(payload)
    
    if webhook_data.get("status") == "paid":
        payment.status = PaymentStatus.CONFIRMED.value
        payment.mpesa_receipt_number = webhook_data.get("receipt_number")
        payment.provider_receipt_no = webhook_data.get("receipt_number")
        payment.mpesa_result_code = webhook_data.get("result_code", 0)
        payment.mpesa_result_desc = webhook_data.get("result_desc")
        payment.confirmed_at = datetime.now(timezone.utc)
    elif webhook_data.get("status") == "failed":
        payment.status = PaymentStatus.FAILED.value
        payment.mpesa_result_code = webhook_data.get("result_code", 1)
        payment.mpesa_result_desc = webhook_data.get("result_desc", "Payment failed")
    
    await db.commit()
    
    # Return success to M-PESA
    return {"ResultCode": 0, "ResultDesc": "Accepted"}

