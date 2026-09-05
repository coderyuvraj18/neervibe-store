#!/bin/bash
# AWS EC2 Deployment Script for NeerVibe FastAPI Backend & Storefront

set -e

echo "=== 1. Updating System Packages ==="
sudo apt update && sudo apt upgrade -y

echo "=== 2. Installing Python 3.11, Nginx, and PostgreSQL Client ==="
sudo apt install -y python3.11 python3.11-venv python3-pip nginx postgresql-client

echo "=== 3. Cloning / Deploying Application ==="
APP_DIR="/var/www/neervibe"
sudo mkdir -p $APP_DIR
sudo chown -R $USER:$USER $APP_DIR

# Copy application files to /var/www/neervibe
cp -r . $APP_DIR/

cd $APP_DIR

echo "=== 4. Setting up Python Virtual Environment ==="
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r backend/requirements.txt gunicorn

echo "=== 5. Seeding Database ==="
python backend/init_db.py

echo "=== 6. Configuring Systemd Service ==="
sudo cp aws/systemd.service /etc/systemd/system/neervibe.service
sudo systemctl daemon-reload
sudo systemctl enable neervibe
sudo systemctl restart neervibe

echo "=== 7. Configuring Nginx Reverse Proxy ==="
sudo cp aws/nginx.conf /etc/nginx/sites-available/neervibe
sudo ln -sf /etc/nginx/sites-available/neervibe /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl restart nginx

echo "=== Deployment Complete! ==="
echo "NeerVibe is now live on EC2!"
