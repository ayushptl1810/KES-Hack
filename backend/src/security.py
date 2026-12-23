"""
Login tokens and the dependency that protects private endpoints.

A token is "<email, base64>.<expiry>.<HMAC-SHA256>": enough for this app without
adding a JWT library.
"""

import base64
import hashlib
import hmac
import secrets
import time

from fastapi import HTTPException, Request

from .config import settings

_TOKEN_TTL_SECONDS = 12 * 60 * 60
# Without AUTH_SECRET a random key is used, so a restart signs everyone out.
_secret = (settings.AUTH_SECRET or secrets.token_hex(32)).encode()


def _sign(payload: str) -> str:
    return hmac.new(_secret, payload.encode(), hashlib.sha256).hexdigest()


def create_token(email: str, ttl: int = _TOKEN_TTL_SECONDS) -> str:
    encoded = base64.urlsafe_b64encode(email.encode()).decode()
    payload = f"{encoded}.{int(time.time()) + ttl}"
    return f"{payload}.{_sign(payload)}"


def read_token(token: str) -> str | None:
    """Return the email inside a valid, unexpired token, else None."""
    try:
        encoded, expires, signature = token.split(".")
        if not hmac.compare_digest(signature.encode(), _sign(f"{encoded}.{expires}").encode()):
            return None
        if int(expires) < time.time():
            return None
        return base64.urlsafe_b64decode(encoded).decode()
    except ValueError:
        return None


def is_allowed(email: str) -> bool:
    allowed = {e.strip().lower() for e in settings.ALLOWED_EMAILS.split(",") if e.strip()}
    return not allowed or email.lower() in allowed


def request_user(request: Request) -> str | None:
    header = request.headers.get("Authorization", "")
    email = read_token(header.removeprefix("Bearer "))
    # Re-checked on every request so removing someone from ALLOWED_EMAILS takes effect.
    return email if email and is_allowed(email) else None


def require_user(request: Request) -> str:
    email = request_user(request)
    if not email:
        raise HTTPException(status_code=401, detail="Sign in required")
    return email
