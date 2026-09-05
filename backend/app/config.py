import os
from pydantic import BaseModel

class Settings(BaseModel):
    APP_NAME: str = "NeerVibe D2C Store"
    DEBUG: bool = True
    
    # Database URL: defaults to SQLite for zero-config local dev, switches to Postgres in AWS RDS
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./neervibe.db")
    
    # Admin Credentials
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "admin@neervibe.com")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "NeerVibe@2026Admin")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "super-secret-neervibe-jwt-key-change-in-prod-2026")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440 # 24 hours
    
    # Razorpay Integration (Test keys default, override in .env for production)
    RAZORPAY_KEY_ID: str = os.getenv("RAZORPAY_KEY_ID", "rzp_test_NeerVibeKey123")
    RAZORPAY_KEY_SECRET: str = os.getenv("RAZORPAY_KEY_SECRET", "razorpay_secret_key_mock_12345")
    RAZORPAY_WEBHOOK_SECRET: str = os.getenv("RAZORPAY_WEBHOOK_SECRET", "neervibe_wh_secret_8921")

settings = Settings()
