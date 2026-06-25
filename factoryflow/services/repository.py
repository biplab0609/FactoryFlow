"""Repository contracts and deterministic demo data for FactoryFlow.

Screens depend on the `Repository` protocol instead of hard-coded lists, which
keeps the app ready for a future API-backed repository without changing UI code.
"""

from __future__ import annotations

from typing import Protocol

from factoryflow.models import Client, Dispatch, Employee, Order, QualityCheck, Task


class Repository(Protocol):
    """Read-only data contract expected by the mobile and web demos."""

    def clients(self) -> list[Client]:
        """Return client records."""
        ...

    def orders(self) -> list[Order]:
        """Return manufacturing order records."""
        ...

    def employees(self) -> list[Employee]:
        """Return employee records."""
        ...

    def tasks(self) -> list[Task]:
        """Return task records."""
        ...

    def quality_checks(self) -> list[QualityCheck]:
        """Return quality inspection records."""
        ...

    def dispatches(self) -> list[Dispatch]:
        """Return dispatch and shipment records."""
        ...


class DemoRepository:
    """Deterministic seed data used offline and in UI tests."""

    def clients(self) -> list[Client]:
        """Return factory customers used by client lists and order summaries."""

        return [
            Client("C-1001", "ABC Industries", "Rakesh Sharma", "+91 9876543210", "info@abc.com", "27ABCDE1234F1ZS", "123 Industrial Area, Mumbai, Maharashtra - 400001"),
            Client("C-1002", "XYZ Corporation", "Priya Nair", "+91 9123456780", "sales@xyz.com", "27XYZDE4567A1ZQ", "Andheri East, Mumbai - 400069"),
            Client("C-1003", "Global Enterprises", "Manish Jain", "+91 9988776655", "hello@global.com", "27GLOBX1234M1ZP", "Pune, Maharashtra - 411001"),
            Client("C-1004", "Sunrise Pvt Ltd", "Anita Shah", "+91 8877665544", "contact@sunrise.com", "27SUNRI5678P1ZB", "Nashik, Maharashtra - 422001"),
        ]

    def orders(self) -> list[Order]:
        """Return sample production orders across several workflow statuses."""

        return [
            Order("ORD-000123", "ABC Industries", "Gear Shaft", 500, "25 May 2024", "In Production", 125000),
            Order("ORD-000122", "XYZ Corporation", "Hydraulic Housing", 300, "24 May 2024", "Pending", 86000),
            Order("ORD-000121", "Global Enterprises", "Motor Bracket", 800, "21 May 2024", "Quality Check", 196000),
            Order("ORD-000120", "Sunrise Pvt Ltd", "Valve Assembly", 250, "20 May 2024", "Ready for Dispatch", 55000),
            Order("ORD-000119", "Techno Solutions", "Drive Plate", 150, "18 May 2024", "Delivered", 42000),
        ]

    def employees(self) -> list[Employee]:
        """Return staff records used by employee reports and task assignment views."""

        return [
            Employee("EMP-001", "John Doe", "Production Manager", "Production", "+91 9876543210", "john.doe@factoryflow.com", "01 Jan 2022"),
            Employee("EMP-002", "Sarah Smith", "Supervisor", "Production", "+91 9888123456", "sarah.smith@factoryflow.com", "14 Jun 2022"),
            Employee("EMP-003", "Michael Brown", "Operator", "Production", "+91 9812345670", "michael@factoryflow.com", "04 Mar 2023"),
            Employee("EMP-004", "David Lee", "Quality Inspector", "Quality", "+91 9876123450", "david@factoryflow.com", "22 Jul 2021"),
        ]

    def tasks(self) -> list[Task]:
        """Return sample operational tasks for the workflow screen."""

        return [
            Task("Inspect batch ORD-000123", "ORD-000123", "John Doe", "12 May 2024", "High", "In Progress"),
            Task("Prepare material for ORD-000122", "ORD-000122", "Sarah Smith", "11 May 2024", "Medium", "Open"),
            Task("Machine maintenance", "", "Michael Brown", "13 May 2024", "High", "Open"),
            Task("Update inventory records", "", "David Lee", "11 May 2024", "Low", "Completed"),
        ]

    def quality_checks(self) -> list[QualityCheck]:
        """Return inspection outcomes for the quality dashboard and reports."""

        return [
            QualityCheck("QC-000045", "ORD-000123", "10 May 2024", "Passed", "Michael Brown", 190, 10),
            QualityCheck("QC-000044", "ORD-000122", "09 May 2024", "Rework", "David Lee", 0, 0),
            QualityCheck("QC-000043", "ORD-000121", "09 May 2024", "Passed", "Michael Brown", 200, 0),
            QualityCheck("QC-000042", "ORD-000120", "09 May 2024", "Rejected", "David Lee", 0, 0),
        ]

    def dispatches(self) -> list[Dispatch]:
        """Return shipment records for logistics tracking and dispatch reports."""

        return [
            Dispatch("DISP-00025", "ORD-000123", "12 May 2024", "Dispatched", "Safe Logistics", "TRK123456789"),
            Dispatch("DISP-00024", "ORD-000122", "11 May 2024", "In Transit", "Blue Dart", "TRK123456788"),
            Dispatch("DISP-00023", "ORD-000124", "10 May 2024", "Delivered", "Safe Logistics", "TRK123456787"),
            Dispatch("DISP-00022", "ORD-000120", "09 May 2024", "Ready", "In-house", "TRK123456786"),
        ]
