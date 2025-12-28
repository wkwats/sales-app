import httpx
from fastapi import HTTPException
from app.config import settings

class SalesClient:
    def __init__(self) -> None:
        self.base = settings.SALES_SERVICE_URL

    async def create_sale(self, payload: dict) -> dict:
        url = f"{self.base}/v1/sales"
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(url, json=payload)
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"sales_service error: {r.status_code} {r.text}")
        return r.json()

    async def list_sales(self, company_id: str, limit: int = 50, location_id: str | None = None) -> list[dict]:
        url = f"{self.base}/v1/sales"
        params = {"company_id": company_id, "limit": limit}
        # If your sales_service later adds location filter, we'll pass it through.
        if location_id:
            params["location_id"] = location_id
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.get(url, params=params)
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"sales_service error: {r.status_code} {r.text}")
        return r.json()

    async def list_payment_methods(self, company_id: str) -> list[dict]:
        """Fetch payment methods from local cache."""
        url = f"{self.base}/v1/payment-methods"
        params = {"company_id": company_id}
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.get(url, params=params)
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"sales_service error: {r.status_code} {r.text}")
        return r.json()

    async def sync_payment_methods(self, company_id: str) -> dict:
        """Sync payment methods from QBO."""
        url = f"{self.base}/v1/sync/payment-methods"
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(url, params={"company_id": company_id})
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"sales_service error: {r.status_code} {r.text}")
        return r.json()
