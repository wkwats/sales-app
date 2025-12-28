import httpx
from fastapi import HTTPException
from app.config import settings

class CatalogClient:
    def __init__(self) -> None:
        self.base = settings.CATALOG_SERVICE_URL

    async def list_items(self, company_id: str, limit: int = 50) -> list[dict]:
        url = f"{self.base}/v1/items"
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.get(url, params={"company_id": company_id, "limit": limit})
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"catalog_service error: {r.status_code} {r.text}")
        return r.json()

    async def sync_items(self, company_id: str) -> dict:
        url = f"{self.base}/v1/sync/items"
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(url, params={"company_id": company_id})
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"catalog_service error: {r.status_code} {r.text}")
        return r.json()

    async def clear_items(self, company_id: str | None = None) -> dict:
        """Clear all items from cache (or for a specific company)."""
        url = f"{self.base}/internal/clear-items"
        params = {}
        if company_id:
            params["company_id"] = company_id
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.delete(url, params=params)
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"catalog_service error: {r.status_code} {r.text}")
        return r.json()
