import httpx
from fastapi import HTTPException
from app.config import settings

class PaymentClient:
    def __init__(self) -> None:
        self.base = settings.PAYMENT_SERVICE_URL

    async def create_payment(self, payload: dict) -> dict:
        """Create a payment intent."""
        url = f"{self.base}/v1/payments"
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(url, json=payload)
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"payment_service error: {r.status_code} {r.text}")
        return r.json()

    async def get_payment(self, payment_id: str) -> dict:
        """Get payment status."""
        url = f"{self.base}/v1/payments/{payment_id}"
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.get(url)
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"payment_service error: {r.status_code} {r.text}")
        return r.json()

    async def confirm_payment(self, payment_id: str, payload: dict) -> dict:
        """Manually confirm a payment."""
        url = f"{self.base}/v1/payments/{payment_id}/confirm"
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(url, json=payload)
        # Pass through 400 errors (like "already confirmed") as-is instead of converting to 502
        if r.status_code >= 500:
            raise HTTPException(status_code=502, detail=f"payment_service error: {r.status_code} {r.text}")
        if r.status_code >= 400:
            # For 4xx errors, pass them through with original status
            try:
                error_detail = r.json()
            except:
                error_detail = {"detail": r.text}
            raise HTTPException(status_code=r.status_code, detail=error_detail.get("detail", r.text))
        return r.json()

    async def list_payments(
        self, company_id: str, status: str | None = None, method: str | None = None, limit: int = 50
    ) -> list[dict]:
        """List payments."""
        url = f"{self.base}/v1/payments"
        params = {"company_id": company_id, "limit": limit}
        if status:
            params["status"] = status
        if method:
            params["method"] = method
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.get(url, params=params)
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"payment_service error: {r.status_code} {r.text}")
        return r.json()

