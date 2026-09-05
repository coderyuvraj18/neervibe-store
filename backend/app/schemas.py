from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime

class ProductSchema(BaseModel):
    id: int
    slug: str
    title: str
    subtitle: Optional[str] = None
    price: float
    mrp: Optional[float] = None
    size: str
    description: str
    benefits: List[str] = []
    nutrition: dict = {}
    stock: int
    image_url: str
    is_active: bool

    class Config:
        from_attributes = True

class ProductCreateInput(BaseModel):
    title: str
    subtitle: Optional[str] = None
    price: float
    mrp: Optional[float] = None
    size: str
    description: str
    benefits: List[str] = []
    nutrition: Dict[str, Any] = {}
    stock: int = 100
    image_url: str

class ProductUpdateInput(BaseModel):
    title: Optional[str] = None
    subtitle: Optional[str] = None
    price: Optional[float] = None
    mrp: Optional[float] = None
    size: Optional[str] = None
    description: Optional[str] = None
    benefits: Optional[List[str]] = None
    nutrition: Optional[Dict[str, Any]] = None
    stock: Optional[int] = None
    image_url: Optional[str] = None
    is_active: Optional[bool] = None

class CartItemInput(BaseModel):
    product_id: int
    quantity: int

class CreateOrderInput(BaseModel):
    customer_name: str
    customer_email: EmailStr
    customer_phone: str
    address_line1: str
    address_line2: Optional[str] = None
    city: str
    state: str
    pincode: str
    items: List[CartItemInput]

class OrderItemSchema(BaseModel):
    id: int
    product_id: int
    product_title: str
    unit_price: float
    quantity: int
    line_total: float

    class Config:
        from_attributes = True

class OrderSchema(BaseModel):
    id: int
    order_code: str
    customer_name: str
    customer_email: str
    customer_phone: str
    address_line1: str
    address_line2: Optional[str] = None
    city: str
    state: str
    pincode: str
    total_amount: float
    shipping_fee: float
    payment_status: str
    fulfillment_status: str
    razorpay_order_id: Optional[str] = None
    razorpay_payment_id: Optional[str] = None
    items: List[OrderItemSchema] = []
    created_at: datetime

    class Config:
        from_attributes = True

class VerifyPaymentInput(BaseModel):
    order_code: str
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str

class AdminLoginInput(BaseModel):
    email: EmailStr
    password: str

class AdminTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    admin_email: str

class StatusUpdateInput(BaseModel):
    fulfillment_status: str

class StockUpdateInput(BaseModel):
    product_id: int
    stock: int

class DashboardStatsResponse(BaseModel):
    today_revenue: float
    month_revenue: float
    total_revenue: float
    total_orders_count: int
    pending_orders: int
    packed_orders: int
    shipped_orders: int
    delivered_orders: int
    products_stock: List[dict]
