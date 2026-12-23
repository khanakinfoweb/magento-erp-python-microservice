from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app

# Separate Test Database (taaki aapka asli DB kharab na ho)
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test_ecommerce.db"
engine = create_engine(SQLALCHEMY_TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

def test_full_order_sync_flow():
    # 1. Register Service Account
    res = client.post("/api/v1/auth/register", json={
        "email": "test@magento.com",
        "password": "strongpassword123"
    })
    assert res.status_code == 201

    # 2. Login & Get JWT Token
    login_res = client.post("/api/v1/auth/login", json={
        "email": "test@magento.com",
        "password": "strongpassword123"
    })
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Create Inventory Item
    inv_res = client.post("/api/v1/inventory", json={
        "sku": "IPHONE-16-PRO",
        "name": "iPhone 16 Pro",
        "stock_qty": 10,
        "low_stock_threshold": 3
    }, headers=headers)
    assert inv_res.status_code == 201

    # 4. Trigger Order Webhook (Qty 8 -> leaves 2, triggers Low Stock Alert)
    order_res = client.post("/api/v1/orders/webhook", json={
        "magento_order_id": "MAG-90001",
        "customer_email": "buyer@example.com",
        "grand_total": 1200.00,
        "items": [
            {"sku": "IPHONE-16-PRO", "qty_ordered": 8, "price": 150.00}
        ]
    }, headers=headers)
    assert order_res.status_code == 201
    data = order_res.json()
    assert data["magento_order_id"] == "MAG-90001"
    assert len(data["low_stock_alerts"]) == 1

    # 5. Test Idempotency (Duplicate Order must fail with 400)
    dup_res = client.post("/api/v1/orders/webhook", json={
        "magento_order_id": "MAG-90001",
        "customer_email": "buyer@example.com",
        "grand_total": 1200.00,
        "items": [
            {"sku": "IPHONE-16-PRO", "qty_ordered": 1, "price": 150.00}
        ]
    }, headers=headers)
    assert dup_res.status_code == 400
