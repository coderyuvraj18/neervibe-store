import os
import sys
import json

# Ensure app package is in sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import engine, SessionLocal, Base
from app.models import Product, AdminUser
from app.auth import hash_password
from app.config import settings

def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    try:
        # Seed Products if empty
        if db.query(Product).count() == 0:
            amla_benefits = [
                "100% Pure, Organic & Cold-Pressed Amla Juice",
                "Rich in Natural Vitamin C & Antioxidants",
                "Boosts Immunity, Digestibility & Metabolic Rate",
                "Promotes Hair Growth & Radiant Skin Health",
                "Zero Added Water, Sugar, or Artificial Flavors"
            ]
            amla_nutrition = {
                "Energy": "24 kcal",
                "Vitamin C": "600 mg (100% RDA)",
                "Carbohydrates": "5.2 g",
                "Natural Sugars": "0 g Added",
                "Proteins": "0.5 g",
                "Calcium": "25 mg"
            }
            
            aloe_benefits = [
                "100% Organic Cold-Pressed Inner Leaf Gel & Fiber",
                "Deep Cellular Hydration & Liver Detoxification",
                "Soothes Digestive Tract & Acid Reflux Relief",
                "Enhances Natural Glow & Skin Hydration",
                "Pure & Unprocessed with Zero Additives"
            ]
            aloe_nutrition = {
                "Energy": "18 kcal",
                "Dietary Fiber": "2.1 g",
                "Carbohydrates": "3.8 g",
                "Natural Sugars": "0 g Added",
                "Sodium": "12 mg",
                "Magnesium": "15 mg"
            }

            p1 = Product(
                slug="amla-juice",
                title="Cold-Pressed Organic Amla Juice",
                subtitle="Pure Vitamin C Powerhouse for Immunity & Radiant Hair",
                price=299.0,
                mrp=399.0,
                size="500 ml",
                description="NeerVibe Organic Amla Juice is extracted from handpicked wild Indian gooseberries using slow cold-press extraction to retain maximum Vitamin C, polyphenols, and active bio-nutrients. Free from water dilution, synthetic colors, or added sugars.",
                benefits_json=json.dumps(amla_benefits),
                nutrition_json=json.dumps(amla_nutrition),
                stock=100,
                image_url="/images/ref_img_2.jpg",
                is_active=True
            )

            p2 = Product(
                slug="aloe-vera-juice",
                title="Pure Organic Aloe Vera Juice",
                subtitle="Nourishing Gut Cleanser & Hydration Bio-Booster",
                price=249.0,
                mrp=349.0,
                size="500 ml",
                description="Extracted directly from mature, organic Aloe Vera inner leaf gel with natural pulp fiber. NeerVibe Aloe Vera Juice naturally calms acidity, supports gut flora balance, and nourishes skin hydration from within.",
                benefits_json=json.dumps(aloe_benefits),
                nutrition_json=json.dumps(aloe_nutrition),
                stock=100,
                image_url="/images/ref_img_4.jpg",
                is_active=True
            )

            db.add(p1)
            db.add(p2)
            print("Successfully seeded products: Amla Juice & Aloe Vera Juice.")

        # Seed Admin User if empty
        if db.query(AdminUser).count() == 0:
            admin = AdminUser(
                email=settings.ADMIN_EMAIL.lower(),
                password_hash=hash_password(settings.ADMIN_PASSWORD)
            )
            db.add(admin)
            print(f"Created default admin user: {settings.ADMIN_EMAIL}")

        db.commit()
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
