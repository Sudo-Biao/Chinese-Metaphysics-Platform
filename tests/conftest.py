"""Never use the machine's user database or a provider key for offline tests."""
import os
import socket
import tempfile
from pathlib import Path

import pytest

_TEST = tempfile.TemporaryDirectory(prefix="bagua-public-tests-")
os.environ["BAGUA_CHART_TEST_SCRATCH"] = _TEST.name
os.environ["BAGUA_USERDATA_DIR"] = str(Path(_TEST.name) / "userdata")
os.environ["DEEPSEEK_API_KEY"] = ""
os.environ["AUTH_REQUIRED"] = "true"


@pytest.fixture(autouse=True)
def isolate_domain_checks(monkeypatch):
    connect = socket.socket.connect
    def offline(sock, address):
        if sock.family in (socket.AF_INET, socket.AF_INET6) and address[0] not in ("127.0.0.1", "::1", "localhost"):
            raise RuntimeError("External network is disabled in the test suite")
        return connect(sock, address)
    monkeypatch.setattr(socket.socket, "connect", offline)
