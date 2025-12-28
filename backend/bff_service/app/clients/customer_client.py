import httpx
from fastapi import HTTPException
from app.config import settings

class CustomerClient:
    def __init__(self) -> None:
        self.base = settings.CUSTOMER_SERVICE_URL

    async def list_customers(
        self, company_id: str, search: str | None = None, active_only: bool = True, limit: int = 50
    ) -> list[dict]:
        url = f"{self.base}/v1/customers"
        params = {"company_id": company_id, "active_only": active_only, "limit": limit}
        if search:
            params["search"] = search

        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.get(url, params=params)
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"customer_service error: {r.status_code} {r.text}")
        return r.json()

    async def get_customer(self, company_id: str, qbo_customer_id: str) -> dict:
        url = f"{self.base}/v1/customers/{qbo_customer_id}"
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.get(url, params={"company_id": company_id})
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"customer_service error: {r.status_code} {r.text}")
        return r.json()

    async def sync_customers(self, company_id: str) -> dict:
        url = f"{self.base}/v1/sync/customers"
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(url, params={"company_id": company_id})
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"customer_service error: {r.status_code} {r.text}")
        return r.json()

    async def create_customer(
        self, company_id: str, display_name: str, email: str | None = None, phone: str | None = None
    ) -> dict:
        url = f"{self.base}/v1/customers"
        params = {"company_id": company_id, "display_name": display_name}
        if email:
            params["email"] = email
        if phone:
            params["phone"] = phone

        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(url, params=params)
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"customer_service error: {r.status_code} {r.text}")
        return r.json()

    async def clear_customers(self, company_id: str | None = None) -> dict:
        """Clear all customers from cache (or for a specific company)."""
        url = f"{self.base}/internal/clear-customers"
        params = {}
        if company_id:
            params["company_id"] = company_id
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.delete(url, params=params)
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"customer_service error: {r.status_code} {r.text}")
        return r.json()

