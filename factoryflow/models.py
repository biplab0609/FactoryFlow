"""Domain models shared by the Kivy app, repository layer, tests, and web API.

The app uses frozen dataclasses for demo data so screens can render predictable
records without accidentally mutating the seed state during navigation.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Status(str, Enum):
    """Common workflow states used by orders, quality checks, and dispatches."""

    PENDING = "Pending"
    IN_PRODUCTION = "In Production"
    COMPLETED = "Completed"
    DELIVERED = "Delivered"
    READY = "Ready for Dispatch"
    OPEN = "Open"
    PASSED = "Passed"
    DISPATCHED = "Dispatched"


@dataclass(frozen=True)
class Client:
    """Customer account that places manufacturing orders."""

    code: str
    name: str
    contact: str
    phone: str
    email: str
    gst: str
    address: str
    status: str = "Active"


@dataclass(frozen=True)
class Order:
    """Manufacturing order displayed on dashboards, lists, and reports."""

    number: str
    client: str
    product: str
    quantity: int
    due_date: str
    status: str
    value: int


@dataclass(frozen=True)
class Employee:
    """Factory staff member available for assignments and reporting."""

    employee_id: str
    name: str
    designation: str
    department: str
    phone: str
    email: str
    joined: str
    status: str = "Active"


@dataclass(frozen=True)
class Task:
    """Operational task assigned to an employee, optionally linked to an order."""

    title: str
    order: str
    assignee: str
    due_date: str
    priority: str
    status: str


@dataclass(frozen=True)
class QualityCheck:
    """Inspection result for a produced batch or order."""

    number: str
    order: str
    date: str
    status: str
    inspector: str
    passed: int
    rejected: int


@dataclass(frozen=True)
class Dispatch:
    """Shipment record used to track order movement after production."""

    number: str
    order: str
    date: str
    status: str
    transporter: str
    tracking: str
