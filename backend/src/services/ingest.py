import asyncio
import logging
import os
import re
import tempfile
from pathlib import Path
from fastapi.datastructures import FormData
from starlette.datastructures import UploadFile

from ..config import settings
from . import phishing_analyzer
from .deepfake_detection import detector
from .deepfake_reasoning_engine import analyze_with_reasoning
from .email_analyzer import get_email_analyzer
from .threats_manager import threats_manager

logger = logging.getLogger(__name__)


def _safe_int(value, fallback=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback

_MEDIA_KINDS = {
    ".jpg": "image", ".jpeg": "image", ".png": "image", ".webp": "image", ".avif": "image",
    ".mp3": "audio", ".wav": "audio", ".ogg": "audio", ".m4a": "audio", ".flac": "audio",
    ".mp4": "video", ".avi": "video", ".mkv": "video", ".mov": "video", ".webm": "video",
}
_MAX_MEDIA_BYTES = 50 * 1024 * 1024


async def scan_attachment(upload: UploadFile) -> str:
    """Run the deepfake detector on a file attached in the phone simulator."""
    suffix = Path(upload.filename or "").suffix.lower()
    kind = _MEDIA_KINDS.get(suffix)
    if not kind:
        return "I can only scan images, audio and video."
    contents = await upload.read(_MAX_MEDIA_BYTES + 1)
    if len(contents) > _MAX_MEDIA_BYTES:
        return "That file is over 50 MB, too large to scan."
    if detector is None:
        return "The deepfake detector is not available right now."

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(contents)
    try:
        detect = getattr(detector, f"detect_{kind}_deepfake")
        result = await asyncio.get_running_loop().run_in_executor(None, detect, tmp.name)
        result = await analyze_with_reasoning(result, media_type=kind)
    finally:
        os.remove(tmp.name)

    if result.get("is_deepfake") is None:
        return f"I couldn't tell whether that {kind} is real."
    head = "⚠️ Likely a deepfake" if result["is_deepfake"] else "✅ Likely authentic"
    return f"{head} {kind} (confidence {result.get('confidence', 0):.0%})"


async def handle_incoming_message(form_data: FormData, channel: str) -> str:
    """
    Normalizes the inbound webhook and routes it to analysis workers.
    Returns the immediate message to send back to the user via TwiML.
    """
    sender = str(form_data.get("From", "")).strip()
    message_sid = str(form_data.get("MessageSid", "")).strip()
    body = str(form_data.get("Body", "")).strip()
    num_media = _safe_int(form_data.get("NumMedia", 0), fallback=0)

    logger.info(
        "Received inbound message channel=%s sender=%s sid=%s num_media=%s",
        channel,
        sender,
        message_sid,
        num_media,
    )
    
    attachment = form_data.get("Media0")
    if isinstance(attachment, UploadFile):
        return await scan_attachment(attachment)

    if num_media > 0:
        # ponytail: media is not downloaded or scanned here; fetch MediaUrlN with Twilio auth when needed.
        return "I can't scan attachments over chat yet. Upload the file on the Deepfake page of the web app."

    if not body:
        return "CyberShield received your message but could not parse the content."

    url = re.search(r"(https?://|www\.)\S+", body, re.IGNORECASE)
    if url:
        result = await phishing_analyzer.full_analysis(url.group(0), settings.PHISHTANK_API_KEY)
        threats_manager.add_threat(result)
    else:
        result = await get_email_analyzer().analyze_email(
            subject="", sender="", body_text=body, links=[], headers=None,
            phishing_analyzer=phishing_analyzer,
        )
    return format_verdict(result)


def format_verdict(result: dict) -> str:
    score = result.get("riskScore", 0)
    head = "⚠️ Likely a scam" if score >= 60 else "Be careful" if score >= 30 else "✅ Looks safe"
    reasons = "".join(f"\n- {reason}" for reason in result.get("reasons", [])[:3])
    return f"{head} (risk {score}/100){reasons}"
