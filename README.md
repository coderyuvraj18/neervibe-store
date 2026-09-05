# 🌿 NeerVibe — Production D2C E-commerce Platform

A complete, deploy-ready, production-grade online store built for **NeerVibe**, a premier Indian D2C consumer wellness brand selling pure, cold-pressed **Amla Juice** and **Aloe Vera Juice**.

This repository contains the complete end-to-end codebase: pure HTML/CSS/JS luxury storefront, Python FastAPI backend, server-verified Razorpay payments with webhooks, PostgreSQL/SQLite database persistence, non-technical admin dashboard, and AWS deployment scripts.

---

## 🏗️ Architecture & Tech Stack Justification

| Layer | Technology | Rationale |
| :--- | :--- | :--- |
| **Frontend** | Plain HTML5, Vanilla CSS3, Vanilla JS | Zero build steps, instant load performance, maximum SEO indexing, static asset hostability via S3/CloudFront. No heavy JS frameworks required. |
| **Backend** | **Python FastAPI** | Selected over Flask for its high-performance asynchronous HTTP handling, built-in Pydantic request data validation, OpenAPI/Swagger documentation, and native static file serving. |
| **Database** | SQL (SQLite / PostgreSQL) | Uses SQLAlchemy ORM. Zero-config SQLite for instant local dev, seamlessly connecting to **AWS RDS PostgreSQL** via `DATABASE_URL` in production. |
| **Payments** | Razorpay Checkout SDK | Real-time Razorpay modal payments with server-side HMAC-SHA256 signature verification (`/api/payments/verify`) and webhook listener (`/api/webhooks/razorpay`). |
| **Admin** | HTML/CSS/JS Panel | Login-protected (`/admin`), non-technical interface with live revenue metrics (today, month, total), searchable orders, fulfillment status updates, and low-stock alerts. |

---

## 🚀 Quick Start — Running Locally

### Prerequisites
- Python 3.11+ (or portable Python)
- Node.js (Optional, not required for build)

### Step 1: Install Python Dependencies
```bash
# Navigate to project directory
cd neervibe-store

# Install required Python packages
pip install -r backend/requirements.txt
```

### Step 2: Configure Environment Variables
Copy `.env.example` to `.env` (already configured out-of-the-box for local testing):
```bash
cp backend/.env.example backend/.env
```

### Step 3: Launch Local Server
Run the single-command application launcher:
```bash
python run.py
```
This automatically initializes the SQL database, seeds product data & admin credentials, and starts the server at **`http://localhost:8000`**.

