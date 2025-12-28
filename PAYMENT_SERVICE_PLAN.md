# Payment Service - Implementation Plan

## Overview

Create a dedicated `payment_service` microservice that handles payment processing (M-PESA initially, extensible to Stripe/card/etc). This service will be the single source of truth for payment operations, keeping payment logic separate from sales and POS concerns.

---

## Architecture

```
┌─────────────┐
│   POS UI    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  BFF Service│ ◄─── Orchestrates payment + sale creation
└──────┬──────┘
       │
       ├─────────────┐
       │             │
       ▼             ▼
┌─────────────┐  ┌─────────────┐
│payment_service│  │sales_service│
│              │  │              │
│ - M-PESA     │  │ - QBO Sync   │
│ - Stripe     │  │ - SalesReceipt│
│ - Webhooks   │  │              │
└─────────────┘  └──────────────┘
       │
       ▼
┌─────────────┐
│   M-PESA    │
│   (Daraja)  │
└─────────────┘
```

---

## Service Structure

```
backend/
  payment_service/
    app/
      __init__.py
      main.py              # FastAPI app, routes
      config.py            # Settings (M-PESA credentials, etc)
      db.py                # SQLAlchemy async setup
      models.py            # Payment model
      schemas.py            # Pydantic request/response models
      mpesa.py             # M-PESA STK Push logic
      webhooks.py          # M-PESA callback handlers
    pyproject.toml
    Dockerfile
    .env                   # M-PESA credentials, DB URL
```

---

## Database Schema

### `payments` table

```python
class Payment(Base):
    __tablename__ = "payments"
    
    id: Mapped[str] = mapped_column(sa.Text, primary_key=True)  # UUID
    company_id: Mapped[str] = mapped_column(sa.Text, index=True)
    location_id: Mapped[str] = mapped_column(sa.Text, default="default", index=True)
    
    # Amount & Currency
    amount: Mapped[float] = mapped_column(sa.Float)
    currency: Mapped[str] = mapped_column(sa.Text, default="KES")
    
    # Provider & Status
    provider: Mapped[str] = mapped_column(sa.Text, default="mpesa", index=True)  # mpesa|stripe|...
    status: Mapped[str] = mapped_column(
        sa.Text, 
        default="created", 
        index=True
    )  # created|pending|paid|failed|cancelled|expired
    
    # External Reference (links to sale/doc_number)
    external_ref: Mapped[str] = mapped_column(sa.Text, index=True)
    
    # Customer Info
    customer_phone: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    
    # M-PESA Specific Fields
    mpesa_checkout_request_id: Mapped[str | None] = mapped_column(
        sa.Text, nullable=True, unique=True, index=True
    )
    mpesa_merchant_request_id: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    mpesa_receipt_number: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    mpesa_result_code: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    mpesa_result_desc: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    
    # Raw JSON for debugging/audit
    raw_initiate_json: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    raw_callback_json: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), 
        server_default=sa.func.now(), 
        onupdate=sa.func.now()
    )
    
    __table_args__ = (
        sa.UniqueConstraint(
            "company_id", "location_id", "external_ref", "provider",
            name="uq_payment_company_location_ref_provider"
        ),
        sa.Index("ix_payments_status_created", "status", "created_at"),
    )
```

---

## API Endpoints

### 1. Create Payment Intent (Generic)

**POST** `/v1/payments`

```json
Request:
{
  "company_id": "demo-company-1",
  "location_id": "store-2",
  "amount": 290.0,
  "currency": "KES",
  "external_ref": "POS-0006",
  "customer_phone": "254712345678",
  "provider": "mpesa"  // optional, defaults to "mpesa"
}

Response:
{
  "payment_id": "uuid-here",
  "status": "created",
  "amount": 290.0,
  "currency": "KES",
  "external_ref": "POS-0006"
}
```

### 2. Initiate M-PESA STK Push

**POST** `/v1/payments/mpesa/stk-push`

