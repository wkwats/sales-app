from fastapi import FastAPI, Depends, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.deps import get_identity, RequestIdentity
from app.clients.auth_client import AuthClient
from app.clients.catalog_client import CatalogClient
from app.clients.sales_client import SalesClient
from app.clients.customer_client import CustomerClient
from app.clients.payment_client import PaymentClient

app = FastAPI(title="bff-service", version="0.1.0")

# CORS for Next.js dev
origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

auth_client = AuthClient()
catalog_client = CatalogClient()
sales_client = SalesClient()
customer_client = CustomerClient()
payment_client = PaymentClient()

@app.get("/health")
async def health():
    return {"ok": True, "service": "bff"}

# --- QBO OAuth ---
@app.get("/api/qbo/connect")
async def api_qbo_connect(identity: RequestIdentity = Depends(get_identity)):
    """Get QBO OAuth connection URL."""
    return await auth_client.get_qbo_connect_url(identity.company_id)

@app.get("/api/qbo/callback")
async def api_qbo_callback(
    code: str | None = Query(None),
    state: str | None = Query(None),
    realmId: str | None = Query(None),
    error: str | None = Query(None),
    error_description: str | None = Query(None),
):
    """Handle QBO OAuth callback."""
    return await auth_client.handle_qbo_callback(code, state, realmId, error, error_description)

# --- Catalog ---
@app.get("/api/items")
async def api_list_items(
    identity: RequestIdentity = Depends(get_identity),
    limit: int = Query(50, ge=1, le=200),
):
    return await catalog_client.list_items(identity.company_id, limit=limit)

@app.post("/api/catalog/sync")
async def api_sync_items(identity: RequestIdentity = Depends(get_identity)):
    return await catalog_client.sync_items(identity.company_id)

@app.post("/api/qbo/sync")
async def api_sync_qbo(identity: RequestIdentity = Depends(get_identity)):
    """
    Unified sync endpoint: syncs all QBO data that uses QBO as source of truth.
    Syncs: Items (Catalog), Customers, Payment Methods
    """
    results = {}
    errors = []
    
    # Sync items
    try:
        results["items"] = await catalog_client.sync_items(identity.company_id)
    except Exception as e:
        errors.append(f"Items sync failed: {str(e)}")
        results["items"] = {"error": str(e)}
    
    # Sync customers
    try:
        results["customers"] = await customer_client.sync_customers(identity.company_id)
    except Exception as e:
        errors.append(f"Customers sync failed: {str(e)}")
        results["customers"] = {"error": str(e)}
    
    # Sync payment methods
    try:
        results["payment_methods"] = await sales_client.sync_payment_methods(identity.company_id)
    except Exception as e:
        errors.append(f"Payment methods sync failed: {str(e)}")
        results["payment_methods"] = {"error": str(e)}
    
    return {
        "company_id": identity.company_id,
        "results": results,
        "errors": errors,
        "success": len(errors) == 0,
    }

@app.delete("/api/catalog/clear")
async def api_clear_items(
    identity: RequestIdentity = Depends(get_identity),
    all_companies: bool = Query(False, description="Clear items for all companies (admin only)"),
):
    """
    Clear cached items from database.
    If all_companies=False, only clears items for the current company.
    """
    company_id = None if all_companies else identity.company_id
    return await catalog_client.clear_items(company_id)

# --- Customers ---
@app.get("/api/customers")
async def api_list_customers(
    identity: RequestIdentity = Depends(get_identity),
    search: str | None = Query(None),
    active_only: bool = Query(True),
    limit: int = Query(50, ge=1, le=200),
):
    """List customers with optional search."""
    return await customer_client.list_customers(
        identity.company_id, search=search, active_only=active_only, limit=limit
    )

@app.get("/api/customers/{qbo_customer_id}")
async def api_get_customer(
    qbo_customer_id: str,
    identity: RequestIdentity = Depends(get_identity),
):
    """Get a specific customer by QBO customer ID."""
    return await customer_client.get_customer(identity.company_id, qbo_customer_id)