### Local Access Links:
- 🛒 **Storefront**: [http://localhost:8000/index.html](http://localhost:8000/index.html)
- 🧪 **Amla Juice PDP**: [http://localhost:8000/amla-juice.html](http://localhost:8000/amla-juice.html)
- 🧪 **Aloe Vera Juice PDP**: [http://localhost:8000/aloe-vera-juice.html](http://localhost:8000/aloe-vera-juice.html)
- 💳 **Checkout**: [http://localhost:8000/checkout.html](http://localhost:8000/checkout.html)
- 🔑 **Admin Portal**: [http://localhost:8000/admin/index.html](http://localhost:8000/admin/index.html)
  - **Email**: `admin@neervibe.com`
  - **Password**: `NeerVibe@2026Admin`
- 📖 **API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 💳 Razorpay Payments: Switching Test Mode → Live Production Keys

NeerVibe uses server-created Razorpay Orders to ensure no unverified or client-manipulated orders can be marked as paid.

### Test Mode (Current Setup)
Default keys in `.env`:
```env
RAZORPAY_KEY_ID=rzp_test_NeerVibeKey123
RAZORPAY_KEY_SECRET=razorpay_secret_key_mock_12345
RAZORPAY_WEBHOOK_SECRET=neervibe_wh_secret_8921
```

### Live Production Setup (Post KYC Approval)
1. Log in to your [Razorpay Dashboard](https://dashboard.razorpay.com/).
2. Switch toggle to **Live Mode**.
3. Generate **API Keys** under Settings → API Keys.
4. Update `backend/.env` (or EC2 Environment Variables):
```env
RAZORPAY_KEY_ID=rzp_live_YourActualLiveKeyHere
RAZORPAY_KEY_SECRET=YourActualLiveSecretHere
RAZORPAY_WEBHOOK_SECRET=YourConfiguredWebhookSecret
```
5. Set up Webhook in Razorpay Dashboard:
   - **URL**: `https://yourdomain.com/api/payments/webhook`
   - **Events**: `payment.captured`, `order.paid`
   - **Secret**: Enter the value set in `RAZORPAY_WEBHOOK_SECRET`.

---

## ☁️ AWS Production Deployment Instructions

### Architecture Overview
- **Backend Service**: AWS EC2 (t3.micro / t3.small) or AWS Elastic Beanstalk
- **Database**: AWS RDS PostgreSQL
- **Static Assets / CDN**: AWS S3 + CloudFront (or served directly via FastAPI/Nginx)

### 1. Provision AWS RDS PostgreSQL
1. Create an Amazon RDS PostgreSQL instance (Free Tier eligible).
2. Note the endpoint (e.g. `neervibe-db.xxxx.ap-south-1.rds.amazonaws.com`).
3. Update `DATABASE_URL` in `backend/.env`:
   ```env
   DATABASE_URL=postgresql://neervibe_admin:YourStrongPassword@neervibe-db.xxxx.ap-south-1.rds.amazonaws.com:5432/neervibe
   ```

### 2. Deploy Backend on AWS EC2
1. Launch an Ubuntu 22.04 LTS EC2 Instance.
2. Allow inbound ports **80 (HTTP)**, **443 (HTTPS)**, and **22 (SSH)** in Security Group.
3. SSH into instance:
   ```bash
   ssh -i your-key.pem ubuntu@ec2-ip-address
   ```
4. Clone repo and run deployment script:
   ```bash
   git clone https://github.com/your-org/neervibe-store.git
   cd neervibe-store
   chmod +x aws/deploy_ec2.sh
   ./aws/deploy_ec2.sh
   ```

### 3. Optional: Host Static Frontend on S3 & CloudFront
To offload static file hosting to AWS S3 & CloudFront CDN:
```bash
chmod +x aws/deploy_s3.sh
./aws/deploy_s3.sh
```

---

## 📦 Project Directory Tree

```
neervibe-store/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                # FastAPI main application & static mount
│   │   ├── config.py              # Environment variables configuration
│   │   ├── database.py            # SQLAlchemy database engine & session
│   │   ├── models.py              # SQL models (Products, Orders, Items, Admin)
│   │   ├── schemas.py             # Pydantic API validation schemas
│   │   ├── auth.py                # Admin password hashing & JWT tokens
│   │   ├── razorpay_client.py     # Razorpay order creation & HMAC verification
│   │   └── routes/
│   │       ├── products.py        # /api/products GET
│   │       ├── orders.py          # /api/orders POST & GET
│   │       ├── payments.py        # /api/payments/verify & /api/payments/webhook
│   │       └── admin.py           # /api/admin/* login, stats, orders, stock
│   ├── requirements.txt
│   ├── init_db.py                 # Database table creation & seeding
│   ├── .env.example
│   └── .env
├── static/                        # Plain HTML/CSS/JS Storefront & Admin UI
│   ├── css/
│   │   ├── style.css              # Storefront design system & responsive styling
│   │   └── admin.css              # Admin panel stylesheet
│   ├── js/
│   │   ├── app.js                 # Cart state, micro-interactions, drawer
│   │   ├── checkout.js            # Razorpay SDK checkout integration
│   │   └── admin.js               # Admin live dashboard & order status manager
│   ├── images/                    # Reference product photography
│   ├── index.html                 # Main Storefront Homepage
│   ├── amla-juice.html            # Amla Juice PDP
│   ├── aloe-vera-juice.html       # Aloe Vera Juice PDP
│   ├── checkout.html              # Checkout & Razorpay payment page
│   ├── order-success.html         # Order confirmation & receipt page
│   └── admin/
│       ├── index.html             # Admin Login
│       └── dashboard.html         # Non-technical Shop Manager Dashboard
├── aws/
│   ├── deploy_ec2.sh              # EC2 automated deployment script
│   ├── deploy_s3.sh               # S3 static sync script
│   ├── nginx.conf                 # Nginx reverse proxy configuration
│   └── systemd.service            # Production Gunicorn/Uvicorn systemd unit
├── README.md                      # Complete guide
└── run.py                         # Application launcher script
```

---

## 🛡️ Security & Quality Assurance Features
- **Server-Side Razorpay Verification**: Order creation happens strictly server-side. Payment signatures are verified using secret HMAC keys before marking any order as paid.
- **Webhook Protection**: Webhook listener (`/api/webhooks/razorpay`) processes `order.paid` events asynchronously so orders are fulfilled even if the user closes their browser window.
- **Data Protection**: Prepared SQL statements via SQLAlchemy prevent SQL Injection. XSS protection on all user inputs. Password hashing for Admin accounts.
- **Stock Tracking**: Inventory is checked before order creation and automatically deducted upon successful payment verification.
