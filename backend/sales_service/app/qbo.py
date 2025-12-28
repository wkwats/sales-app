from __future__ import annotations
import httpx
from app.config import settings

class AuthServiceError(RuntimeError): ...
class QboError(RuntimeError): ...

async def get_qbo_access(company_id: str) -> dict:
    url = f"{settings.AUTH_SERVICE_URL}/internal/tokens/{company_id}"
    headers = {"X-Internal-Api-Key": settings.AUTH_SERVICE_INTERNAL_KEY}
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(url, headers=headers)
        if r.status_code != 200:
            raise AuthServiceError(f"auth-service {r.status_code}: {r.text}")
        return r.json()

def _qbo_headers(token: str) -> dict:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }

async def qbo_get(realm_id: str, token: str, path: str, params: dict | None = None) -> dict:
    url = f"{settings.QBO_BASE_URL}/v3/company/{realm_id}{path}"
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(url, headers=_qbo_headers(token), params=(params or {"minorversion": "75"}))
        if r.status_code != 200:
            raise QboError(f"qbo {r.status_code}: {r.text}")
        return r.json()

async def qbo_post(realm_id: str, token: str, path: str, body: dict, params: dict | None = None) -> dict:
    url = f"{settings.QBO_BASE_URL}/v3/company/{realm_id}{path}"
    p = {"minorversion": "75"}
    if params:
        p.update(params)
    headers = _qbo_headers(token)
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(url, headers=headers, params=p, json=body)
        if r.status_code not in (200, 201):
            error_text = r.text
            try:
                error_json = r.json()
                error_text = str(error_json)
            except:
                pass
            raise QboError(f"qbo {r.status_code}: {error_text}")
        return r.json()

async def qbo_query(realm_id: str, token: str, query: str) -> dict:
    # Query endpoint is GET
    url = f"{settings.QBO_BASE_URL}/v3/company/{realm_id}/query"
    params = {"query": query, "minorversion": "75"}
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(url, headers=_qbo_headers(token), params=params)
        if r.status_code != 200:
            raise QboError(f"qbo {r.status_code}: {r.text}")
        return r.json()

async def ensure_customer(realm_id: str, token: str, display_name: str) -> str:
    # Escape single quotes for QBO query
    safe_name = display_name.replace("'", "\\'")

    q = f"SELECT * FROM Customer WHERE DisplayName = '{safe_name}' MAXRESULTS 1"
    payload = await qbo_query(realm_id, token, q)
    custs = (((payload.get("QueryResponse") or {}).get("Customer")) or [])
    if custs:
        return str(custs[0]["Id"])

    body = {"DisplayName": display_name}
    created = await qbo_post(realm_id, token, "/customer", body)
    return str(created["Customer"]["Id"])


async def get_undeposited_funds_account_id(realm_id: str, token: str) -> str | None:
    # Many sandbox companies have an "Undeposited Funds" account.
    q = "SELECT * FROM Account WHERE Name = 'Undeposited Funds' MAXRESULTS 1"
    payload = await qbo_query(realm_id, token, q)
    accts = (((payload.get("QueryResponse") or {}).get("Account")) or [])
    if accts:
        return str(accts[0]["Id"])
    return None


async def list_payment_methods(realm_id: str, token: str) -> list[dict]:
    """
    Fetch all active PaymentMethod entities from QBO.
    Returns list of payment methods with id, name, and active status.
    """
    q = "SELECT * FROM PaymentMethod WHERE Active = true"
    payload = await qbo_query(realm_id, token, q)
    methods = (((payload.get("QueryResponse") or {}).get("PaymentMethod")) or [])
    
    return [
        {
            "id": str(m.get("Id")),
            "name": m.get("Name", ""),
            "active": bool(m.get("Active", True)),
            "type": m.get("Type", ""),
        }
        for m in methods
    ]
