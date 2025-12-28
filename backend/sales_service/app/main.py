from __future__ import annotations

import json
import uuid
from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.db import Base, engine, get_db
from app.models import Sale, PaymentMethod as PaymentMethodModel
from app.schemas import CreateSaleIn, CreateSaleOut
from app.qbo import (
    get_qbo_access,
    ensure_customer,
    get_undeposited_funds_account_id,
    qbo_post,
    list_payment_methods,
    AuthServiceError,
    QboError,
)
from app.config import settings
from app.catalog import get_item, CatalogError


app = FastAPI(title="sales-service", version="0.1.0")


@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@app.get("/health")
async def health():
    return {"ok": True}


def build_salesreceipt_payload(
    *,
    customer_id: str,
    lines: list[dict],
    doc_number: str | None,
    deposit_to_account_id: str | None,
    payment_reference: str | None = None,
    qbo_payment_method_id: str | None = None,
) -> dict:
    """
    Build QBO SalesReceipt payload.
    Pure helper: NO DB calls, NO FastAPI deps, NO awaits.
    """
    sr_lines: list[dict] = []
    total = 0.0

    for ln in lines:
        qty = float(ln["qty"])
        unit_price = ln.get("unit_price")

        amount = float(unit_price or 0.0) * qty
        total += amount

        sr_lines.append(
            {
                "DetailType": "SalesItemLineDetail",
                "Amount": round(amount, 2),
                "SalesItemLineDetail": {
                    "ItemRef": {"value": str(ln["qbo_item_id"])},
                    "Qty": qty,
                    **(
                        {"UnitPrice": float(unit_price)}
                        if unit_price is not None
                        else {}
                    ),
                },
            }
        )

    payload: dict = {
        "CustomerRef": {"value": customer_id},
        "Line": sr_lines,
    }

    if doc_number:
        payload["DocNumber"] = doc_number

    if deposit_to_account_id:
        payload["DepositToAccountRef"] = {"value": deposit_to_account_id}

    if qbo_payment_method_id:
        payload["PaymentMethodRef"] = {"value": qbo_payment_method_id}

    if payment_reference:
        payload["PaymentRefNum"] = payment_reference

    return payload


@app.post("/v1/sales", response_model=CreateSaleOut)
async def create_sale(body: CreateSaleIn, db: AsyncSession = Depends(get_db)):
    """
    Create a sale and sync to QBO as a SalesReceipt.
    Idempotency is enforced at the API level by (company_id, location_id, doc_number).
    """

    # 1) Idempotency FIRST (before any work)
    if body.doc_number:
        existing = await db.execute(
            select(Sale).where(
                Sale.company_id == body.company_id,
                Sale.location_id == body.location_id,
                Sale.qbo_doc_number == body.doc_number,
            )
        )
        ex = existing.scalars().first()
        if ex:
            return CreateSaleOut(
                sale_id=ex.id,
                status=ex.status,
                total=ex.total,
                qbo_salesreceipt_id=ex.qbo_salesreceipt_id,
            )

    sale_id = str(uuid.uuid4())

    # 2) Store request early (so we can mark failed later)
    sale = Sale(
        id=sale_id,
        company_id=body.company_id,
        location_id=body.location_id,  # ✅ multi-location ready (default in schema should be "default")
        status="pending",
        total=0.0,
        payload_json=body.model_dump_json(),
    )
    db.add(sale)
    await db.commit()

    # 3) Build line_dicts with price fill from catalog when missing
    try:
        line_dicts: list[dict] = []
        for ln in body.lines:
            d = ln.model_dump()
            if d.get("unit_price") is None:
                it = await get_item(body.company_id, d["qbo_item_id"])
                d["unit_price"] = float(it.get("unit_price") or 0.0)
            line_dicts.append(d)
    except CatalogError as e:
        sale.status = "failed"
        sale.error = str(e)
        await db.commit()
        raise HTTPException(status_code=400, detail=str(e))

    # 4) Get token + realm from auth-service
    try:
        access = await get_qbo_access(body.company_id)
        realm_id = access.get("realm_id")
        token = access.get("access_token")
        if not realm_id or not token:
            raise HTTPException(
                status_code=400,
                detail="Missing realm_id/access_token from auth-service",
            )
    except AuthServiceError as e:
        sale.status = "failed"
        sale.error = str(e)
        await db.commit()
        raise HTTPException(status_code=502, detail=str(e))

    # 5) Ensure Customer + Undeposited Funds
    customer_name = body.customer_name or settings.POS_DEFAULT_CUSTOMER_NAME
    try:
        customer_id = await ensure_customer(realm_id, token, customer_name)
        undep_id = await get_undeposited_funds_account_id(realm_id, token)
    except QboError as e:
        sale.status = "failed"
        sale.error = str(e)
        await db.commit()
        raise HTTPException(status_code=502, detail=str(e))

    # 6) Build SalesReceipt using corrected line_dicts (with prices)
    sr_payload = build_salesreceipt_payload(
        customer_id=customer_id,
        lines=line_dicts,
        doc_number=body.doc_number,
        deposit_to_account_id=undep_id,
        payment_reference=body.payment_reference,
        qbo_payment_method_id=body.qbo_payment_method_id,
    )

    # 7) Post to QBO and persist results
    try:
        # Log payload for debugging (remove in production)
        import sys
        print(f"[DEBUG] Posting SalesReceipt to QBO: realm_id={realm_id}, payload keys={list(sr_payload.keys())}", file=sys.stderr)
        
        resp = await qbo_post(realm_id, token, "/salesreceipt", sr_payload)
        sr = resp.get("SalesReceipt") or {}

        if not sr.get("Id"):
            raise QboError(f"QBO response missing SalesReceipt ID: {json.dumps(resp)}")

        sale.status = "synced"
        sale.qbo_salesreceipt_id = str(sr.get("Id")) if sr.get("Id") else None
        sale.qbo_doc_number = sr.get("DocNumber")
        sale.total = float(sr.get("TotalAmt") or 0.0)
        sale.qbo_response_json = json.dumps(resp)

        await db.commit()
        print(f"[DEBUG] Successfully synced sale {sale.id} to QBO as SalesReceipt {sale.qbo_salesreceipt_id}", file=sys.stderr)
    except QboError as e:
        sale.status = "failed"
        sale.error = str(e)
        await db.commit()
        print(f"[ERROR] Failed to sync sale {sale.id} to QBO: {e}", file=sys.stderr)
        raise HTTPException(status_code=502, detail=str(e))

    return CreateSaleOut(
        sale_id=sale.id,
        status=sale.status,
        total=sale.total,
        qbo_salesreceipt_id=sale.qbo_salesreceipt_id,
    )


