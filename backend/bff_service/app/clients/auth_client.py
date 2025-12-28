import httpx
from fastapi import HTTPException
from app.config import settings

class AuthClient:
    def __init__(self) -> None:
        self.base = settings.AUTH_SERVICE_URL
        self.key = settings.INTERNAL_API_KEY

    async def get_qbo_connect_url(self, company_id: str) -> dict:
        """Get QBO OAuth connection URL."""
        url = f"{self.base}/v1/qbo/connect"
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(url, params={"company_id": company_id})
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"auth_service error: {r.status_code} {r.text}")
        return r.json()

    async def handle_qbo_callback(
        self,
        code: str | None = None,
        state: str | None = None,
        realmId: str | None = None,
        error: str | None = None,
        error_description: str | None = None,
    ) -> dict:
        """Handle QBO OAuth callback."""
        url = f"{self.base}/v1/qbo/callback"
        params = {}
        if code:
            params["code"] = code
        if state:
            params["state"] = state
        if realmId:
            params["realmId"] = realmId
        if error:
            params["error"] = error
        if error_description:
            params["error_description"] = error_description

        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(url, params=params)
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"auth_service error: {r.status_code} {r.text}")
        return r.json()

    async def get_qbo_tokens(self, company_id: str) -> dict:
        url = f"{self.base}/internal/tokens/{company_id}"
        headers = {"X-Internal-Api-Key": self.key}
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.get(url, headers=headers)

        if r.status_code == 401:
            raise HTTPException(status_code=502, detail="auth_service unauthorized (check INTERNAL_API_KEY)")
        if r.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"auth_service error: {r.status_code} {r.text}")

        return r.json()
