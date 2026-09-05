from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import json

from ..database import get_db
from ..models import Product
from ..schemas import ProductSchema

router = APIRouter(prefix="/api/products", tags=["Products"])

def format_product(prod: Product) -> dict:
    benefits = json.loads(prod.benefits_json) if prod.benefits_json else []
    nutrition = json.loads(prod.nutrition_json) if prod.nutrition_json else {}
    return {
        "id": prod.id,
        "slug": prod.slug,
        "title": prod.title,
        "subtitle": prod.subtitle,
        "price": prod.price,
        "mrp": prod.mrp,
        "size": prod.size,
        "description": prod.description,
        "benefits": benefits,
        "nutrition": nutrition,
        "stock": prod.stock,
        "image_url": prod.image_url,
        "is_active": prod.is_active
    }

@router.get("", response_model=List[ProductSchema])
def get_all_products(db: Session = Depends(get_db)):
    products = db.query(Product).filter(Product.is_active == True).all()
    return [format_product(p) for p in products]

@router.get("/{slug}", response_model=ProductSchema)
def get_product_by_slug(slug: str, db: Session = Depends(get_db)):
    prod = db.query(Product).filter(Product.slug == slug, Product.is_active == True).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    return format_product(prod)
