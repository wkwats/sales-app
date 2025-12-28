from __future__ import annotations

from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from app.db import Base, engine, get_db
from app.models import Item
from app.qbo import get_qbo_access, qbo_query, AuthServiceError, QboError

app = FastAPI(title="catalog-service", version="0.1.0")

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.get("/health")
async def health():
    return {"ok": True}

@app.delete("/internal/clear-items")
async def clear_all_items(
    company_id: str | None = Query(None, description="Optional: clear items for specific company only"),
    db: AsyncSession = Depends(get_db),
):
    """
    Clear all items from the database (or for a specific company).
    This ensures QBO remains the source of truth.
    WARNING: This is a destructive operation!
    """
    from sqlalchemy import delete
    
    if company_id:
        result = await db.execute(delete(Item).where(Item.company_id == company_id))
        await db.commit()
        return {"deleted": result.rowcount, "company_id": company_id}
    else:
        result = await db.execute(delete(Item))
        await db.commit()
        return {"deleted": result.rowcount, "message": "All items deleted"}

@app.delete("/internal/clear-items")
async def clear_all_items(
    company_id: str | None = Query(None, description="Optional: clear items for specific company only"),
    db: AsyncSession = Depends(get_db),
):
    """
    Clear all items from the database (or for a specific company).
    This ensures QBO remains the source of truth.
    WARNING: This is a destructive operation!
    """
    from sqlalchemy import delete
    
    if company_id:
        result = await db.execute(delete(Item).where(Item.company_id == company_id))
        await db.commit()
        return {"deleted": result.rowcount, "company_id": company_id}
    else:
        result = await db.execute(delete(Item))
        await db.commit()
        return {"deleted": result.rowcount, "message": "All items deleted"}

def _to_float(x):
    try:
        return float(x)
    except Exception:
        return None

def parse_qbo_item(company_id: str, raw: dict) -> dict:
    qbo_id = str(raw.get("Id"))
    return {
        "id": f"{company_id}:{qbo_id}",
        "company_id": company_id,
        "qbo_item_id": qbo_id,
        "sku": raw.get("Sku"),
        "name": raw.get("Name") or "",
        "type": raw.get("Type"),
        "unit_price": _to_float(raw.get("UnitPrice")),
        "qty_on_hand": _to_float(raw.get("QtyOnHand")),
        "active": bool(raw.get("Active", True)),
        "income_account_ref": (raw.get("IncomeAccountRef") or {}).get("value"),
        "expense_account_ref": (raw.get("ExpenseAccountRef") or {}).get("value"),
        "asset_account_ref": (raw.get("AssetAccountRef") or {}).get("value"),
    }

async def upsert_item(db: AsyncSession, data: dict):
    obj = await db.get(Item, data["id"])
    if not obj:
        obj = Item(**data)
        db.add(obj)
    else:
        for k, v in data.items():
            setattr(obj, k, v)

@app.post("/v1/sync/items")
async def sync_items(
    company_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
    max_results: int = Query(500, ge=1, le=1000),
):
    """
    Pull all Items from QBO into local cache (paged).
    """
    try:
        access = await get_qbo_access(company_id)
        realm_id = access.get("realm_id")
        token = access.get("access_token")
        if not realm_id or not token:
            raise HTTPException(status_code=400, detail="Missing realm_id/access_token from auth-service")
    except AuthServiceError as e:
        raise HTTPException(status_code=502, detail=str(e))

    total_upserted = 0
    start = 1

    # QBO Query supports STARTPOSITION and MAXRESULTS
    while True:
        q = f"SELECT * FROM Item STARTPOSITION {start} MAXRESULTS {max_results}"
        try:
            payload = await qbo_query(realm_id, token, q)
        except QboError as e:
            raise HTTPException(status_code=502, detail=str(e))

        items = (((payload.get("QueryResponse") or {}).get("Item")) or [])
        if not items:
            break

        for raw in items:
            data = parse_qbo_item(company_id, raw)
            await upsert_item(db, data)
            total_upserted += 1

        await db.commit()

        # If fewer than max_results, we're done
        if len(items) < max_results:
            break

        start += max_results

    return {"company_id": company_id, "upserted": total_upserted}

@app.get("/v1/items")
async def list_items(
    company_id: str = Query(...),
    search: str | None = Query(None, description="Search by name or SKU"),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Item).where(Item.company_id == company_id)

    if search:
        s = f"%{search.strip()}%"
        stmt = stmt.where(or_(Item.name.ilike(s), Item.sku.ilike(s)))

    stmt = stmt.order_by(Item.name.asc()).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()

    return [
        {
            "qbo_item_id": r.qbo_item_id,
            "sku": r.sku,
            "name": r.name,
            "type": r.type,
            "unit_price": r.unit_price,
            "qty_on_hand": r.qty_on_hand,
            "active": r.active,
        }
        for r in rows
    ]
