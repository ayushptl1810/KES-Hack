import asyncio
import io

from starlette.datastructures import FormData, UploadFile

from src.services import ingest
from src.services.email_analyzer import EmailAnalyzer
from src.services.ingest import handle_incoming_message


async def _call_ingest(payload: dict, channel: str = "whatsapp"):
    form_data = FormData(payload)
    return await handle_incoming_message(form_data, channel=channel)


def test_ingest_returns_media_ack_for_media_message():
    payload = {
        "From": "whatsapp:+911234567890",
        "NumMedia": "1",
        "MediaUrl0": "https://example.com/image.jpg",
        "MediaContentType0": "image/jpeg",
    }

    response = asyncio.run(_call_ingest(payload))
    assert "can't scan attachments" in response


def test_ingest_returns_verdict_for_url_text(monkeypatch):
    monkeypatch.setattr(ingest.threats_manager, "add_threat", lambda result: result)
    payload = {
        "From": "whatsapp:+911234567890",
        "NumMedia": "0",
        "Body": "Is this safe? http://paypa1-login.tk/verify",
    }

    response = asyncio.run(_call_ingest(payload))
    assert "Likely a scam" in response


def test_ingest_returns_verdict_for_plain_text(monkeypatch):
    class FakeAnalyzer:
        async def analyze_email(self, **kwargs):
            return {"riskScore": 10, "reasons": []}

    monkeypatch.setattr(ingest, "get_email_analyzer", FakeAnalyzer)
    payload = {"From": "whatsapp:+911234567890", "NumMedia": "0", "Body": "see you at 3"}

    response = asyncio.run(_call_ingest(payload))
    assert response == "✅ Looks safe (risk 10/100)"


def test_ingest_scans_an_attached_file(monkeypatch):
    class FakeDetector:
        def detect_image_deepfake(self, path):
            return {"is_deepfake": True, "confidence": 0.9}

    async def passthrough(result, media_type):
        return result

    monkeypatch.setattr(ingest, "detector", FakeDetector())
    monkeypatch.setattr(ingest, "analyze_with_reasoning", passthrough)
    upload = UploadFile(io.BytesIO(b"x"), filename="face.jpg")

    response = asyncio.run(_call_ingest({"From": "+910000000001", "NumMedia": "1", "Media0": upload}))
    assert response == "⚠️ Likely a deepfake image (confidence 90%)"


def test_short_harmless_chat_is_not_phishing_even_if_the_model_says_so() -> None:
    analyzer = EmailAnalyzer()
    analyzer._models_load_attempted = True
    analyzer.phishing_model = lambda _: [{"label": "LABEL_1", "score": 0.99}]

    def score(text: str) -> int:
        return asyncio.run(analyzer.analyze_email("", "", text, []))["riskScore"]

    assert score("See you at lunch tomorrow") < 30
    assert score("You have won a prize, reply with your bank details") >= 60
