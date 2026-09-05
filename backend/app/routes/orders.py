from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import random
import string
from datetime import datetime

from ..database import get_db
from ..models import Product, Order, OrderItem
from ..schemas import CreateOrderInput, OrderSchema
from ..razorpay_client import create_razorpay_order
from ..config import settings

router = APIRouter(prefix="/api/orders", tags=["Orders"])

def generate_order_code() -> str:
    digits = ''.join(random.choices(string.digits, k=5))
    return f"NV-{digits}"

@router.post("")
def create_order(payload: CreateOrderInput, db: Session = Depends(get_db)):
    if not payload.items:
        raise HTTPException(status_code=400, detail="Cart cannot be empty")
        
    subtotal = 0.0
    order_items_to_create = []
    
    for item in payload.items:
        product = db.query(Product).filter(Product.id == item.product_id, Product.is_active == True).first()
        if not product:
            raise HTTPException(status_code=404, detail=f"Product ID {item.product_id} not found")
        if product.stock < item.quantity:
            raise HTTPException(
                status_code=400, 
                detail=f"Insufficient stock for {product.title}. Only {product.stock} left in stock."
            )
            
        line_total = product.price * item.quantity
        subtotal += line_total
        
        order_items_to_create.append({
            "product_id": product.id,
            "product_title": product.title,
            "unit_price": product.price,
            "quantity": item.quantity,
            "line_total": line_total
        })
        
    # Free shipping above ₹500, else ₹50
    shipping_fee = 0.0 if subtotal >= 500.0 else 50.0
    total_amount = subtotal + shipping_fee
    
    order_code = generate_order_code()
    
    # Save Order to DB
    new_order = Order(
        order_code=order_code,
        customer_name=payload.customer_name.strip(),
        customer_email=payload.customer_email.strip().lower(),
        customer_phone=payload.customer_phone.strip(),
        address_line1=payload.address_line1.strip(),
        address_line2=payload.address_line2.strip() if payload.address_line2 else None,
        city=payload.city.strip(),
        state=payload.state.strip(),
        pincode=payload.pincode.strip(),
        total_amount=total_amount,
        shipping_fee=shipping_fee,
        payment_status="Pending",
        fulfillment_status="Pending"
    )
    
    db.add(new_order)
    db.commit()
    db.refresh(new_order)
    
    # Save Order Items
    for item_data in order_items_to_create:
        oi = OrderItem(
            order_id=new_order.id,
            **item_data
        )
        db.add(oi)
        
    db.commit()
    
    # Create Razorpay Order
    rp_order = create_razorpay_order(total_amount, order_code)
    razorpay_order_id = rp_order.get("id")
    
    new_order.razorpay_order_id = razorpay_order_id
    db.commit()
    
    return {
        "order_code": order_code,
        "total_amount": total_amount,
        "shipping_fee": shipping_fee,
        "razorpay_order_id": razorpay_order_id,
        "razorpay_key_id": settings.RAZORPAY_KEY_ID,
        "customer_name": new_order.customer_name,
        "customer_email": new_order.customer_email,
        "customer_phone": new_order.customer_phone
    }

@router.get("/{order_code}", response_model=OrderSchema)
def get_order_by_code(order_code: str, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.order_code == order_code).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order
