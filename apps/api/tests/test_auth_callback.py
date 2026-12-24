import hashlib
import hmac
import os
import time

# routers.auth imports config, which requires these env vars at import time.
for _key, _value in {
    "DATABASE_URL": "postgresql://test/test",
    "TELEGRAM_BOT_TOKEN": "123456:test-bot-token",
    "TELEGRAM_WEBHOOK_SECRET": "test-webhook-secret",
    "TELEGRAM_ALLOWED_ID": "858244316",
    "GEMINI_API_KEY": "test-gemini-key",
    "CRON_SECRET": "test-cron-secret",
}.items():
    os.environ.setdefault(_key, _value)

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import routers.auth as auth  # noqa: E402

BOT_TOKEN = "123456:test-bot-token"


def _sign(data: dict) -> dict:
    pairs = [f"{k}={v}" for k, v in data.items()]
    data_check_string = "\n".join(sorted(pairs))
    secret_key = hashlib.sha256(BOT_TOKEN.encode()).digest()
    h = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
    return {**data, "hash": h}


def _client(monkeypatch) -> TestClient:
    monkeypatch.setattr(auth, "TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    app = FastAPI()
    app.include_router(auth.router)
    return TestClient(app, raise_server_exceptions=False)


def test_callback_malformed_id_returns_401(monkeypatch):
    data = _sign({"id": "not-a-number", "auth_date": str(int(time.time()))})
    response = _client(monkeypatch).get("/auth/telegram/callback", params=data)
    assert response.status_code == 401


def test_callback_missing_id_returns_401(monkeypatch):
    data = _sign({"first_name": "D", "auth_date": str(int(time.time()))})
    response = _client(monkeypatch).get("/auth/telegram/callback", params=data)
    assert response.status_code == 401
