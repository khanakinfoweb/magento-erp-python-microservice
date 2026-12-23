from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class InventoryCreate(BaseModel):
    sku: str = Field(min_length=2)
    name: str = Field(min_length=2)
    stock_qty: int = Field(ge=0)
    low_stock_threshold: int = Field(default=5, ge=0)

class InventoryResponse(InventoryCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)

class OrderItemIn(BaseModel):
    sku: str
    qty_ordered: int = Field(gt=0)
    price: float = Field(ge=0)

class OrderWebhookIn(BaseModel):
    magento_order_id: str
    customer_email: EmailStr
    grand_total: float = Field(ge=0)
    items: List[OrderItemIn] = Field(min_length=1)

class OrderItemOut(OrderItemIn):
    id: int
    model_config = ConfigDict(from_attributes=True)

class OrderOut(BaseModel):
    id: int
    magento_order_id: str
    customer_email: str
    grand_total: float
    status: str
    created_at: datetime
    items: List[OrderItemOut]
    low_stock_alerts: Optional[List[str]] = None
    model_config = ConfigDict(from_attributes=True)
