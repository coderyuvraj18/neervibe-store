from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import Response
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, date
from typing import List, Optional
import json
import re
import os
import shutil
import uuid
import csv
import io

from ..database import get_db
from ..models import Order, Product, AdminUser
from ..schemas import (
    AdminLoginInput, AdminTokenResponse, DashboardStatsResponse, 
    OrderSchema, StatusUpdateInput, StockUpdateInput,
    ProductCreateInput, ProductUpdateInput, ProductSchema
)
from ..auth import verify_password, hash_password, create_access_token, get_current_admin, verify_token_str, security
from ..config import settings
from .products import format_product

router = APIRouter(prefix="/api/admin", tags=["Admin Panel"])

def generate_slug(title: str, db: Session, product_id: Optional[int] = None) -> str:
    base_slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
    slug = base_slug
    counter = 1
    while True:
        query = db.query(Product).filter(Product.slug == slug)
        if product_id:
            query = query.filter(Product.id != product_id)
        if not query.first():
            break
        slug = f"{base_slug}-{counter}"
        counter += 1
    return slug

@router.post("/login", response_model=AdminTokenResponse)
def admin_login(payload: AdminLoginInput, db: Session = Depends(get_db)):
    admin_user = db.query(AdminUser).filter(AdminUser.email == payload.email.lower()).first()
    
    if admin_user:
        if not verify_password(payload.password, admin_user.password_hash):
            raise HTTPException(status_code=400, detail="Incorrect email or password")
    else:
        if payload.email.lower() == settings.ADMIN_EMAIL.lower() and payload.password == settings.ADMIN_PASSWORD:
            pass
        else:
            raise HTTPException(status_code=400, detail="Incorrect email or password")
            
    access_token = create_access_token({"sub": payload.email.lower()})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "admin_email": payload.email.lower()
    }

@router.get("/stats", response_model=DashboardStatsResponse)
def get_dashboard_stats(
    db: Session = Depends(get_db), 
    admin_email: str = Depends(get_current_admin)
):
    today = date.today()
    start_of_today = datetime.combine(today, datetime.min.time())
    start_of_month = datetime(today.year, today.month, 1)

    today_rev = db.query(func.sum(Order.total_amount))\
        .filter(Order.payment_status == "Paid", Order.created_at >= start_of_today)\
        .scalar() or 0.0

    month_rev = db.query(func.sum(Order.total_amount))\
        .filter(Order.payment_status == "Paid", Order.created_at >= start_of_month)\
        .scalar() or 0.0

    total_rev = db.query(func.sum(Order.total_amount))\
        .filter(Order.payment_status == "Paid")\
        .scalar() or 0.0

    total_orders = db.query(Order).count()
    pending = db.query(Order).filter(Order.fulfillment_status == "Pending").count()
    packed = db.query(Order).filter(Order.fulfillment_status == "Packed").count()
    shipped = db.query(Order).filter(Order.fulfillment_status == "Shipped").count()
    delivered = db.query(Order).filter(Order.fulfillment_status == "Delivered").count()

    products = db.query(Product).filter(Product.is_active == True).all()
    stock_list = [{"id": p.id, "title": p.title, "slug": p.slug, "stock": p.stock, "price": p.price, "image_url": p.image_url} for p in products]

    return {
        "today_revenue": round(today_rev, 2),
        "month_revenue": round(month_rev, 2),
        "total_revenue": round(total_rev, 2),
        "total_orders_count": total_orders,
        "pending_orders": pending,
        "packed_orders": packed,
        "shipped_orders": shipped,
        "delivered_orders": delivered,
        "products_stock": stock_list
    }

@router.get("/orders", response_model=List[OrderSchema])
def list_admin_orders(
    search: Optional[str] = None,
    payment_status: Optional[str] = None,
    fulfillment_status: Optional[str] = None,
    db: Session = Depends(get_db),
    admin_email: str = Depends(get_current_admin)
):
    query = db.query(Order)
    
    if search:
        s = f"%{search.strip()}%"
        query = query.filter(
            (Order.order_code.ilike(s)) |
            (Order.customer_name.ilike(s)) |
            (Order.customer_email.ilike(s)) |
            (Order.customer_phone.ilike(s))
        )
        
    if payment_status:
        query = query.filter(Order.payment_status == payment_status)
        
    if fulfillment_status:
        query = query.filter(Order.fulfillment_status == fulfillment_status)
        
    orders = query.order_by(Order.created_at.desc()).all()
    return orders

