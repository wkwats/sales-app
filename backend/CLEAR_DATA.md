# Clearing Cached Data

This guide explains how to clear cached data from the databases to ensure QuickBooks Online (QBO) remains the source of truth.

## Why Clear Cached Data?

The services cache data locally for performance:
- **Catalog Service**: Caches items/inventory from QBO
- **Sales Service**: Stores sales records

To ensure QBO is always the source of truth, you can clear this cached data. The services will repopulate from QBO when you sync.

## What Gets Cleared

### Catalog Service
- ✅ **Items table** - All cached inventory items
- ❌ **Nothing else** - Database structure preserved

### Sales Service  
- ✅ **Sales table** - All sales records (optional)
- ❌ **Nothing else** - Database structure preserved

### Auth Service
- ❌ **NOT cleared** - Companies and tokens are preserved (needed for authentication)

## Methods to Clear Data

### Method 1: Frontend UI (Easiest)

1. Open the POS page
2. Click the **"Clear Cache"** button in the header
3. Confirm the action
4. Items will be cleared for your current company
5. Run "Sync Catalog" to repopulate from QBO

### Method 2: API Endpoint

**Clear items for current company:**
```bash
curl -X DELETE "http://localhost:8000/api/catalog/clear" \
  -H "X-Company-Id: demo-company-1"
```

**Clear items for all companies (admin):**
```bash
curl -X DELETE "http://localhost:8000/api/catalog/clear?all_companies=true" \
  -H "X-Company-Id: demo-company-1"
```

### Method 3: Python Scripts

**Clear catalog items:**
```bash
cd backend/catalog_service
python clear_items.py
# Or for specific company:
python clear_items.py --company-id demo-company-1 --confirm
```

**Clear sales data:**
```bash
cd backend/sales_service
python clear_sales.py
# Or for specific company:
python clear_sales.py --company-id demo-company-1 --confirm
```

### Method 4: Shell Script (All Services)

```bash
cd backend
./clear_all_data.sh
```

This clears:
- All catalog items
- All sales records
- Preserves auth data (companies, tokens)

### Method 5: Direct Database Access

If you have direct database access:

**PostgreSQL:**
```sql
-- Clear all items
DELETE FROM items;

-- Clear items for specific company
DELETE FROM items WHERE company_id = 'demo-company-1';

-- Clear all sales
DELETE FROM sales;

-- Clear sales for specific company
DELETE FROM sales WHERE company_id = 'demo-company-1';
```

## After Clearing

1. **Items will be empty** - The POS will show no items
2. **Run catalog sync** - Use "Sync Catalog" button or API to repopulate from QBO
3. **Sales history cleared** - Past sales records will be gone (but QBO still has them)

## Best Practices

1. **Before clearing**: Make sure you're connected to QBO
2. **After clearing**: Immediately sync catalog to repopulate
3. **Regular syncs**: Set up periodic catalog syncs to keep data fresh
4. **Sales data**: Only clear sales if you want to start fresh (QBO still has the records)

## Safety

- ✅ **Reversible**: You can always re-sync from QBO
- ✅ **QBO preserved**: Nothing is deleted from QuickBooks
- ✅ **Auth preserved**: Company connections and tokens remain intact
- ⚠️ **Sales history**: Clearing sales removes local history (but QBO has it)