```json
Request:
{
  "company_id": "demo-company-1",
  "location_id": "store-2",
  "external_ref": "POS-0006",
  "amount": 290.0,
  "phone": "254712345678"  // Format: 254XXXXXXXXX
}

Response:
{
  "payment_id": "uuid-here",
  "status": "pending",
  "mpesa": {
    "CheckoutRequestID": "ws_CO_...",
    "MerchantRequestID": "...",
    "ResponseCode": "0",
    "ResponseDescription": "Success. Request accepted for processing"
  }
}
```

### 3. Get Payment Status

**GET** `/v1/payments/{payment_id}`

```json
Response:
{
  "payment_id": "uuid-here",
  "status": "paid",  // created|pending|paid|failed|cancelled|expired
  "amount": 290.0,
  "currency": "KES",
  "external_ref": "POS-0006",
  "provider": "mpesa",
  "mpesa": {
    "receipt_number": "RFT123456789",
    "result_code": 0,
    "result_desc": "The service request is processed successfully."
  },
  "created_at": "2025-12-20T10:00:00Z",
  "updated_at": "2025-12-20T10:01:23Z"
}
```

### 4. M-PESA Callback Webhook

**POST** `/v1/webhooks/mpesa/stk`

This endpoint receives callbacks from Safaricom M-PESA when payment status changes.

**Note**: In development, use ngrok/cloudflared to expose this endpoint.

```json
Request (from M-PESA):
{
  "Body": {
    "stkCallback": {
      "MerchantRequestID": "...",
      "CheckoutRequestID": "...",
      "ResultCode": 0,
      "ResultDesc": "The service request is processed successfully.",
      "CallbackMetadata": {
        "Item": [
          {"Name": "Amount", "Value": 290.0},
          {"Name": "MpesaReceiptNumber", "Value": "RFT123456789"},
          {"Name": "TransactionDate", "Value": "20251220100123"},
          {"Name": "PhoneNumber", "Value": 254712345678}
        ]
      }
    }
  }
}

Response:
{
  "ResultCode": 0,
  "ResultDesc": "Accepted"
}
```

### 5. List Payments (Optional, for admin/debugging)

**GET** `/v1/payments?company_id=...&status=...&limit=50`

---

## Payment Flow (Option A - Recommended)

### Step-by-Step

1. **POS Checkout Request**
   ```
   POS → BFF: POST /api/pos/checkout
   {
     "location_id": "default",
     "doc_number": "POS-0006",
     "customer_name": "John Doe",
     "customer_phone": "254712345678",
     "lines": [...]
   }
   ```

2. **BFF Orchestrates Payment**
   ```
   BFF → payment_service: POST /v1/payments/mpesa/stk-push
   Returns: { payment_id, status: "pending", mpesa: {...} }
   ```

3. **BFF Returns Payment Info to POS**
   ```
   BFF → POS: { payment_id, status: "pending", checkout_request_id }
   ```

4. **POS Polls for Payment Status**
   ```
   POS → BFF: GET /api/pos/checkout/status?payment_id=...
   BFF → payment_service: GET /v1/payments/{payment_id}
   ```

5. **When Payment is Paid**
   ```
   BFF checks: payment.status === "paid"
   BFF → sales_service: POST /v1/sales (create SalesReceipt in QBO)
   BFF → POS: { payment: {...}, sale: {...} }
   ```

6. **M-PESA Callback (Async)**
   ```
   M-PESA → payment_service: POST /v1/webhooks/mpesa/stk
   payment_service updates payment.status = "paid"
   ```

---

## BFF Service Changes

### New Endpoints

#### 1. POS Checkout (with payment)

**POST** `/api/pos/checkout`

```python
async def api_pos_checkout(
    body: dict,
    identity: RequestIdentity = Depends(get_identity),
):
    """
    Orchestrates: payment → sale creation
    
    Request:
    {
      "location_id": "default",
      "doc_number": "POS-0006",
      "customer_name": "John Doe",
      "customer_phone": "254712345678",  # Required for M-PESA
      "lines": [...]
    }
    
    Response:
    {
      "payment_id": "uuid",
      "payment_status": "pending",
      "sale_id": null,  # Will be created after payment
      "message": "Payment initiated. Please complete payment on your phone."
    }
    """
    # 1. Calculate total from lines
    # 2. Call payment_service to initiate STK Push
    # 3. Return payment_id to frontend
```

