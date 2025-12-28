"""
Script to clear all sales from the sales database.
Use with caution - this deletes all sales history.

Usage:
    cd backend/sales_service
    python clear_sales.py
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent))

from sqlalchemy import delete
from app.db import engine
from app.models import Sale

async def clear_all_sales(company_id: str | None = None):
    """Delete all sales from the sales table."""
    async with engine.begin() as conn:
        if company_id:
            result = await conn.execute(delete(Sale).where(Sale.company_id == company_id))
            print(f"Deleted {result.rowcount} sales for company '{company_id}' from the database.")
        else:
            result = await conn.execute(delete(Sale))
            print(f"Deleted {result.rowcount} sales from the database.")
    await engine.dispose()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Clear sales from sales database")
    parser.add_argument(
        "--company-id",
        type=str,
        help="Clear sales for a specific company only",
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Skip confirmation prompt",
    )
    
    args = parser.parse_args()
    
    if not args.confirm:
        if args.company_id:
            response = input(f"⚠️  Delete all sales for company '{args.company_id}'? (yes/no): ")
        else:
            response = input("⚠️  WARNING: Delete ALL sales from database? Type 'DELETE ALL SALES' to confirm: ")
            if response != "DELETE ALL SALES":
                print("Cancelled.")
                sys.exit(0)
    
    print("Clearing sales from sales database...")
    asyncio.run(clear_all_sales(args.company_id))
    print("✅ Done!")
