from fastapi.testclient import TestClient

from src.config import settings
from src.main import app
from src.security import create_token


client = TestClient(app)
AUTH = {"Authorization": f"Bearer {create_token('tester@example.com')}"}
SIM = {"X-Simulator": "1", **AUTH}


def test_whatsapp_webhook_rejects_missing_signature_when_enabled():
    original = settings.TWILIO_VALIDATE_SIGNATURES
    settings.TWILIO_VALIDATE_SIGNATURES = True
    try:
        response = client.post(
            "/webhooks/twilio/whatsapp",
            data={
                "From": "whatsapp:+911234567890",
                "NumMedia": "0",
                "Body": "Is this safe? http://suspicious-link.com",
            },
        )
    finally:
        settings.TWILIO_VALIDATE_SIGNATURES = original

    assert response.status_code == 403
    assert response.json()["detail"] == "Missing Twilio signature"


def test_whatsapp_webhook_accepts_valid_signature(monkeypatch):
    original = settings.TWILIO_VALIDATE_SIGNATURES
    settings.TWILIO_VALIDATE_SIGNATURES = True

    monkeypatch.setattr(
        "src.api.webhooks.RequestValidator.validate",
        lambda self, url, payload, signature: True,
    )

    try:
        response = client.post(
            "/webhooks/twilio/whatsapp",
            headers={"X-Twilio-Signature": "valid-signature"},
            data={
                "From": "whatsapp:+911234567890",
                "NumMedia": "1",
                "MediaUrl0": "https://example.com/image.jpg",
                "MediaContentType0": "image/jpeg",
            },
        )
    finally:
        settings.TWILIO_VALIDATE_SIGNATURES = original

    assert response.status_code == 200
    assert "scan attachments" in response.text


def test_whatsapp_webhook_url_message_ack_when_signature_validation_disabled():
    original = settings.TWILIO_VALIDATE_SIGNATURES
    settings.TWILIO_VALIDATE_SIGNATURES = False
    try:
        response = client.post(
            "/webhooks/twilio/whatsapp",
            data={
                "From": "whatsapp:+911234567890",
                "NumMedia": "0",
                "Body": "Is this safe? http://suspicious-link.com",
            },
        )
    finally:
        settings.TWILIO_VALIDATE_SIGNATURES = original

    assert response.status_code == 200
    assert "(risk " in response.text


def test_voice_webhook_contains_empty_result_fallback_when_signature_validation_disabled():
    original = settings.TWILIO_VALIDATE_SIGNATURES
    settings.TWILIO_VALIDATE_SIGNATURES = False
    try:
        response = client.post(
            "/webhooks/twilio/voice",
            data={
                "CallSid": "CA_TEST",
                "From": "+911234567890",
            },
        )
    finally:
        settings.TWILIO_VALIDATE_SIGNATURES = original

    assert response.status_code == 200
    assert 'actionOnEmptyResult="true"' in response.text
    assert "<Redirect method=\"POST\">/webhooks/twilio/voice</Redirect>" in response.text


def test_voice_status_webhook_returns_valid_twiml():
    """Ensure the voice/status endpoint exists and returns <Response/>."""
    original = settings.TWILIO_VALIDATE_SIGNATURES
    settings.TWILIO_VALIDATE_SIGNATURES = False
    try:
        response = client.post(
            "/webhooks/twilio/voice/status",
            data={
                "CallSid": "CA_TEST_STATUS",
                "CallStatus": "completed",
                "From": "+911234567890",
                "CallDuration": "45",
            },
        )
    finally:
        settings.TWILIO_VALIDATE_SIGNATURES = original

    assert response.status_code == 200
    assert "<Response/>" in response.text


def test_simulator_rejects_real_numbers():
    response = client.post(
        "/webhooks/twilio/voice",
        headers=SIM,
        data={"CallSid": "sim-1", "From": "+911234567890"},
    )
    assert response.status_code == 403


def test_simulator_call_returns_alert_without_sending(monkeypatch):
    async def must_not_send(**kwargs):
        raise AssertionError("simulator must not send messages")

    monkeypatch.setattr("src.api.webhooks.send_async_verdict_reply", must_not_send)
    monkeypatch.setattr(settings, "ALERT_RECIPIENT_NUMBER", "+911234567890")
    monkeypatch.setattr("src.api.webhooks.voice_history_manager.add_call", lambda summary: None)
    call = {"CallSid": "sim-2", "From": "+910000012345"}
    headers = SIM

    client.post("/webhooks/twilio/voice", headers=headers, data={**call, "SpeechResult": "share your OTP immediately"})
    response = client.post("/webhooks/twilio/voice/status", headers=headers, data={**call, "CallStatus": "completed"})

    assert "Scam Alert" in response.text


def test_simulator_cannot_act_on_a_real_call_id():
    response = client.post(
        "/webhooks/twilio/voice/status",
        headers=SIM,
        data={"CallSid": "CA_REAL", "From": "+910000012345", "CallStatus": "completed"},
    )
    assert response.status_code == 403


def test_kill_signal_hangs_up_a_simulated_call(monkeypatch):
    saved = []
    monkeypatch.setattr("src.api.webhooks.voice_history_manager.add_call", saved.append)
    call = {"CallSid": "sim-kill", "From": "+910000054321"}
    headers = SIM
    client.post("/webhooks/twilio/voice", headers=headers, data={**call, "SpeechResult": "share your OTP"})

    assert client.post("/api/voice/kill/sim-kill", headers=AUTH).json()["status"] == "killed"
    assert "<Hangup />" in client.post("/webhooks/twilio/voice", headers=headers, data=call).text
    client.post("/webhooks/twilio/voice/status", headers=headers, data={**call, "CallStatus": "completed"})
    assert len(saved) == 1
    assert client.post("/api/voice/kill/CA_REAL", headers=AUTH).status_code == 404
