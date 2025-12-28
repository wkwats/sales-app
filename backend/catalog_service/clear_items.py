"""
Script to clear all items from the catalog database.
This ensures QBO remains the source of truth.

Usage:
    cd backend/catalog_service
    python clear_items.py
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent))

from sqlalchemy import delete
from app.db import engine
from app.models import Item

async def clear_all_items(company_id: str | None = None):
    """Delete all items from the items table."""
    async with engine.begin() as conn:
        if company_id:
            result = await conn.execute(delete(Item).where(Item.company_id == company_id))
            print(f"Deleted {result.rowcount} items for company '{company_id}' from the database.")
        else:
            result = await conn.execute(delete(Item))
            print(f"Deleted {result.rowcount} items from the database.")
    await engine.dispose()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Clear items from catalog database")
    parser.add_argument(
        "--company-id",
        type=str,
        help="Clear items for a specific company only",
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Skip confirmation prompt",
    )
    
    args = parser.parse_args()
    
    if not args.confirm:
        if args.company_id:
            response = input(f"⚠️  Delete all items for company '{args.company_id}'? (yes/no): ")
        else:
            response = input("⚠️  WARNING: Delete ALL items from database? (yes/no): ")
        
        if response.lower() != "yes":
            print("Cancelled.")
            sys.exit(0)
    
    print("Clearing items from catalog database...")
    asyncio.run(clear_all_items(args.company_id))
    print("✅ Done! QBO is now the source of truth.")
    print("   Run a catalog sync to repopulate from QBO.")
