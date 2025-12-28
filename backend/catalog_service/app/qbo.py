from __future__ import annotations
import httpx
from app.config import settings

class AuthServiceError(RuntimeError): ...
class QboError(RuntimeError): ...

async def get_qbo_access(company_id: str) -> dict:
    """
    Calls auth-service internal endpoint to get {access_token, realm_id}.
    """
    url = f"{settings.AUTH_SERVICE_URL}/internal/tokens/{company_id}"
    headers = {"X-Internal-Api-Key": settings.AUTH_SERVICE_INTERNAL_KEY}
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(url, headers=headers)
        if r.status_code != 200:
            raise AuthServiceError(f"auth-service {r.status_code}: {r.text}")
        return r.json()

async def qbo_query(realm_id: str, access_token: str, query: str) -> dict:
    """
    Executes QBO SQL-like query via /v3/company/{realmId}/query.
    """
    url = f"{settings.QBO_BASE_URL}/v3/company/{realm_id}/query"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/json",
    }
    params = {"query": query}
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(url, headers=headers, params=params)
        if r.status_code != 200:
            raise QboError(f"qbo {r.status_code}: {r.text}")
        return r.json()
