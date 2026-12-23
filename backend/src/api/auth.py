import logging
from datetime import datetime
import aiohttp
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import motor.motor_asyncio
from bson.objectid import ObjectId
import bcrypt
from ..config import settings
from ..security import create_token, is_allowed, require_user
from ..services.memory_users import MemoryUsers

logger = logging.getLogger(__name__)
router = APIRouter()

# MongoDB client (initialized lazily)
_mongo_client = None
_db = None


async def get_db():
    """Get MongoDB database instance."""
    global _mongo_client, _db

    if _db is None:
        _mongo_client = motor.motor_asyncio.AsyncIOMotorClient(settings.MONGO_CONNECTION_STRING)
        _db = _mongo_client["kes_db"]  # Specify database name

    return _db


_memory_users = MemoryUsers()


async def get_users():
    if not settings.MONGO_CONNECTION_STRING:
        return _memory_users
    return (await get_db())["users"]


# Pydantic models
class GoogleAuthRequest(BaseModel):
    credential: str  # ID token from Google Sign-In


class ManualLoginRequest(BaseModel):
    email: str
    password: str


class AuthResponse(BaseModel):
    success: bool
    user_id: str | None = None
    message: str
    token: str | None = None
    email: str | None = None
    name: str | None = None
    picture: str | None = None


def hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    salt = bcrypt.gensalt(rounds=10)
    return bcrypt.hashpw(password.encode(), salt).decode()


def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash."""
    return bcrypt.checkpw(password.encode(), hashed.encode())


async def verify_google_credential(credential: str) -> dict:
    """Have Google check the ID token, then check it was issued for this app."""
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured on the server")
    async with aiohttp.ClientSession() as session:
        async with session.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": credential},
            timeout=aiohttp.ClientTimeout(total=10),
        ) as response:
            claims = await response.json() if response.status == 200 else {}
    if claims.get("aud") != settings.GOOGLE_CLIENT_ID or str(claims.get("email_verified")) != "true":
        raise HTTPException(status_code=401, detail="Google sign-in could not be verified")
    return claims


@router.post("/google", response_model=AuthResponse)
async def google_auth(request: GoogleAuthRequest):
    """Verify a Google ID token, save the user and return a session token."""
    claims = await verify_google_credential(request.credential)
    email = claims["email"].strip().lower()
    if not is_allowed(email):
        raise HTTPException(status_code=403, detail="This account is not allowed")

    try:
        users = await get_users()
        now = datetime.utcnow()
        await users.update_one(
            {"email": email},
            {
                "$set": {
                    "email": email,
                    "name": claims.get("name", email),
                    "auth_provider": "google",
                    # A password set before ownership was proven must not outlive it.
                    "password_hash": None,
                    "google_sub": claims.get("sub"),
                    "picture": claims.get("picture"),
                    "updated_at": now,
                },
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
        )
        user = await users.find_one({"email": email})
        return AuthResponse(
            success=True,
            user_id=str(user["_id"]),
            message="Signed in",
            token=create_token(email),
            email=email,
            name=claims.get("name", email),
            picture=claims.get("picture"),
        )
    except Exception as e:
        logger.error(f"❌ Google auth failed: {e}")
        raise HTTPException(status_code=500, detail="Google authentication failed")


@router.post("/login", response_model=AuthResponse)
async def manual_login(request: ManualLoginRequest):
    """
    Save or update user from email/password login.

    - Upserts user by email
    - Hashes and stores password
    - auth_provider set to 'email'
    """
    email = request.email.strip().lower()
    if not is_allowed(email):
        raise HTTPException(status_code=403, detail="This account is not allowed")

    try:
        users = await get_users()

        existing = await users.find_one({"email": email})
        if existing:
            stored = existing.get("password_hash")
            if not stored or not verify_password(request.password, stored):
                raise HTTPException(status_code=401, detail="Wrong email or password")

        elif settings.ALLOWED_EMAILS:
            # Typing an address does not prove you own it, so with an allow-list
            # new accounts can only be created through Google sign-in.
            raise HTTPException(status_code=403, detail="Sign in with Google to create this account")

        now = datetime.utcnow()
        user_data = {
            "email": email,
            "name": email.split("@")[0],  # Default name from email
            "auth_provider": "email",
            "password_hash": existing["password_hash"] if existing else hash_password(request.password),
            "updated_at": now,
        }

        # Upsert: update if exists, insert if not
        await users.update_one(
            {"email": email},
            {
                "$set": user_data,
                "$setOnInsert": {"created_at": now}
            },
            upsert=True
        )

        # Get the user to return the ID
        user = await users.find_one({"email": email})
        user_id = str(user["_id"]) if user else None

        logger.info(f"✅ Manual login successful for {email}")
        return AuthResponse(
            success=True,
            user_id=user_id,
            message=f"User {email} authenticated successfully",
            token=create_token(email),
            email=email,
            name=email.split("@")[0],
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Manual login failed: {e}")
        raise HTTPException(
            status_code=500,
            detail="Login failed"
        )


class UpgradeSubscriptionRequest(BaseModel):
    payment_id: str


class UpgradeSubscriptionResponse(BaseModel):
    success: bool
    message: str
    subscription_status: str | None = None


@router.post("/upgrade-subscription", response_model=UpgradeSubscriptionResponse)
async def upgrade_subscription(request: UpgradeSubscriptionRequest, email: str = Depends(require_user)):
    """
    Upgrade user subscription to premium after successful payment.

    Updates user's subscription_status from 'free' to 'paid'.
    """
    try:
        users = await get_users()

        # Update user subscription status
        result = await users.find_one_and_update(
            {"email": email},
            {
                "$set": {
                    "subscription_status": "paid",
                    "payment_id": request.payment_id,
                    "subscription_updated_at": datetime.utcnow(),
                }
            },
            return_document=True
        )

        if not result:
            raise HTTPException(
                status_code=404,
                detail=f"User {email} not found"
            )

        logger.info(f"✅ Subscription upgraded for {email} (Payment ID: {request.payment_id})")
        return UpgradeSubscriptionResponse(
            success=True,
            message=f"Subscription upgraded successfully for {email}",
            subscription_status="paid"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Subscription upgrade failed: {e}")
        raise HTTPException(
            status_code=500,
            detail="Subscription upgrade failed"
        )


@router.get("/health")
async def auth_health():
    """Health check for auth service."""
    if not settings.MONGO_CONNECTION_STRING:
        return {"status": "ok", "database": "memory"}
    try:
        db = await get_db()
        await db.command("ping")
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        logger.warning(f"⚠️  Auth health check failed: {e}")
        return {"status": "error", "database": "disconnected"}
