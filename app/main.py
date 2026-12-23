import logging
from fastapi import FastAPI
from app.database import Base, engine
from app.routes import auth_routes, orders

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

# Create database tables automatically on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Magento 2 Enterprise Order & Inventory Microservice",
    description="Async microservice handling Magento webhooks, stock deduction, JWT auth, and ERP sync.",
    version="1.0.0"
)

# Include Routers
app.include_router(auth_routes.router)
app.include_router(orders.router)


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "healthy", "service": "ecommerce-microservice"}
