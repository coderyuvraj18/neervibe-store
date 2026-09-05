import uvicorn
import os
import sys

# Ensure UTF-8 encoding for Windows console output
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

# Ensure current root directory is in sys.path
root_dir = os.path.dirname(os.path.abspath(__file__))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from backend.init_db import seed_database

if __name__ == "__main__":
    print("=" * 60)
    print("[NeerVibe] Starting D2C Storefront & Admin Portal")
    print("=" * 60)
    
    # Initialize and seed database
    seed_database()
    
    print("\n[OK] Server launching at: http://localhost:8000")
    print("[OK] Storefront: http://localhost:8000/index.html")
    print("[OK] Admin Panel: http://localhost:8000/admin/index.html")
    print("[OK] API Docs:    http://localhost:8000/docs\n")
    
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=False)
