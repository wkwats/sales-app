# QuickBooks Online (QBO) Integration Setup Guide

## Current Status

✅ **Infrastructure Ready:**
- All Docker containers are running
- Frontend dev server is running on http://localhost:3000
- BFF service is accessible on http://localhost:8000
- All database services are healthy

⚠️ **Configuration Required:**
- QBO OAuth credentials need to be configured for full integration

## Required Environment Variables

To enable QBO integration, you need to set the following environment variables either in:
1. A `.env` file in the project root, OR
2. As environment variables in your shell before running `docker-compose up`

### Required Variables:

```bash
# QuickBooks OAuth Credentials (get these from https://developer.intuit.com/)
QBO_CLIENT_ID=your_intuit_app_client_id
QBO_CLIENT_SECRET=your_intuit_app_client_secret
QBO_REDIRECT_URI=http://localhost:3000/api/qbo/callback

# Encryption keys (already generated and set in docker-compose.yml)
FERNET_KEY=hFgHR2FVwbQ0Y7trfJM2YacttbJTl0ZUk+SYeUGPajg=
AUTH_STATE_SECRET=slU2_QEcb-Y8Ma-QlwjML_0mhdfS3w_0vBLeIRPEawM
```

## How to Get QBO Credentials

1. Go to https://developer.intuit.com/
2. Sign in with your Intuit account
3. Create a new app or use an existing one
4. Go to the "Keys" section to get:
   - **Client ID** (OAuth 2.0 Client ID)
   - **Client Secret** (OAuth 2.0 Client Secret)
5. Set the **Redirect URI** to: `http://localhost:3000/api/qbo/callback`

## Testing the Integration

### 1. Test Basic Connectivity

```bash
# Test BFF health
curl http://localhost:8000/health

# Test items endpoint (should return empty array if not synced)
curl -H "X-Company-Id: demo-company-1" http://localhost:8000/api/items

# Test customers endpoint (should return empty array if not synced)
curl -H "X-Company-Id: demo-company-1" http://localhost:8000/api/customers
```

### 2. Connect to QBO (requires credentials)

Once QBO credentials are configured:

1. Open http://localhost:3000 in your browser
2. Enter a company ID (e.g., `demo-company-1`)
3. Click "Connect to QuickBooks" in the POS interface
4. Authorize the app in the Intuit OAuth flow
5. You'll be redirected back and the connection will be established

### 3. Sync Data from QBO

After connecting:

```bash
# Sync catalog items
curl -X POST -H "X-Company-Id: demo-company-1" http://localhost:8000/api/catalog/sync

# Sync customers
curl -X POST -H "X-Company-Id: demo-company-1" http://localhost:8000/api/customers/sync

# View synced items
curl -H "X-Company-Id: demo-company-1" http://localhost:8000/api/items

# View synced customers
curl -H "X-Company-Id: demo-company-1" http://localhost:8000/api/customers
```

## Available Endpoints

### QBO OAuth
- `GET /api/qbo/connect` - Get OAuth connection URL
- `GET /api/qbo/callback` - Handle OAuth callback

### Catalog
- `GET /api/items` - List items
- `POST /api/catalog/sync` - Sync items from QBO
- `DELETE /api/catalog/clear` - Clear cached items

### Customers
- `GET /api/customers` - List customers
- `GET /api/customers/{qbo_customer_id}` - Get specific customer
- `POST /api/customers/sync` - Sync customers from QBO
- `POST /api/customers` - Create new customer in QBO
- `DELETE /api/customers/clear` - Clear cached customers

### Sales
- `GET /api/sales` - List sales
- `POST /api/sales` - Create a new sale

### Payments
- `GET /api/payments` - List payments
- `GET /api/payments/{payment_id}` - Get payment status
- `POST /api/payments` - Create payment intent
- `POST /api/payments/{payment_id}/confirm` - Confirm payment

### Debug
- `GET /api/debug/qbo-tokens` - Check QBO token status for company

All endpoints require the `X-Company-Id` header except `/health` and `/api/qbo/callback`.

## Frontend Testing

1. **Start the frontend** (already running):
   ```bash
   cd frontend && npm run dev
   ```

2. **Access the application**:
   - Open http://localhost:3000
   - Enter a company ID
   - Navigate to the POS interface

3. **Features to test**:
   - Connect to QuickBooks
   - Sync catalog items
   - Sync customers
   - Create sales
   - Process payments

## Troubleshooting

### Auth Service Errors

If you see validation errors, check:
- All required environment variables are set
- QBO credentials are valid
- Redirect URI matches your Intuit app configuration

### Connection Issues

- Verify Docker containers are running: `docker-compose ps`
- Check service logs: `docker-compose logs [service_name]`
- Test individual services: `curl http://localhost:8000/health`

### QBO API Errors

- Ensure you're using sandbox credentials for testing
- Check that your Intuit app has the required scopes
- Verify the company/realm ID is correct

