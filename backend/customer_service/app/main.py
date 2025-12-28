from __future__ import annotations

from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, delete
from app.db import Base, engine, get_db
from app.models import Customer
from app.qbo import get_qbo_access, qbo_query, qbo_post, AuthServiceError, QboError

app = FastAPI(title="customer-service", version="0.1.0")

@app.on_event("startup")
async def startup():
    # Try to create tables, but don't fail if database isn't available
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception as e:
        # Log error but don't fail startup - database might not be ready yet
        import sys
        print(f"Warning: Could not create tables on startup: {e}", file=sys.stderr)

@app.get("/health")
async def health():
    return {"ok": True}

def _to_float(x):
    try:
        return float(x)
    except Exception:
        return None

def parse_qbo_customer(company_id: str, raw: dict) -> dict:
    """Parse QBO Customer JSON into our database format."""
    qbo_id = str(raw.get("Id"))
    bill_addr = raw.get("BillAddr") or {}
    
    return {
        "id": f"{company_id}:{qbo_id}",
        "company_id": company_id,
        "qbo_customer_id": qbo_id,
        "display_name": raw.get("DisplayName") or "",
        "company_name": raw.get("CompanyName"),
        "given_name": raw.get("GivenName"),
        "family_name": raw.get("FamilyName"),
        "email": (raw.get("PrimaryEmailAddr") or {}).get("Address"),
        "phone": (raw.get("PrimaryPhone") or {}).get("FreeFormNumber"),
        "mobile": (raw.get("Mobile") or {}).get("FreeFormNumber"),
        "bill_address_line1": bill_addr.get("Line1"),
        "bill_address_line2": bill_addr.get("Line2"),
        "bill_city": bill_addr.get("City"),
        "bill_state": bill_addr.get("CountrySubDivisionCode"),
        "bill_postal_code": bill_addr.get("PostalCode"),
        "bill_country": bill_addr.get("Country"),
        "active": bool(raw.get("Active", True)),
        "balance": _to_float(raw.get("Balance")),
    }

async def upsert_customer(db: AsyncSession, data: dict):
    """Upsert a customer record."""
    obj = await db.get(Customer, data["id"])
    if not obj:
        obj = Customer(**data)
        db.add(obj)
    else:
        for k, v in data.items():
            setattr(obj, k, v)

@app.post("/v1/sync/customers")
async def sync_customers(
    company_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
    max_results: int = Query(500, ge=1, le=1000),
):
    """
    Pull all Customers from QBO into local cache (paged).
    """
    try:
        access = await get_qbo_access(company_id)
        realm_id = access.get("realm_id")
        token = access.get("access_token")
        if not realm_id or not token:
            raise HTTPException(status_code=400, detail="Missing realm_id/access_token from auth-service")
    except AuthServiceError as e:
        raise HTTPException(status_code=502, detail=str(e))

    try:
        total_upserted = 0
        start = 1

        while True:
            q = f"SELECT * FROM Customer STARTPOSITION {start} MAXRESULTS {max_results}"
            try:
                payload = await qbo_query(realm_id, token, q)
            except QboError as e:
                raise HTTPException(status_code=502, detail=str(e))

            customers = (((payload.get("QueryResponse") or {}).get("Customer")) or [])
            if not customers:
                break

            for raw in customers:
                data = parse_qbo_customer(company_id, raw)
                await upsert_customer(db, data)
                total_upserted += 1

            await db.commit()

            if len(customers) < max_results:
                break

            start += max_results

        return {"company_id": company_id, "upserted": total_upserted}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Database error during sync: {str(e)}. Please check database connection."
        )

