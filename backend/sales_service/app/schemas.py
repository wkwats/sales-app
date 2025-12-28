from pydantic import BaseModel, Field
from typing import Optional, List

class SaleLineIn(BaseModel):
    qbo_item_id: str = Field(..., description="QBO Item.Id from catalog-service")
    qty: float = Field(..., gt=0)
    unit_price: Optional[float] = Field(None, ge=0)


class CreateSaleIn(BaseModel):
    company_id: str
    location_id: str = Field(default="default")  # ✅ add this
    doc_number: str | None = None
    customer_name: str | None = None
    payment_reference: str | None = None
    qbo_payment_method_id: str | None = None  # QBO PaymentMethod.Id for accounting categorization
    lines: list[SaleLineIn]


class CreateSaleOut(BaseModel):
    sale_id: str
    status: str
    total: float
    qbo_salesreceipt_id: Optional[str] = None