@router.get("/orders/export-csv")
def export_admin_orders_csv(
    search: Optional[str] = None,
    payment_status: Optional[str] = None,
    fulfillment_status: Optional[str] = None,
    token: Optional[str] = None,
    db: Session = Depends(get_db),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
):
    token_str = credentials.credentials if credentials else token
    if not token_str:
        raise HTTPException(status_code=401, detail="Authentication token required")
    admin_email = verify_token_str(token_str)

    query = db.query(Order)
    
    if search:
        s = f"%{search.strip()}%"
        query = query.filter(
            (Order.order_code.ilike(s)) |
            (Order.customer_name.ilike(s)) |
            (Order.customer_email.ilike(s)) |
            (Order.customer_phone.ilike(s))
        )
        
    if payment_status:
        query = query.filter(Order.payment_status == payment_status)
        
    if fulfillment_status:
        query = query.filter(Order.fulfillment_status == fulfillment_status)
        
    orders = query.order_by(Order.created_at.desc()).all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header Row
    writer.writerow([
        "Order Code", "Date & Time", "Customer Name", "Customer Email", "Customer Phone",
        "Address Line 1", "Address Line 2", "City", "State", "Pincode",
        "Items Ordered", "Shipping Fee (INR)", "Total Amount (INR)",
        "Payment Status", "Fulfillment Status", "Razorpay Order ID", "Razorpay Payment ID"
    ])
    
    for o in orders:
        items_str = "; ".join([f"{item.product_title} (x{item.quantity})" for item in o.items])
        writer.writerow([
            o.order_code,
            o.created_at.strftime("%Y-%m-%d %H:%M:%S") if o.created_at else "",
            o.customer_name,
            o.customer_email,
            o.customer_phone,
            o.address_line1,
            o.address_line2 or "",
            o.city,
            o.state,
            o.pincode,
            items_str,
            f"{o.shipping_fee:.2f}",
            f"{o.total_amount:.2f}",
            o.payment_status,
            o.fulfillment_status,
            o.razorpay_order_id or "",
            o.razorpay_payment_id or ""
        ])
        
    csv_content = output.getvalue()
    today_str = date.today().strftime("%Y%m%d")
    filename = f"NeerVibe_Orders_{today_str}.csv"
    
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.patch("/orders/{order_id}/status")
def update_order_status(
    order_id: int, 
    payload: StatusUpdateInput, 
    db: Session = Depends(get_db),
    admin_email: str = Depends(get_current_admin)
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
        
    order.fulfillment_status = payload.fulfillment_status
    db.commit()
    return {"status": "success", "message": f"Order fulfillment status updated to {payload.fulfillment_status}"}

@router.put("/stock")
def update_product_stock(
    payload: StockUpdateInput,
    db: Session = Depends(get_db),
    admin_email: str = Depends(get_current_admin)
):
    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
        
    product.stock = max(0, payload.stock)
    db.commit()
    return {"status": "success", "message": f"Stock updated to {product.stock} for {product.title}"}

# --- Product Catalog Management Endpoints ---

@router.post("/products", response_model=ProductSchema)
def create_product(
    payload: ProductCreateInput,
    db: Session = Depends(get_db),
    admin_email: str = Depends(get_current_admin)
):
    slug = generate_slug(payload.title, db)
    new_product = Product(
        slug=slug,
        title=payload.title.strip(),
        subtitle=payload.subtitle.strip() if payload.subtitle else None,
        price=payload.price,
        mrp=payload.mrp if payload.mrp else payload.price * 1.25,
        size=payload.size.strip(),
        description=payload.description.strip(),
        benefits_json=json.dumps(payload.benefits),
        nutrition_json=json.dumps(payload.nutrition),
        stock=payload.stock,
        image_url=payload.image_url,
        is_active=True
    )
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    return format_product(new_product)

@router.put("/products/{product_id}", response_model=ProductSchema)
def update_product(
    product_id: int,
    payload: ProductUpdateInput,
    db: Session = Depends(get_db),
    admin_email: str = Depends(get_current_admin)
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    if payload.title is not None:
        product.title = payload.title.strip()
        product.slug = generate_slug(payload.title, db, product_id)
    if payload.subtitle is not None:
        product.subtitle = payload.subtitle.strip()
    if payload.price is not None:
        product.price = payload.price
    if payload.mrp is not None:
        product.mrp = payload.mrp
    if payload.size is not None:
        product.size = payload.size.strip()
    if payload.description is not None:
        product.description = payload.description.strip()
    if payload.benefits is not None:
        product.benefits_json = json.dumps(payload.benefits)
    if payload.nutrition is not None:
        product.nutrition_json = json.dumps(payload.nutrition)
    if payload.stock is not None:
        product.stock = max(0, payload.stock)
    if payload.image_url is not None:
        product.image_url = payload.image_url
    if payload.is_active is not None:
        product.is_active = payload.is_active

    db.commit()
    db.refresh(product)
    return format_product(product)

@router.delete("/products/{product_id}")
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    admin_email: str = Depends(get_current_admin)
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
        
    product.is_active = False # Soft delete to preserve order history
    db.commit()
    return {"status": "success", "message": f"Product '{product.title}' has been removed from catalog"}

@router.post("/upload-image")
def upload_product_image(
    file: UploadFile = File(...),
    admin_email: str = Depends(get_current_admin)
):
    images_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "static", "images"))
    os.makedirs(images_dir, exist_ok=True)
    
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".jpg", ".jpeg", ".png", ".webp"]:
        ext = ".jpg"
        
    unique_filename = f"prod_{uuid.uuid4().hex[:10]}{ext}"
    target_path = os.path.join(images_dir, unique_filename)
    
    with open(target_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    return {"image_url": f"/images/{unique_filename}"}
