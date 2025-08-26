import os
import importlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# ---- Helpers ----
def sqlite_url_for(tmp_path: Path) -> str:
    db_dir = tmp_path / "data"
    db_dir.mkdir(parents=True, exist_ok=True)
    db_file = db_dir / "test.db"
    return "sqlite+aiosqlite:///" + db_file.as_posix()

class DummyProvider:
    name = "dummy"
    async def lookup(self, **kwargs):
        return "dummy@example.com"

def build_app(tmp_path, monkeypatch, rate_per_minute=100):
    # Set env for app settings before import
    monkeypatch.setenv("DATABASE_URL", sqlite_url_for(tmp_path))
    monkeypatch.setenv("PROMETHEUS_ENABLED", "false")
    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", str(rate_per_minute))

    # Import/reload main so settings are read fresh
    from app import main as main_mod
    importlib.reload(main_mod)

    # Replace providers with a deterministic dummy to avoid network
    main_mod.PROVIDERS = [DummyProvider()]
    return main_mod

def test_lookup_persists_and_returns_email(tmp_path, monkeypatch):
    main = build_app(tmp_path, monkeypatch)
    with TestClient(main.app) as client:
        payload = {"username": "alice", "force_refresh": True}
        r = client.post("/lookup", json=payload)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["email"] == "dummy@example.com"
        assert data["source"] == "dummy"
        assert data["key"]

        # Second call (no force_refresh) should return same data (from DB/cache path)
        r2 = client.post("/lookup", json={"username": "alice", "force_refresh": False})
        assert r2.status_code == 200
        assert r2.json()["email"] == "dummy@example.com"

def test_rate_limit_memory_fallback_hits_429(tmp_path, monkeypatch):
    main = build_app(tmp_path, monkeypatch, rate_per_minute=2)
    with TestClient(main.app) as client:
        payload = {"username": "ratelimit", "force_refresh": True}
        assert client.post("/lookup", json=payload).status_code == 200
        assert client.post("/lookup", json=payload).status_code == 200
        # 3rd within window should trip local limiter
        r = client.post("/lookup", json=payload)
        assert r.status_code == 429
        assert r.json()["detail"] == "Rate limit exceeded"
