"""Role and screen permission rules shared by web and mobile demos."""

from __future__ import annotations

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "admin": {
        "dashboard",
        "clients",
        "orders",
        "employees",
        "production",
        "production_entry",
        "inventory",
        "tasks",
        "quality",
        "dispatches",
        "reports",
        "profile",
    },
    "employee": {
        "dashboard",
        "orders",
        "production",
        "production_entry",
        "tasks",
        "quality",
        "profile",
    },
    "client": {
        "dashboard",
        "orders",
        "dispatches",
        "profile",
    },
}

DEMO_ACCOUNTS: dict[str, dict[str, object]] = {
    "admin@factoryflow.com": {
        "password": "factory123",
        "name": "Aarav Mehta",
        "role": "admin",
        "title": "Factory Admin",
    },
    "employee@factoryflow.com": {
        "password": "factory123",
        "name": "John Doe",
        "role": "employee",
        "title": "Production Employee",
    },
    "client@factoryflow.com": {
        "password": "factory123",
        "name": "Rakesh Sharma",
        "role": "client",
        "title": "Client",
    },
    # Backward-compatible demo emails kept for the README and earlier UI state.
    "manager@factoryflow.com": {
        "password": "factory123",
        "name": "John Doe",
        "role": "employee",
        "title": "Production Employee",
    },
    "owner@factoryflow.com": {
        "password": "factory123",
        "name": "Aarav Mehta",
        "role": "admin",
        "title": "Factory Admin",
    },
    "inventory@factoryflow.com": {
        "password": "factory123",
        "name": "Nisha Patel",
        "role": "employee",
        "title": "Inventory Employee",
    },
}


def permissions_for(role: str) -> list[str]:
    """Return sorted screen/API permissions for a role."""

    return sorted(ROLE_PERMISSIONS.get(role, set()))


def can_access(role: str, permission: str) -> bool:
    """Check whether a role can open a screen or call a protected endpoint."""

    return permission in ROLE_PERMISSIONS.get(role, set())


def demo_user_for(email: str) -> dict[str, object] | None:
    """Return demo account metadata for an email, if it exists."""

    account = DEMO_ACCOUNTS.get(email.lower())
    if not account:
        return None
    role = str(account["role"])
    return {
        "name": account["name"],
        "role": role,
        "title": account["title"],
        "email": email.lower(),
        "permissions": permissions_for(role),
    }
