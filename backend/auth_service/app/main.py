from __future__ import annotations

from fastapi import FastAPI, Depends, HTTPException, Query, Header
from fastapi.responses import RedirectResponse, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone, timedelta

from app.config import settings
from app.db import Base, engine, get_db
from app.models import Company, QboToken
from app.crypto import enc, dec
from app.intuit import (
    fetch_discovery,
    sign_state,
    verify_state,
    exchange_code_for_tokens,
    refresh_tokens,
    compute_expires_at,
)

def require_internal_key(x_internal_api_key: str | None = Header(default=None)):
    if x_internal_api_key != settings.INTERNAL_API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")

SCOPES = "com.intuit.quickbooks.accounting openid profile email"

app = FastAPI(title="auth-service", version="0.1.0")

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@app.get("/health")
async def health():
    return {"ok": True}

@app.get("/v1/qbo/connect")
async def qbo_connect(
    company_id: str = Query(..., description="Your internal company UUID/string"),
    db: AsyncSession = Depends(get_db),
):
    # Ensure company exists
    c = await db.get(Company, company_id)
    if not c:
        c = Company(id=company_id, name="")
        db.add(c)
        await db.commit()

    disc = await fetch_discovery()

    state = sign_state({
        "company_id": company_id,
        "ts": int(datetime.now(timezone.utc).timestamp()),
    })

    # Intuit uses "state" and returns realmId in callback query string
    url = (
        f"{disc.authorization_endpoint}"
        f"?client_id={settings.INTUIT_CLIENT_ID}"
        f"&response_type=code"
        f"&scope={SCOPES.replace(' ', '%20')}"
        f"&redirect_uri={settings.INTUIT_REDIRECT_URI}"
        f"&state={state}"
    )
    return {"auth_url": url}

@app.get("/v1/qbo/callback")
async def qbo_callback(
    code: str | None = None,
    state: str | None = None,
    realmId: str | None = None,
    error: str | None = None,
    error_description: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    if error:
        raise HTTPException(status_code=400, detail={"error": error, "description": error_description})

    if not code or not state:
        raise HTTPException(status_code=400, detail="Missing code/state")

    try:
        payload = verify_state(state)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid state: {e}")

    company_id = payload["company_id"]

    disc = await fetch_discovery()
    token_json = await exchange_code_for_tokens(code, disc.token_endpoint)

    access_token = token_json["access_token"]
    refresh_token = token_json["refresh_token"]
    expires_at = compute_expires_at(token_json.get("expires_in", 3600))

    # Upsert tokens
    tok = await db.get(QboToken, company_id)
    if not tok:
        tok = QboToken(
            company_id=company_id,
            access_token_enc=enc(access_token),
            refresh_token_enc=enc(refresh_token),
            expires_at=expires_at,
            scope=token_json.get("scope", ""),
            token_type=token_json.get("token_type", "bearer"),
        )
        db.add(tok)
    else:
        tok.access_token_enc = enc(access_token)
        tok.refresh_token_enc = enc(refresh_token)
        tok.expires_at = expires_at
        tok.scope = token_json.get("scope", tok.scope)
        tok.token_type = token_json.get("token_type", tok.token_type)

    # Save realmId (the QBO company id) if provided
    if realmId:
        c = await db.get(Company, company_id)
        if c:
            c.qbo_realm_id = realmId

    await db.commit()

    return JSONResponse({
        "connected": True,
        "company_id": company_id,
        "realm_id": realmId,
        "expires_at": expires_at.isoformat(),
    })

@app.get("/internal/tokens/{company_id}")
async def internal_get_tokens(company_id: str, db: AsyncSession = Depends(get_db),
    _: None = Depends(require_internal_key)):
    """
    Internal endpoint for other services.
    Returns a *fresh* access_token + realm_id (refreshing if needed).
    """
    c = await db.get(Company, company_id)
    tok = await db.get(QboToken, company_id)
    if not c or not tok:
        raise HTTPException(status_code=404, detail="Company not connected to QBO")

    access_token = dec(tok.access_token_enc)
    refresh_token = dec(tok.refresh_token_enc)

    # Refresh if expiring in next 2 minutes
    now = datetime.now(timezone.utc)
    if tok.expires_at <= now + timedelta(minutes=2):
        disc = await fetch_discovery()
        token_json = await refresh_tokens(refresh_token, disc.token_endpoint)

        access_token = token_json["access_token"]
        # Intuit often rotates refresh tokens; store if present
        if "refresh_token" in token_json:
            refresh_token = token_json["refresh_token"]

        tok.access_token_enc = enc(access_token)
        tok.refresh_token_enc = enc(refresh_token)
        tok.expires_at = compute_expires_at(token_json.get("expires_in", 3600))
        tok.scope = token_json.get("scope", tok.scope)
        tok.token_type = token_json.get("token_type", tok.token_type)
        await db.commit()

    return {
        "company_id": company_id,
        "realm_id": c.qbo_realm_id,
        "access_token": access_token,
        "token_type": tok.token_type,
        "expires_at": tok.expires_at.isoformat(),
    }
    

