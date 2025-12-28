"""
M-PESA payment provider stub implementation.
This is a placeholder that simulates M-PESA behavior for development.
Replace with actual M-PESA Daraja API integration for production.
"""
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, Any
from app.providers.base import PaymentProvider
from app.config import settings

class MpesaStubProvider(PaymentProvider):
    """
    Stub implementation of M-PESA provider for development/testing.
    Simulates STK Push flow without actual M-PESA API calls.
    """
    
    def __init__(self):
        self.pending_payments: Dict[str, Dict[str, Any]] = {}
    
    async def initiate_payment(
        self,
        amount: float,
        currency: str,
        customer_phone: str | None,
        external_ref: str,
        metadata: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        """
        Simulate M-PESA STK Push initiation.
        In production, this would call the actual M-PESA Daraja API.
        """
        checkout_request_id = f"ws_CO_{uuid.uuid4().hex[:20]}"
        merchant_request_id = f"test_{uuid.uuid4().hex[:16]}"
        
        # Store pending payment for simulation
        self.pending_payments[checkout_request_id] = {
            "amount": amount,
            "phone": customer_phone,
            "external_ref": external_ref,
            "status": "pending",
            "created_at": datetime.now(timezone.utc),
        }
        
        # Simulate M-PESA response
        return {
            "CheckoutRequestID": checkout_request_id,
            "MerchantRequestID": merchant_request_id,
            "ResponseCode": "0",
            "ResponseDescription": "Success. Request accepted for processing",
            "CustomerMessage": "Success. Request accepted for processing",
        }
    
    async def check_status(
        self,
        provider_payment_id: str,
    ) -> Dict[str, Any]:
        """
        Check payment status.
        In production, this would query M-PESA API or use callback data.
        """
        payment = self.pending_payments.get(provider_payment_id)
        if not payment:
            return {
                "status": "not_found",
                "message": "Payment not found",
            }
        
        return {
            "status": payment["status"],
            "amount": payment["amount"],
            "phone": payment["phone"],
        }
    
    async def handle_webhook(
        self,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Handle M-PESA callback webhook.
        In production, this would validate signature and parse actual M-PESA callback.
        """
        # Simulate webhook parsing
        stk_callback = payload.get("Body", {}).get("stkCallback", {})
        
        checkout_request_id = stk_callback.get("CheckoutRequestID")
        result_code = stk_callback.get("ResultCode", 1)
        
        if checkout_request_id in self.pending_payments:
            payment = self.pending_payments[checkout_request_id]
            
            if result_code == 0:
                # Payment successful
                callback_metadata = stk_callback.get("CallbackMetadata", {})
                items = {item["Name"]: item["Value"] for item in callback_metadata.get("Item", [])}
                
                payment["status"] = "paid"
                payment["receipt_number"] = items.get("MpesaReceiptNumber")
                payment["transaction_date"] = items.get("TransactionDate")
                
                return {
                    "status": "paid",
                    "receipt_number": items.get("MpesaReceiptNumber"),
                    "result_code": result_code,
                    "result_desc": stk_callback.get("ResultDesc"),
                }
            else:
                # Payment failed
                payment["status"] = "failed"
                return {
                    "status": "failed",
                    "result_code": result_code,
                    "result_desc": stk_callback.get("ResultDesc"),
                }
        
        return {
            "status": "unknown",
            "result_code": result_code,
        }
    
    async def simulate_payment_success(
        self,
        checkout_request_id: str,
        receipt_number: str | None = None,
    ) -> bool:
        """
        Helper method to simulate successful payment (for testing).
        """
        if checkout_request_id in self.pending_payments:
            payment = self.pending_payments[checkout_request_id]
            payment["status"] = "paid"
            payment["receipt_number"] = receipt_number or f"RFT{uuid.uuid4().hex[:9].upper()}"
            return True
        return False

