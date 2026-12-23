# Magento 2 Enterprise Order & Inventory Microservice

A production-ready asynchronous backend microservice built with **Python (FastAPI)**, **PostgreSQL**, **SQLAlchemy**, and **Docker** to decouple heavy ERP synchronization and inventory management from Magento 2 monoliths.

## Key Engineering Features
- **JWT Authentication:** Stateless Bearer token security for service-to-service communication.
- **Idempotent Webhooks:** Prevents duplicate Magento order processing using unique constraints and pre-checks.
- **Atomic Inventory Deduction:** Validates stock availability and triggers real-time low-stock alerts.
- **Asynchronous Background Workers:** Offloads slow external ERP API calls using FastAPI `BackgroundTasks` (similar to Magento RabbitMQ consumers).
- **Automated Testing:** End-to-end integration tests with `pytest` and isolated test databases.
- **Containerized Deployment:** Multi-container setup (`API + PostgreSQL`) via Docker Compose.

## Tech Stack
- **Framework:** FastAPI, Uvicorn
- **Database & ORM:** PostgreSQL, SQLite, SQLAlchemy, Pydantic v2
- **Security:** PyJWT, Passlib (Bcrypt)
- **DevOps & Testing:** Docker, Docker Compose, Pytest
