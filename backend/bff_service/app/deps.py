from fastapi import Header, HTTPException
from pydantic import BaseModel

class RequestIdentity(BaseModel):
    company_id: str
    user_id: str | None = None
    role: str | None = None

async def get_identity(
    x_company_id: str | None = Header(default=None, alias="X-Company-Id"),
) -> RequestIdentity:
    """
    DEV MODE:
      Frontend sends X-Company-Id: demo-company-1
    Later:
      Replace with Authorization Bearer JWT validation / Auth.js session verification.
    """
    if not x_company_id:
        raise HTTPException(status_code=401, detail="Missing X-Company-Id header")
    return RequestIdentity(company_id=x_company_id)
