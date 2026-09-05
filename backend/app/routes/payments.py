from fastapi import APIRouter, Depends, HTTPException, Request, Header
from sqlalchemy.orm import Session
import json

from ..database import get_db
from ..models import Order, Product
from ..schemas import VerifyPaymentInput
from ..razorpay_client import verify_payment_signature, verify_webhook_signature

router = APIRouter(prefix="/api/payments", tags=["Payments"])

def process_order_payment_success(order: Order, payment_id: str, signature: str, db: Session):
    """Marks order as paid and deducts product stock."""
    if order.payment_status == "Paid":
        return # Already processed

    order.payment_status = "Paid"
    order.razorpay_payment_id = payment_id
    order.razorpay_signature = signature

    # Deduct product stock
    for item in order.items:
        product = db.query(Product).filter(Product.id == item.product_id).first()
        if product:
            product.stock = max(0, product.stock - item.quantity)
            
    db.commit()

@router.post("/verify")
def verify_payment(payload: VerifyPaymentInput, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.order_code == payload.order_code).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    is_valid = verify_payment_signature(
        payload.razorpay_order_id,
        payload.razorpay_payment_id,
        payload.razorpay_signature
    )

    if not is_valid:
        order.payment_status = "Failed"
        db.commit()
        raise HTTPException(status_code=400, detail="Invalid payment signature")

    process_order_payment_success(order, payload.razorpay_payment_id, payload.razorpay_signature, db)
    return {"status": "success", "message": "Payment verified successfully", "order_code": order.order_code}

@router.post("/webhook")
async def razorpay_webhook(request: Request, db: Session = Depends(get_db)):
    body_bytes = await request.body()
    signature = request.headers.get("X-Razorpay-Signature", "")
    
    if not verify_webhook_signature(body_bytes, signature):
        raise HTTPException(status_code=400, detail="Invalid webhook signature")
        
    try:
        data = json.loads(body_bytes.decode("utf-8"))
        event = data.get("event")
        
        if event in ["payment.captured", "order.paid"]:
            payload_entity = data.get("payload", {}).get("payment", {}).get("entity", {})
            if not payload_entity:
                payload_entity = data.get("payload", {}).get("order", {}).get("entity", {})
                
            rp_order_id = payload_entity.get("order_id") or payload_entity.get("id")
            payment_id = payload_entity.get("id", "wh_captured")
            
            if rp_order_id:
                order = db.query(Order).filter(Order.razorpay_order_id == rp_order_id).first()
                if order:
                    process_order_payment_success(order, payment_id, "webhook_verified", db)
    except Exception as e:
        print(f"Webhook processing error: {e}")
        
    return {"status": "ok"}