@app.get("/v1/sales")
async def list_sales(
    company_id: str = Query(...),
    location_id: str | None = Query(None),  # ✅ optional filter
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Sale).where(Sale.company_id == company_id)
    if location_id:
        stmt = stmt.where(Sale.location_id == location_id)

    stmt = stmt.order_by(desc(Sale.created_at)).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()

    return [
        {
            "sale_id": r.id,
            "status": r.status,
            "total": r.total,
            "qbo_salesreceipt_id": r.qbo_salesreceipt_id,
            "doc_number": r.qbo_doc_number,
            "location_id": r.location_id,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "error": r.error,
        }
        for r in rows
    ]


@app.get("/v1/payment-methods")
async def get_payment_methods(
    company_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Fetch all active payment methods from local cache.
    These are synced from QBO PaymentMethod entities.
    """
    stmt = select(PaymentMethodModel).where(
        PaymentMethodModel.company_id == company_id,
        PaymentMethodModel.active == True,
    ).order_by(PaymentMethodModel.name.asc())
    
    result = await db.execute(stmt)
    methods = result.scalars().all()
    
    return [
        {
            "id": pm.qbo_payment_method_id,
            "name": pm.name,
            "active": pm.active,
            "type": pm.type,
        }
        for pm in methods
    ]


async def upsert_payment_method(db: AsyncSession, company_id: str, raw: dict):
    """Upsert a payment method from QBO data."""
    qbo_id = str(raw.get("Id"))
    pm_id = f"{company_id}:{qbo_id}"
    
    obj = await db.get(PaymentMethodModel, pm_id)
    if not obj:
        obj = PaymentMethodModel(
            id=pm_id,
            company_id=company_id,
            qbo_payment_method_id=qbo_id,
            name=raw.get("Name", ""),
            active=bool(raw.get("Active", True)),
            type=raw.get("Type"),
        )
        db.add(obj)
    else:
        obj.name = raw.get("Name", "")
        obj.active = bool(raw.get("Active", True))
        obj.type = raw.get("Type")


@app.post("/v1/sync/payment-methods")
async def sync_payment_methods(
    company_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Sync PaymentMethod entities from QBO into local cache.
    QBO is the source of truth.
    """
    try:
        access = await get_qbo_access(company_id)
        realm_id = access.get("realm_id")
        token = access.get("access_token")
        if not realm_id or not token:
            raise HTTPException(
                status_code=400,
                detail="Missing realm_id/access_token from auth-service",
            )
    except AuthServiceError as e:
        raise HTTPException(status_code=502, detail=str(e))

    try:
        methods = await list_payment_methods(realm_id, token)
        
        # Convert list of dicts to QBO raw format for upsert
        # list_payment_methods returns processed data, so we need to query QBO directly
        from app.qbo import qbo_query
        q = "SELECT * FROM PaymentMethod"
        payload = await qbo_query(realm_id, token, q)
        raw_methods = (((payload.get("QueryResponse") or {}).get("PaymentMethod")) or [])
        
        upserted = 0
        for raw in raw_methods:
            await upsert_payment_method(db, company_id, raw)
            upserted += 1
        
        await db.commit()
        
        return {"company_id": company_id, "upserted": upserted}
    except QboError as e:
        raise HTTPException(status_code=502, detail=str(e))
