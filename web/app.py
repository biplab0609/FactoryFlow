"""FactoryFlow browser demo and REST API.

Run with: python -m uvicorn web.app:app --reload
"""
from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field

from factoryflow.services.repository import DemoRepository

BASE_DIR = Path(__file__).parent

# The web preview intentionally uses the same deterministic repository as the
# mobile app so screens and API responses stay aligned during demos.
repo = DemoRepository()
app = FastAPI(title="FactoryFlow API", version="1.0.0", docs_url="/api/docs")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


class LoginRequest(BaseModel):
    """Credentials submitted by the demo login form."""

    email: EmailStr
    password: Annotated[str, Field(min_length=6)]


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """Serve the single-page browser demo."""

    return FileResponse(BASE_DIR / "static" / "index.html")


@app.post("/api/auth/login")
def login(payload: LoginRequest) -> dict[str, object]:
    """Authenticate one of the seeded demo accounts used by the browser UI."""

    # Demo-only credentials. Replace with a password-hash/JWT service in production.
    accounts = {
        "manager@factoryflow.com": ("factory123", "John Doe", "Production Manager"),
        "owner@factoryflow.com": ("factory123", "Aarav Mehta", "Factory Owner"),
        "inventory@factoryflow.com": ("factory123", "Nisha Patel", "Inventory Manager"),
    }
    account = accounts.get(str(payload.email).lower())
    if not account or payload.password != account[0]:
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return {"access_token": "demo-session-token", "token_type": "bearer", "user": {"name": account[1], "role": account[2], "email": payload.email}}


@app.get("/api/dashboard")
def dashboard() -> dict[str, object]:
    """Return KPI cards and recent orders for the dashboard and production page."""

    # Dashboard cards combine calculated demo KPIs with the latest seeded orders.
    orders = repo.orders()
    return {
        "active_orders": 18,
        "in_production": 12,
        "completed": 25,
        "delayed": 5,
        "daily_production": 1250,
        "recent_orders": [order.__dict__ for order in orders[:3]],
    }


@app.get("/api/clients")
def clients() -> list[dict[str, object]]:
    """Return clients as table-ready dictionaries."""

    # Dataclasses are flattened here so the vanilla JavaScript client can render
    # tables without needing a Python-specific serialization layer.
    return [client.__dict__ for client in repo.clients()]


@app.get("/api/orders")
def orders() -> list[dict[str, object]]:
    """Return manufacturing orders as table-ready dictionaries."""

    return [order.__dict__ for order in repo.orders()]


@app.get("/api/tasks")
def tasks() -> list[dict[str, object]]:
    """Return workflow tasks as table-ready dictionaries."""

    return [task.__dict__ for task in repo.tasks()]


@app.get("/api/employees")
def employees() -> list[dict[str, object]]:
    """Return employees for people and employee-report screens."""

    return [employee.__dict__ for employee in repo.employees()]


@app.get("/api/quality")
def quality() -> list[dict[str, object]]:
    """Return quality checks for inspection tracking screens."""

    return [check.__dict__ for check in repo.quality_checks()]


@app.get("/api/dispatches")
def dispatches() -> list[dict[str, object]]:
    """Return dispatch records for logistics screens."""

    return [dispatch.__dict__ for dispatch in repo.dispatches()]


@app.get("/api/inventory")
def inventory() -> dict[str, object]:
    """Return aggregate inventory numbers used by the stock summary view."""

    return {
        "raw_materials": 120,
        "finished_goods": 80,
        "low_stock_alerts": 5,
        "total_items": 200,
        "total_value": "₹25,40,000",
        "stock_in_today": 120,
        "stock_out_today": 80,
    }


@app.get("/health")
def health() -> dict[str, str]:
    """Simple liveness endpoint for smoke checks and local development."""

    return {"status": "ok"}
