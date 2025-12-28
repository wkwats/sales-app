import httpx
from app.config import settings

class CatalogError(RuntimeError): ...

async def get_item(company_id: str, qbo_item_id: str) -> dict:
    url = f"{settings.CATALOG_SERVICE_URL}/v1/items"
    params = {"company_id": company_id, "limit": 200}
    # (MVP) fetch list and filter; later we’ll add a /v1/items/{id} endpoint in catalog-service
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(url, params=params)
        if r.status_code != 200:
            raise CatalogError(f"catalog {r.status_code}: {r.text}")
        items = r.json()
    for it in items:
        if str(it["qbo_item_id"]) == str(qbo_item_id):
            return it
    raise CatalogError(f"Item not found in catalog: {qbo_item_id}")
