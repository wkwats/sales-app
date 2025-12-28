#!/bin/bash
# Script to clear all cached data from databases
# This ensures QBO remains the source of truth

set -e

echo "⚠️  WARNING: This will delete cached inventory and sales data!"
echo "   QBO will remain the source of truth."
echo ""
read -p "Type 'CLEAR ALL DATA' to confirm: " confirm

if [ "$confirm" != "CLEAR ALL DATA" ]; then
    echo "Cancelled."
    exit 1
fi

echo ""
echo "Clearing catalog items..."
cd catalog_service
python clear_items.py --confirm
cd ..

echo ""
echo "Clearing sales data..."
cd sales_service
python clear_sales.py --confirm
cd ..

echo ""
echo "✅ All cached data cleared!"
echo "   Note: Auth service data (companies, tokens) was preserved."
echo "   Run catalog sync to repopulate items from QBO."