#### 2. Check Payment Status (and create sale if paid)

**GET** `/api/pos/checkout/status?payment_id=...`

```python
async def api_pos_checkout_status(
    payment_id: str = Query(...),
    identity: RequestIdentity = Depends(get_identity),
):
    """
    Checks payment status. If paid and sale not created, creates sale.
    
    Response:
    {
      "payment": {
        "payment_id": "uuid",
        "status": "paid",
        ...
      },
      "sale": {
        "sale_id": "uuid",
        "qbo_salesreceipt_id": "154",
        "status": "synced"
      } | null
    }
    """
    # 1. Get payment status from payment_service
    # 2. If paid and sale_id not linked, create sale via sales_service
    # 3. Return both payment and sale info
```

---

## M-PESA Integration Details

### Configuration (.env)

```env
# M-PESA Daraja API
MPESA_CONSUMER_KEY=your_consumer_key
MPESA_CONSUMER_SECRET=your_consumer_secret
MPESA_BUSINESS_SHORTCODE=174379  # or your PayBill/Till number
MPESA_PASSKEY=your_passkey
MPESA_ENVIRONMENT=sandbox  # or production
MPESA_CALLBACK_URL=https://your-domain.com/v1/webhooks/mpesa/stk
```

### M-PESA STK Push Flow

1. **Get OAuth Token**
   ```python
   POST https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials
   Headers: Authorization: Basic base64(consumer_key:consumer_secret)
   Returns: { "access_token": "..." }
   ```

2. **Generate Password**
   ```python
   timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
   password = base64.b64encode(
       f"{business_shortcode}{passkey}{timestamp}".encode()
   ).decode()
   ```

3. **Initiate STK Push**
   ```python
   POST https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest
   Headers: Authorization: Bearer {access_token}
   Body: {
     "BusinessShortCode": business_shortcode,
     "Password": password,
     "Timestamp": timestamp,
     "TransactionType": "CustomerPayBillOnline",  # or CustomerBuyGoodsOnline
     "Amount": amount,
     "PartyA": phone,
     "PartyB": business_shortcode,
     "PhoneNumber": phone,
     "CallBackURL": callback_url,
     "AccountReference": external_ref,
     "TransactionDesc": f"Payment for {external_ref}"
   }
   ```

4. **Handle Callback**
   - Parse M-PESA callback JSON
   - Extract `CheckoutRequestID`, `ResultCode`, `MpesaReceiptNumber`
   - Update payment record
   - Return success response to M-PESA

---

## Frontend Changes

### Updated Checkout Flow

```typescript
async function checkout() {
  // 1. Initiate payment
  const paymentRes = await fetch("/api/pos/checkout", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Company-Id": companyId,
    },
    body: JSON.stringify({
      location_id: locationId,
      doc_number: docNumber,
      customer_name: customerName,
      customer_phone: customerPhone, // NEW: required for M-PESA
      lines: cart.map(...),
    }),
  });
  
  const { payment_id, payment_status } = await paymentRes.json();
  
  // 2. Show "Waiting for payment..." UI
  setPaymentId(payment_id);
  setPaymentStatus("pending");
  
  // 3. Poll for payment status
  const pollInterval = setInterval(async () => {
    const statusRes = await fetch(
      `/api/pos/checkout/status?payment_id=${payment_id}`,
      { headers: { "X-Company-Id": companyId } }
    );
    const { payment, sale } = await statusRes.json();
    
    if (payment.status === "paid") {
      clearInterval(pollInterval);
      // Show success, clear cart, etc.
      if (sale) {
        setCheckoutResult(sale);
        clearCart();
        setCustomerName("");
      }
    } else if (payment.status === "failed") {
      clearInterval(pollInterval);
      setCheckoutError("Payment failed");
    }
  }, 2000); // Poll every 2 seconds
  
  // Cleanup after 5 minutes
  setTimeout(() => clearInterval(pollInterval), 5 * 60 * 1000);
}
```

### UI Updates

