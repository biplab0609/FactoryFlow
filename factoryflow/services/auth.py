"""Authentication boundary for demo mode and API-backed deployments."""

from __future__ import annotations

import os
from dataclasses import dataclass

import httpx


@dataclass
class AuthService:
    """REST authentication boundary. Demo mode validates safely without a server."""
    base_url: str = os.getenv("FACTORYFLOW_API_URL", "")

    def login(self, email: str, password: str) -> tuple[bool, str]:
        """Validate credentials locally or delegate to the configured REST API.

        Returns a success flag and a user-facing error message. An empty
        `base_url` keeps the mobile demo usable offline while preserving the
        same method signature used by a real backend login flow.
        """

        if not email or "@" not in email or len(password) < 6:
            return False, "Enter a valid email and a password of at least 6 characters."
        if not self.base_url:
            return True, ""
        try:
            response = httpx.post(f"{self.base_url.rstrip('/')}/api/auth/login", json={"email": email, "password": password}, timeout=10)
            response.raise_for_status()
            return True, ""
        except httpx.HTTPError:
            return False, "We could not sign you in. Check your connection and try again."
