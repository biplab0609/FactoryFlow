"""Smoke tests for the offline demo data and authentication boundary."""

from factoryflow.services.auth import AuthService
from factoryflow.services.repository import DemoRepository


def test_demo_data_has_required_core_records():
    """Ensure core screens always have enough seed data to render."""

    repo = DemoRepository()
    assert repo.clients()[0].code == "C-1001"
    assert any(order.status == "In Production" for order in repo.orders())
    assert len(repo.tasks()) >= 4


def test_demo_login_validates_credentials():
    """Verify demo login accepts valid local credentials and rejects bad input."""

    auth = AuthService(base_url="")
    assert auth.login("admin@factoryflow.com", "factory123")[0] is True
    assert auth.login("invalid", "x")[0] is False
    assert auth.login("admin@factoryflow.com", "wrongpass")[0] is False
