"""A normal non-admin session for offline chart-contract and narration checks."""
import os
import secrets
from functools import lru_cache
from pathlib import Path

from fastapi.testclient import TestClient


@lru_cache(maxsize=4)
def _chart_session(app, database):
    # Never create a fixture account outside the isolated suite's own directory.
    scratch = os.environ.get("BAGUA_CHART_TEST_SCRATCH")
    if not scratch or Path(database).resolve().parent != (Path(scratch) / "userdata").resolve():
        raise RuntimeError("Chart test session requires an isolated account store")
    credentials = {"username": "chart_" + secrets.token_hex(6), "password": secrets.token_urlsafe(24)}
    with TestClient(app) as guest:
        guest.post("/api/v1/user/register", json=credentials).raise_for_status()
        login = guest.post("/api/v1/user/login", json=credentials)
        login.raise_for_status()
        return login.json()["data"]["token"]


class ChartTestClient(TestClient):
    def __init__(self, app, *args, **kwargs):
        from core import user_db

        super().__init__(app, *args, **kwargs)
        self.headers["X-User-Token"] = _chart_session(app, user_db.DB_PATH)