@app.get("/v1/customers")
async def list_customers(
    company_id: str = Query(...),
    search: str | None = Query(None, description="Search by name, email, or company"),
    active_only: bool = Query(True, description="Only return active customers"),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List customers with optional search and filtering."""
    try:
        stmt = select(Customer).where(Customer.company_id == company_id)

        if active_only:
            stmt = stmt.where(Customer.active == True)

        if search:
            s = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    Customer.display_name.ilike(s),
                    Customer.company_name.ilike(s),
                    Customer.email.ilike(s),
                    Customer.given_name.ilike(s),
                    Customer.family_name.ilike(s),
                )
            )

        stmt = stmt.order_by(Customer.display_name.asc()).limit(limit)
        rows = (await db.execute(stmt)).scalars().all()

        return [
            {
                "qbo_customer_id": r.qbo_customer_id,
                "display_name": r.display_name,
                "company_name": r.company_name,
                "email": r.email,
                "phone": r.phone,
                "active": r.active,
                "balance": r.balance,
            }
            for r in rows
        ]
    except Exception as e:
        # If database is not available, return empty list instead of error
        # This allows the service to work even when database isn't ready
        import sys
        print(f"Warning: Database error in list_customers: {e}", file=sys.stderr)
        return []

@app.get("/v1/customers/{qbo_customer_id}")
async def get_customer(
    qbo_customer_id: str,
    company_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific customer by QBO customer ID."""
    customer_id = f"{company_id}:{qbo_customer_id}"
    customer = await db.get(Customer, customer_id)
    
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    return {
        "qbo_customer_id": customer.qbo_customer_id,
        "display_name": customer.display_name,
        "company_name": customer.company_name,
        "given_name": customer.given_name,
        "family_name": customer.family_name,
        "email": customer.email,
        "phone": customer.phone,
        "mobile": customer.mobile,
        "bill_address": {
            "line1": customer.bill_address_line1,
            "line2": customer.bill_address_line2,
            "city": customer.bill_city,
            "state": customer.bill_state,
            "postal_code": customer.bill_postal_code,
            "country": customer.bill_country,
        } if any([customer.bill_address_line1, customer.bill_city]) else None,
        "active": customer.active,
        "balance": customer.balance,
    }

@app.post("/v1/customers")
async def create_customer(
    company_id: str = Query(...),
    display_name: str = Query(...),
    email: str | None = Query(None),
    phone: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a customer in QBO and sync to local cache.
    """
    try:
        access = await get_qbo_access(company_id)
        realm_id = access.get("realm_id")
        token = access.get("access_token")
        if not realm_id or not token:
            raise HTTPException(status_code=400, detail="Missing realm_id/access_token from auth-service")
    except AuthServiceError as e:
        raise HTTPException(status_code=502, detail=str(e))

    # Build QBO customer payload
    payload = {"DisplayName": display_name}
    if email:
        payload["PrimaryEmailAddr"] = {"Address": email}
    if phone:
        payload["PrimaryPhone"] = {"FreeFormNumber": phone}

    try:
        result = await qbo_post(realm_id, token, "/customer", payload)
        qbo_customer = result.get("Customer") or {}
        qbo_id = str(qbo_customer.get("Id"))
        
        # Sync to local cache
        data = parse_qbo_customer(company_id, qbo_customer)
        await upsert_customer(db, data)
        await db.commit()
        
        return {
            "qbo_customer_id": qbo_id,
            "display_name": qbo_customer.get("DisplayName"),
            "message": "Customer created in QBO and cached locally",
        }
    except QboError as e:
        raise HTTPException(status_code=502, detail=str(e))

@app.delete("/internal/clear-customers")
async def clear_all_customers(
    company_id: str | None = Query(None, description="Optional: clear customers for specific company only"),
    db: AsyncSession = Depends(get_db),
):
    """
    Clear all customers from the database (or for a specific company).
    This ensures QBO remains the source of truth.
    WARNING: This is a destructive operation!
    """
    if company_id:
        result = await db.execute(delete(Customer).where(Customer.company_id == company_id))
        await db.commit()
        return {"deleted": result.rowcount, "company_id": company_id}
    else:
        result = await db.execute(delete(Customer))
        await db.commit()
        return {"deleted": result.rowcount, "message": "All customers deleted"}

