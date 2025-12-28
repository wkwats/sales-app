from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import base64
import hashlib
import hmac
import json
import secrets
import httpx

from app.config import settings

@dataclass
class DiscoveryDoc:
    authorization_endpoint: str
    token_endpoint: str
    revocation_endpoint: str | None

async def fetch_discovery() -> DiscoveryDoc:
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(settings.INTUIT_DISCOVERY_URL, headers={"Accept": "application/json"})
        r.raise_for_status()
        d = r.json()
    return DiscoveryDoc(
        authorization_endpoint=d["authorization_endpoint"],
        token_endpoint=d["token_endpoint"],
        revocation_endpoint=d.get("revocation_endpoint"),
    )

def sign_state(payload: dict) -> str:
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    sig = hmac.new(settings.AUTH_STATE_SECRET.encode(), raw, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=") + "." + base64.urlsafe_b64encode(sig).decode().rstrip("=")

def verify_state(state: str) -> dict:
    raw_b64, sig_b64 = state.split(".", 1)
    raw = base64.urlsafe_b64decode(raw_b64 + "==")
    sig = base64.urlsafe_b64decode(sig_b64 + "==")
    expected = hmac.new(settings.AUTH_STATE_SECRET.encode(), raw, hashlib.sha256).digest()
    if not hmac.compare_digest(sig, expected):
        raise ValueError("invalid state signature")
    return json.loads(raw.decode())

def make_pkce():
    # Optional but nice: PKCE for public clients; still fine for server-side apps.
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    return verifier, challenge

async def exchange_code_for_tokens(code: str, token_endpoint: str):
    auth = (settings.INTUIT_CLIENT_ID, settings.INTUIT_CLIENT_SECRET)
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": settings.INTUIT_REDIRECT_URI,
    }
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(token_endpoint, data=data, auth=auth)
        r.raise_for_status()
        return r.json()

async def refresh_tokens(refresh_token: str, token_endpoint: str):
    auth = (settings.INTUIT_CLIENT_ID, settings.INTUIT_CLIENT_SECRET)
    data = {"grant_type": "refresh_token", "refresh_token": refresh_token}
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(token_endpoint, data=data, auth=auth)
        r.raise_for_status()
        return r.json()

def compute_expires_at(expires_in: int) -> datetime:
    return datetime.now(timezone.utc) + timedelta(seconds=int(expires_in))
