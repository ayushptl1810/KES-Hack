import pytest
from fastapi.testclient import TestClient

from src.api import auth
from src.config import settings
from src.main import app
from src.security import create_token, read_token
from src.services.memory_users import MemoryUsers

client = TestClient(app)


@pytest.fixture(autouse=True)
def in_memory_accounts(monkeypatch):
    monkeypatch.setattr(settings, "MONGO_CONNECTION_STRING", None)
    monkeypatch.setattr(settings, "ALLOWED_EMAILS", "")
    monkeypatch.setattr(auth, "_memory_users", MemoryUsers())


def login(email: str, password: str):
    return client.post("/auth/login", json={"email": email, "password": password})


@pytest.mark.parametrize("path", [
    "/api/voice/history", "/api/voice/live", "/api/events", "/api/email/recent-emails",
    "/api/xai/feedback/stats", "/api/xai/user-profile/x", "/api/threats/1",
])
def test_private_data_needs_a_token(path):
    assert client.get(path).status_code == 401


def test_threat_list_is_hidden_but_counts_are_public():
    data = client.get("/api/threats").json()
    assert data["threats"] == []
    assert "stats" in data
    assert set(client.get("/api/threats?search=login").json()) == {"threats", "stats"}


def test_password_is_checked_and_token_works():
    token = login("a@example.com", "right").json()["token"]

    assert login("a@example.com", "wrong").status_code == 401
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/voice/history", headers=headers).status_code == 200


def test_tampered_and_expired_tokens_are_rejected():
    assert read_token(create_token("a@example.com") + "0") is None
    assert read_token(create_token("a@example.com", ttl=-1)) is None
    assert read_token("junk") is None


def test_allow_list_turns_off_passwords_and_revokes_tokens(monkeypatch):
    token = login("other@example.com", "x").json()["token"]
    monkeypatch.setattr(settings, "ALLOWED_EMAILS", "me@example.com")

    assert login("me@example.com", "squatter").status_code == 403
    assert login("other@example.com", "x").status_code == 403
    response = client.get("/api/voice/history", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_email_case_does_not_create_a_second_account():
    assert login("A@Example.com", "right").status_code == 200
    assert login("a@example.com", "wrong").status_code == 401


def test_token_in_the_url_is_not_accepted():
    token = create_token("a@example.com")
    assert client.get(f"/api/voice/history?token={token}").status_code == 401


def test_unverified_google_login_is_refused(monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "")
    assert client.post("/auth/google", json={"credential": "forged"}).status_code == 503


def test_simulator_and_upgrade_need_a_token():
    call = {"CallSid": "sim-x", "From": "+910000012345"}
    assert client.post("/webhooks/twilio/voice", headers={"X-Simulator": "1"}, data=call).status_code == 401
    assert client.post("/auth/upgrade-subscription", json={"payment_id": "x"}).status_code == 401


def test_google_sign_in_removes_an_unproven_password(monkeypatch):
    async def verified(credential):
        return {"email": "Victim@example.com", "sub": "1"}

    monkeypatch.setattr(auth, "verify_google_credential", verified)
    assert login("victim@example.com", "squatter").status_code == 200

    assert client.post("/auth/google", json={"credential": "x"}).status_code == 200
    assert login("victim@example.com", "squatter").status_code == 401
