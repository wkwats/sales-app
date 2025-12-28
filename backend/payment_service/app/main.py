from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.db import Base, engine
from app.routes import payments, webhooks

app = FastAPI(title="payment-service", version="0.1.0")

# CORS (adjust as needed)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(payments.router)
app.include_router(webhooks.router)


@app.on_event("startup")
async def startup():
    """Create database tables on startup."""
    import sys
    import asyncio
    
    # Import models to ensure they're registered
    from app.models import Payment
    
    # Retry logic with exponential backoff
    max_retries = 3
    for attempt in range(max_retries):
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all, checkfirst=True)
            print(f"✅ Payment service: Database tables created successfully (attempt {attempt + 1})", file=sys.stderr)
            return
        except Exception as e:
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt
                print(f"⚠️ Warning: Could not create tables on attempt {attempt + 1}: {e}. Retrying in {wait_time}s...", file=sys.stderr)
                await asyncio.sleep(wait_time)
            else:
                print(f"❌ Error: Failed to create tables after {max_retries} attempts: {e}", file=sys.stderr)

# Background task to expire payments (optional, can be moved to cron job)
@app.on_event("startup")
async def start_expiration_checker():
    """Start background task to check for expired payments."""
    # In production, use a proper task queue or cron job
    # This is a placeholder
    pass


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"ok": True, "service": "payment-service"}

