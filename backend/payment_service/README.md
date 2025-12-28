# Payment Service

Multi-rail payment service supporting PUSH and MANUAL payment flows.

## Supported Payment Methods

### PUSH Methods (System Initiates)
- **MPESA_STK** - M-PESA STK Push (initiated by backend, confirmed via webhook)
- **CARD_PESAPAL** - Pesapal card payments (future)

### MANUAL Methods (Customer Initiates)
- **MPESA_EQUITY_MANUAL** - M-PESA → Equity Paybill (customer pays manually, confirmed by cashier)
- **BANK_TRANSFER** - Direct bank transfer (customer transfers, confirmed by cashier)

## Payment Flow Types

- **PUSH**: System initiates payment, provider confirms via webhook/callback
- **MANUAL**: Customer pays elsewhere, system confirms later (manual or reconciliation)

## Payment Status Lifecycle

- **CREATED** - Payment intent created
- **PENDING** - Awaiting customer action or confirmation
- **CONFIRMED** - Payment received and confirmed
- **FAILED** - Payment failed
- **CANCELLED** - Payment cancelled
- **EXPIRED** - Payment expired (timeout)

## API Endpoints

### Create Payment

**POST** `/v1/payments`

```json
{
  "company_id": "demo-company-1",
  "location_id": "default",
  "amount": 290.0,
  "currency": "KES",
  "external_ref": "POS-0006",
  "method": "MPESA_STK",
  "customer_phone": "254712345678"
}
```

**Response:**
```json
{
  "payment_id": "uuid",
  "status": "PENDING",
  "method": "MPESA_STK",
  "flow_type": "PUSH",
  "checkout_id": "ws_CO_...",
  "reference_code": null,
  "instructions": null,
  "expires_at": "2025-12-20T13:00:00Z"
}
```

### Get Payment Status

**GET** `/v1/payments/{payment_id}`

Returns full payment details including instructions for manual methods.

### Confirm Manual Payment

**POST** `/v1/payments/{payment_id}/confirm`

```json
{
  "confirmed_by": "cashier@example.com",
  "confirmed_note": "Customer showed M-PESA confirmation SMS",
  "receipt_no": "RFT123456789",
  "amount_received": 290.0
}
```

### List Payments

**GET** `/v1/payments?company_id=...&status=...&method=...&limit=50`

### Webhooks

**POST** `/v1/webhooks/mpesa/stk` - M-PESA STK Push callback

## Usage Examples

### M-PESA STK Push (PUSH)

```bash
curl -X POST http://localhost:8005/v1/payments \
  -H "Content-Type: application/json" \
  -d '{
    "company_id": "demo-company-1",
    "amount": 290.0,
    "external_ref": "POS-0006",
    "method": "MPESA_STK",
    "customer_phone": "254712345678"
  }'
```

### M-PESA → Equity Manual (MANUAL)

```bash
curl -X POST http://localhost:8005/v1/payments \
  -H "Content-Type: application/json" \
  -d '{
    "company_id": "demo-company-1",
    "amount": 290.0,
    "external_ref": "POS-0006",
    "method": "MPESA_EQUITY_MANUAL",
    "customer_phone": "254712345678"
  }'
```

Response includes `instructions` with step-by-step payment guide and `reference_code`.

### Bank Transfer (MANUAL)

```bash
curl -X POST http://localhost:8005/v1/payments \
  -H "Content-Type: application/json" \
  -d '{
    "company_id": "demo-company-1",
    "amount": 290.0,
    "external_ref": "POS-0006",
    "method": "BANK_TRANSFER"
  }'
```

### Confirm Manual Payment

```bash
curl -X POST http://localhost:8005/v1/payments/{payment_id}/confirm \
  -H "Content-Type: application/json" \
  -d '{
    "confirmed_by": "cashier@example.com",
    "confirmed_note": "Payment confirmed via M-PESA SMS",
    "receipt_no": "RFT123456789"
  }'
```

## Database Setup

```bash
docker run -d --name paymentdb \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_DB=payment_db \
  -p 5436:5432 \
  postgres:16
```

Update `.env`:
```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5436/payment_db
```

## Running the Service

```bash
cd backend/payment_service
pip install -e .
uvicorn app.main:app --reload --port 8005
```

## Key Features

✅ **Multiple Payment Methods** - STK Push, Manual M-PESA, Bank Transfer  
✅ **Flow Type Support** - PUSH and MANUAL flows  
✅ **Reference Codes** - Auto-generated for manual payments  
✅ **Instructions** - Step-by-step guides for manual methods  
✅ **Manual Confirmation** - Cashier/admin can confirm payments  
✅ **Idempotency** - Prevents duplicate payments  
✅ **Expiration** - Payments expire after configurable time  
✅ **Audit Trail** - Tracks who confirmed and when  
✅ **Provider Abstraction** - Easy to add new payment providers  

## Next Steps

1. Replace `mpesa_stub.py` with real M-PESA Daraja API integration
2. Add Pesapal provider for card payments
3. Implement reconciliation job for automatic confirmation
4. Add webhook signature validation
5. Add authentication/authorization for confirm endpoint