- Add phone number input field (required for M-PESA)
- Show "Waiting for payment..." state
- Display payment status updates
- Handle payment success/failure states

---

## Error Handling

### Payment States

- **created**: Payment intent created, not yet initiated
- **pending**: STK Push sent, waiting for user action
- **paid**: Payment confirmed via callback
- **failed**: Payment failed (user cancelled, insufficient funds, etc.)
- **cancelled**: Payment cancelled by user/system
- **expired**: STK Push expired (typically after 5 minutes)

### Edge Cases

1. **Payment succeeds but QBO sync fails**
   - Retry queue or manual reconciliation
   - Store payment_id in sale record for linking

2. **Duplicate payment attempts**
   - Unique constraint prevents duplicate payments for same external_ref
   - Return existing payment_id if duplicate

3. **Webhook delivery failures**
   - M-PESA retries callbacks
   - Implement idempotency in webhook handler

4. **Payment timeout**
   - Mark as expired after 5-10 minutes
   - Allow retry with new payment_id

---

## Development Setup

### 1. M-PESA Sandbox

- Register at https://developer.safaricom.co.ke/
- Get Consumer Key/Secret
- Get Business ShortCode and PassKey
- Configure callback URL (use ngrok in dev)

### 2. Local Development

```bash
# Start payment_service
cd backend/payment_service
uvicorn app.main:app --reload --port 8005

# Expose webhook endpoint
ngrok http 8005
# Use ngrok URL in MPESA_CALLBACK_URL
```

### 3. Database

```bash
# Create payment_db container
docker run -d --name paymentdb \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_DB=payment_db \
  -p 5436:5432 \
  postgres:16
```

---

## Implementation Phases

### Phase 1: Core Service
- [ ] Create payment_service structure
- [ ] Database model and migrations
- [ ] Basic API endpoints (create, get status)
- [ ] M-PESA STK Push integration
- [ ] Webhook callback handler

### Phase 2: BFF Integration
- [ ] BFF payment endpoints
- [ ] Orchestration logic (payment → sale)
- [ ] Error handling and retries

### Phase 3: Frontend
- [ ] Phone number input
- [ ] Payment status polling
- [ ] UI states (pending, paid, failed)
- [ ] Success/failure handling

### Phase 4: Production Readiness
- [ ] Webhook security (signature validation)
- [ ] Retry mechanisms
- [ ] Monitoring and logging
- [ ] Rate limiting
- [ ] Documentation

---

## Security Considerations

1. **Webhook Validation**
   - Validate M-PESA callback signatures
   - Verify request source

2. **Phone Number Validation**
   - Format: 254XXXXXXXXX (Kenya)
   - Sanitize and validate before sending to M-PESA

3. **Sensitive Data**
   - Don't log full payment details
   - Encrypt sensitive fields if needed

4. **Rate Limiting**
   - Limit STK Push requests per customer/phone
   - Prevent abuse

---

## Future Enhancements

1. **Multiple Payment Providers**
   - Stripe integration
   - Card payments
   - Mobile money (Airtel Money, etc.)

2. **Payment Methods**
   - Store payment methods
   - Recurring payments
   - Partial payments

3. **Reporting**
   - Payment analytics
   - Reconciliation reports
   - Revenue tracking

4. **Notifications**
   - SMS/Email confirmations
   - Payment reminders
   - Receipt generation

---

## Questions to Resolve

1. **Payment → Sale Linking**
   - Should we store `payment_id` in `sales` table?
   - Or keep them separate and link via `external_ref`?

2. **Retry Strategy**
   - How to handle payment success but sale creation failure?
   - Background job queue or manual reconciliation?

3. **Partial Payments**
   - Support partial payments for large orders?
   - Or require full payment upfront?

4. **Refunds**
   - How to handle refunds?
   - Reverse QBO SalesReceipt or create Credit Memo?

---

## Next Steps

1. Review and approve this plan
2. Set up M-PESA sandbox credentials
3. Create payment_service structure
4. Implement Phase 1 (core service)
5. Test M-PESA integration
6. Integrate with BFF
7. Update frontend

---

**Ready to proceed?** Let me know if you want any changes to this plan before we start implementation!

