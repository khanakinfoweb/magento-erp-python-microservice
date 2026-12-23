import logging
import time
from typing import List
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import SessionLocal, get_db
from app.models import InventoryItem, Order, OrderItem, User
from app.schemas import InventoryCreate, InventoryResponse, OrderOut, OrderWebhookIn

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["Inventory & Orders"])


# Background Worker: ERP Sync Simulation (Magento Message Queue jaisa)
def sync_order_to_erp_task(magento_order_id: str):
    logger.info(f"[BACKGROUND] Starting ERP sync for Order #{magento_order_id}...")
    time.sleep(5)  # Simulate external ERP API latency

    db = SessionLocal()
    try:
        order = db.query(Order).filter(Order.magento_order_id == magento_order_id).first()
        if order:
            order.status = "SYNCED_TO_ERP"
            db.commit()
            logger.info(f"[BACKGROUND] Order #{magento_order_id} synced successfully!")
    except Exception as e:
        logger.error(f"[BACKGROUND] Failed syncing Order #{magento_order_id}: {str(e)}")
    finally:
        db.close()


# 1. Add or Update Product Inventory
@router.post("/inventory", response_model=InventoryResponse, status_code=status.HTTP_201_CREATED)
def upsert_inventory(
    item_in: InventoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    item = db.query(InventoryItem).filter(InventoryItem.sku == item_in.sku).first()
    if item:
        item.name = item_in.name
        item.stock_qty = item_in.stock_qty
        item.low_stock_threshold = item_in.low_stock_threshold
    else:
        item = InventoryItem(**item_in.model_dump())
        db.add(item)

    db.commit()
    db.refresh(item)
    return item


# 2. Get All Inventory
@router.get("/inventory", response_model=List[InventoryResponse])
def list_inventory(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(InventoryItem).all()


# 3. Magento Order Webhook Endpoint
@router.post("/orders/webhook", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def process_magento_order(
    payload: OrderWebhookIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Check duplicate order (Idempotency - Senior Backend Concept)
    existing_order = db.query(Order).filter(
        Order.magento_order_id == payload.magento_order_id
    ).first()
    if existing_order:
        raise HTTPException(status_code=400, detail="Order already processed")

    low_stock_alerts = []

    # Validate & Deduct Stock
    for item in payload.items:
        inv_item = db.query(InventoryItem).filter(InventoryItem.sku == item.sku).first()
        if not inv_item:
            raise HTTPException(status_code=404, detail=f"SKU {item.sku} not found in inventory")
        if inv_item.stock_qty < item.qty_ordered:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient stock for SKU {item.sku}. Available: {inv_item.stock_qty}"
            )

        inv_item.stock_qty -= item.qty_ordered
        if inv_item.stock_qty <= inv_item.low_stock_threshold:
            low_stock_alerts.append(
                f"LOW STOCK ALERT: {item.sku} has only {inv_item.stock_qty} units left!"
            )

    # Save Order & Order Items
    new_order = Order(
        magento_order_id=payload.magento_order_id,
        customer_email=payload.customer_email,
        grand_total=payload.grand_total,
        status="PROCESSING"
    )
    db.add(new_order)
    db.flush()  # Get new_order.id before commit

    for item in payload.items:
        order_item = OrderItem(
            order_id=new_order.id,
            sku=item.sku,
            qty_ordered=item.qty_ordered,
            price=item.price
        )
        db.add(order_item)

    db.commit()
    db.refresh(new_order)

    # Trigger Async Background ERP Sync
    background_tasks.add_task(sync_order_to_erp_task, new_order.magento_order_id)

    # Attach alerts to response
    response_data = OrderOut.model_validate(new_order)
    response_data.low_stock_alerts = low_stock_alerts
    return response_data


# 4. Get All Synced Orders
@router.get("/orders", response_model=List[OrderOut])
def list_orders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(Order).all()
