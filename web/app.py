"""FactoryFlow browser demo and REST API.

Run with: python -m uvicorn web.app:app --reload
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Annotated, Callable

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field

from factoryflow.models import Client, Employee, Order
from factoryflow.permissions import DEMO_ACCOUNTS, can_access, demo_user_for
from factoryflow.services.repository import DemoRepository

BASE_DIR = Path(__file__).parent

# The web preview intentionally starts from the same deterministic repository
# as the mobile app so screens and API responses stay aligned during demos.
repo = DemoRepository()
app = FastAPI(title="FactoryFlow API", version="1.0.0", docs_url="/api/docs")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

# Editable in-memory stores for the demo. Replace these with a database-backed
# repository when moving from prototype to production.
clients_store = repo.clients()
orders_store = repo.orders()
employees_store = repo.employees()
tasks_store = repo.tasks()
quality_store = repo.quality_checks()
dispatch_store = repo.dispatches()
inventory_store: dict[str, object] = {
    "raw_materials": 120,
    "finished_goods": 80,
    "low_stock_alerts": 5,
    "total_items": 200,
    "total_value": "INR 25,40,000",
    "stock_in_today": 120,
    "stock_out_today": 80,
}


class LoginRequest(BaseModel):
    """Credentials submitted by the demo login form."""

    email: EmailStr
    password: Annotated[str, Field(min_length=6)]


class ClientPayload(BaseModel):
    """Client onboarding details submitted from the Clients screen."""

    name: str
    contact: str
    phone: str
    email: EmailStr
    gst: str = ""
    address: str = ""
    status: str = "Active"


class EmployeePayload(BaseModel):
    """Employee onboarding details submitted from the Employees screen."""

    name: str
    designation: str
    department: str
    phone: str
    email: EmailStr
    joined: str
    status: str = "Active"


class OrderPayload(BaseModel):
    """Order details required when creating a new manufacturing order."""

    client: str
    product: str
    quantity: int
    due_date: str
    status: str = "Pending"
    value: int


class OrderUpdatePayload(BaseModel):
    """Editable order fields; omitted values leave the current order unchanged."""

    client: str | None = None
    product: str | None = None
    quantity: int | None = None
    due_date: str | None = None
    status: str | None = None
    value: int | None = None


class TaskUpdatePayload(BaseModel):
    """Editable task fields used by the workflow update form."""

    title: str | None = None
    order: str | None = None
    assignee: str | None = None
    due_date: str | None = None
    priority: str | None = None
    status: str | None = None


class InventoryUpdatePayload(BaseModel):
    """Editable aggregate inventory fields shown on the stock screen."""

    raw_materials: int | None = None
    finished_goods: int | None = None
    low_stock_alerts: int | None = None
    total_items: int | None = None
    total_value: str | None = None
    stock_in_today: int | None = None
    stock_out_today: int | None = None


def current_user(authorization: Annotated[str | None, Header()] = None) -> dict[str, object]:
    """Decode the lightweight demo bearer token used by the browser app."""

    if not authorization or not authorization.startswith("Bearer demo:"):
        raise HTTPException(status_code=401, detail="Sign in to continue")
    email = authorization.removeprefix("Bearer demo:")
    user = demo_user_for(email)
    if not user:
        raise HTTPException(status_code=401, detail="Session is no longer valid")
    return user


def require_permission(permission: str) -> Callable[[dict[str, object]], dict[str, object]]:
    """Create a FastAPI dependency that enforces a screen/API permission."""

    def dependency(user: Annotated[dict[str, object], Depends(current_user)]) -> dict[str, object]:
        if not can_access(str(user["role"]), permission):
            raise HTTPException(status_code=403, detail="You do not have permission to access this screen")
        return user

    return dependency


def require_staff_write(user: dict[str, object]) -> None:
    """Block client users from changing operational records."""

    if user["role"] == "client":
        raise HTTPException(status_code=403, detail="Client users can view their records but cannot edit them")


def next_code(prefix: str, existing: list[str], width: int = 3) -> str:
    """Generate a readable demo identifier from existing rows."""

    numbers = [int(code.rsplit("-", 1)[-1]) for code in existing if code.rsplit("-", 1)[-1].isdigit()]
    return f"{prefix}-{(max(numbers) + 1 if numbers else 1):0{width}d}"


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """Serve the single-page browser demo."""

    return FileResponse(BASE_DIR / "static" / "index.html")


@app.post("/api/auth/login")
def login(payload: LoginRequest) -> dict[str, object]:
    """Authenticate one of the seeded demo accounts used by the browser UI."""

    # Demo-only credentials. Replace with a password-hash/JWT service in production.
    email = str(payload.email).lower()
    account = DEMO_ACCOUNTS.get(email)
    if not account or payload.password != account["password"]:
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return {"access_token": f"demo:{email}", "token_type": "bearer", "user": demo_user_for(email)}


@app.get("/api/dashboard")
def dashboard(user: Annotated[dict[str, object], Depends(require_permission("dashboard"))]) -> dict[str, object]:
    """Return KPI cards and recent orders for the dashboard and production page."""

    visible_orders = orders_store
    if user["role"] == "client":
        visible_orders = [order for order in orders_store if order.client == "ABC Industries"]
    active_orders = len([order for order in orders_store if order.status != "Completed"])
    in_production = len([order for order in orders_store if order.status == "In Production"])
    completed = len([order for order in orders_store if order.status == "Completed"])
    return {
        "active_orders": active_orders,
        "in_production": in_production,
        "completed": completed,
        "delayed": 5,
        "daily_production": 1250,
        "recent_orders": [order.__dict__ for order in visible_orders[:3]],
    }


@app.get("/api/clients")
def clients(_: Annotated[dict[str, object], Depends(require_permission("clients"))]) -> list[dict[str, object]]:
    """Return clients as table-ready dictionaries."""

    return [client.__dict__ for client in clients_store]


@app.post("/api/clients")
def onboard_client(
    payload: ClientPayload,
    user: Annotated[dict[str, object], Depends(require_permission("clients"))],
) -> dict[str, object]:
    """Create a new client account from the onboarding form."""

    require_staff_write(user)
    client = Client(
        code=next_code("C", [item.code for item in clients_store], width=4),
        name=payload.name,
        contact=payload.contact,
        phone=payload.phone,
        email=str(payload.email),
        gst=payload.gst,
        address=payload.address,
        status=payload.status,
    )
    clients_store.append(client)
    return client.__dict__


@app.get("/api/orders")
def orders(user: Annotated[dict[str, object], Depends(require_permission("orders"))]) -> list[dict[str, object]]:
    """Return manufacturing orders as table-ready dictionaries."""

    visible_orders = orders_store
    if user["role"] == "client":
        visible_orders = [order for order in orders_store if order.client == "ABC Industries"]
    return [order.__dict__ for order in visible_orders]


@app.post("/api/orders")
def create_order(
    payload: OrderPayload,
    user: Annotated[dict[str, object], Depends(require_permission("orders"))],
) -> dict[str, object]:
    """Create a manufacturing order from the Orders add form."""

    require_staff_write(user)
    order = Order(
        number=next_code("ORD", [item.number for item in orders_store], width=6),
        client=payload.client,
        product=payload.product,
        quantity=payload.quantity,
        due_date=payload.due_date,
        status=payload.status,
        value=payload.value,
    )
    orders_store.insert(0, order)
    return order.__dict__


@app.patch("/api/orders/{number}")
def update_order(
    number: str,
    payload: OrderUpdatePayload,
    user: Annotated[dict[str, object], Depends(require_permission("orders"))],
) -> dict[str, object]:
    """Edit order details by order number."""

    require_staff_write(user)
    for index, order in enumerate(orders_store):
        if order.number == number:
            updates = payload.model_dump(exclude_none=True)
            orders_store[index] = replace(order, **updates)
            return orders_store[index].__dict__
    raise HTTPException(status_code=404, detail="Order not found")


@app.get("/api/tasks")
def tasks(_: Annotated[dict[str, object], Depends(require_permission("tasks"))]) -> list[dict[str, object]]:
    """Return workflow tasks as table-ready dictionaries."""

    return [task.__dict__ | {"index": index} for index, task in enumerate(tasks_store)]


@app.patch("/api/tasks/{task_index}")
def update_task(
    task_index: int,
    payload: TaskUpdatePayload,
    user: Annotated[dict[str, object], Depends(require_permission("tasks"))],
) -> dict[str, object]:
    """Update a workflow task by its table index."""

    require_staff_write(user)
    if task_index < 0 or task_index >= len(tasks_store):
        raise HTTPException(status_code=404, detail="Task not found")
    updates = payload.model_dump(exclude_none=True)
    tasks_store[task_index] = replace(tasks_store[task_index], **updates)
    return tasks_store[task_index].__dict__ | {"index": task_index}


@app.get("/api/employees")
def employees(_: Annotated[dict[str, object], Depends(require_permission("employees"))]) -> list[dict[str, object]]:
    """Return employees for people and employee-report screens."""

    return [employee.__dict__ for employee in employees_store]


@app.post("/api/employees")
def onboard_employee(
    payload: EmployeePayload,
    user: Annotated[dict[str, object], Depends(require_permission("employees"))],
) -> dict[str, object]:
    """Create a staff record from the employee onboarding form."""

    require_staff_write(user)
    employee = Employee(
        employee_id=next_code("EMP", [item.employee_id for item in employees_store]),
        name=payload.name,
        designation=payload.designation,
        department=payload.department,
        phone=payload.phone,
        email=str(payload.email),
        joined=payload.joined,
        status=payload.status,
    )
    employees_store.append(employee)
    return employee.__dict__


@app.get("/api/quality")
def quality(_: Annotated[dict[str, object], Depends(require_permission("quality"))]) -> list[dict[str, object]]:
    """Return quality checks for inspection tracking screens."""

    return [check.__dict__ for check in quality_store]


@app.get("/api/dispatches")
def dispatches(user: Annotated[dict[str, object], Depends(require_permission("dispatches"))]) -> list[dict[str, object]]:
    """Return dispatch records for logistics screens."""

    visible_dispatches = dispatch_store
    if user["role"] == "client":
        visible_dispatches = [dispatch for dispatch in dispatch_store if dispatch.order in {"ORD-000123"}]
    return [dispatch.__dict__ for dispatch in visible_dispatches]


@app.get("/api/inventory")
def inventory(_: Annotated[dict[str, object], Depends(require_permission("inventory"))]) -> dict[str, object]:
    """Return aggregate inventory numbers used by the stock summary view."""

    return inventory_store


@app.patch("/api/inventory")
def update_inventory(
    payload: InventoryUpdatePayload,
    user: Annotated[dict[str, object], Depends(require_permission("inventory"))],
) -> dict[str, object]:
    """Update the aggregate stock summary values."""

    require_staff_write(user)
    inventory_store.update(payload.model_dump(exclude_none=True))
    return inventory_store


@app.get("/health")
def health() -> dict[str, str]:
    """Simple liveness endpoint for smoke checks and local development."""

    return {"status": "ok"}