@app.post("/api/customers/sync")
async def api_sync_customers(identity: RequestIdentity = Depends(get_identity)):
    """Sync customers from QBO."""
    return await customer_client.sync_customers(identity.company_id)

@app.post("/api/customers")
async def api_create_customer(
    body: dict,
    identity: RequestIdentity = Depends(get_identity),
):
    """
    Create a customer in QBO.
    Body: { "display_name": "...", "email": "...", "phone": "..." }
    """
    display_name = body.get("display_name")
    if not display_name:
        raise HTTPException(status_code=400, detail="display_name is required")
    return await customer_client.create_customer(
        identity.company_id,
        display_name,
        email=body.get("email"),
        phone=body.get("phone"),
    )

@app.delete("/api/customers/clear")
async def api_clear_customers(
    identity: RequestIdentity = Depends(get_identity),
    all_companies: bool = Query(False, description="Clear customers for all companies (admin only)"),
):
    """Clear cached customers from database."""
    company_id = None if all_companies else identity.company_id
    return await customer_client.clear_customers(company_id)

# --- Payments ---
@app.post("/api/payments")
async def api_create_payment(
    body: dict,
    identity: RequestIdentity = Depends(get_identity),
):
    """
    Create a payment intent.
    Body: {
      "amount": 290.0,
      "currency": "KES",
      "external_ref": "POS-0001",
      "method": "MPESA_STK",
      "customer_phone": "254712345678",
      "location_id": "default"
    }
    """
    payload = dict(body)
    payload["company_id"] = identity.company_id
    payload.setdefault("location_id", "default")
    return await payment_client.create_payment(payload)

@app.get("/api/payments/{payment_id}")
async def api_get_payment(
    payment_id: str,
    identity: RequestIdentity = Depends(get_identity),
):
    """Get payment status."""
    return await payment_client.get_payment(payment_id)

@app.post("/api/payments/{payment_id}/confirm")
async def api_confirm_payment(
    payment_id: str,
    body: dict,
    identity: RequestIdentity = Depends(get_identity),
):
    """Manually confirm a payment."""
    return await payment_client.confirm_payment(payment_id, body)

@app.get("/api/payments")
async def api_list_payments(
    identity: RequestIdentity = Depends(get_identity),
    status: str | None = Query(None),
    method: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
):
    """List payments."""
    return await payment_client.list_payments(
        identity.company_id, status=status, method=method, limit=limit
    )

# --- Sales ---
@app.post("/api/sales")
async def api_create_sale(
    body: dict,
    identity: RequestIdentity = Depends(get_identity),
):
    """
    Frontend can send:
      {
        "location_id": "default",
        "doc_number": "POS-0001",
        "customer_name": "...",
        "lines": [{ "qbo_item_id": "11", "qty": 2, "unit_price": 15.0 }, ...]
      }

    We inject company_id server-side.
    """
    payload = dict(body)
    payload["company_id"] = identity.company_id
    payload.setdefault("location_id", "default")
    return await sales_client.create_sale(payload)

@app.get("/api/sales")
async def api_list_sales(
    identity: RequestIdentity = Depends(get_identity),
    limit: int = Query(50, ge=1, le=200),
    location_id: str | None = Query(default=None),
):
    return await sales_client.list_sales(identity.company_id, limit=limit, location_id=location_id)

@app.get("/api/payment-methods")
async def api_list_payment_methods(
    identity: RequestIdentity = Depends(get_identity),
):
    """Fetch payment methods from QBO."""
    return await sales_client.list_payment_methods(identity.company_id)

# --- Debug: tokens visibility (keep this protected) ---
@app.get("/api/debug/qbo-tokens")
async def api_debug_qbo_tokens(identity: RequestIdentity = Depends(get_identity)):
    """
    Useful while developing:
    confirms auth_service has valid realm_id/access_token for this company_id.
    """
    t = await auth_client.get_qbo_tokens(identity.company_id)
    return {"company_id": identity.company_id, "realm_id": t.get("realm_id"), "expires_at": t.get("expires_at")}
