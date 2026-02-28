from datetime import datetime, timedelta
from jose import jwt
from bson import ObjectId

from config.settings import (
    pwd_context,
    SECRET_KEY,
    ALGORITHM,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    REFRESH_TOKEN_EXPIRE_DAYS,
)

from schemas import (

    AuthorizationError,
    NotFoundError,
)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    to_encode = data.copy()
    expire = datetime.now() + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


async def authenticate_user(employee_id: str, db):
    user = await db.users.find_one({"_id": ObjectId(employee_id)})

    if not user:
        raise NotFoundError("User not found")

    if user.get("status") == "inactive":
        raise AuthorizationError(
            "Your account has been deactivated. Please contact admin for further assistance"
        )

    return user


async def authenticate_employee_by_email(email: str, db) -> dict:
    employee = await db.users.find_one({"email": email})

    if employee:
        return employee

    return None


async def blacklist_token(token: str, db, expires_in_seconds: int = 1800) -> bool:
    """
    Store a blacklisted token in MongoDB using the pre-initialized db connection.
    """
    try:
        expires_at = datetime.now() + timedelta(seconds=expires_in_seconds)
        await db.token_blacklist.update_one(
            {"token": token},
            {
                "$set": {
                    "token": token,
                    "expires_at": expires_at,
                }
            },
            upsert=True,
        )
        return True
    except Exception:
        return False


async def is_token_blacklisted(token: str, db) -> bool:
    """
    Check MongoDB to see if a token has been blacklisted.
    Automatically cleans up expired entries.
    """
    try:
        doc = await db.token_blacklist.find_one({"token": token})
        if not doc:
            return False

        expires_at = doc.get("expires_at")
        if isinstance(expires_at, datetime) and expires_at < datetime.now():
            await db.token_blacklist.delete_one({"_id": doc["_id"]})
            return False

        return True
    except Exception:
        return False


def get_token_expiry_seconds(token: str) -> int:
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"verify_exp": False}
        )
        exp_timestamp = payload.get("exp")
        if exp_timestamp:
            current_time = int(datetime.now().timestamp())
            return max(exp_timestamp - current_time, 0)
    except Exception:
        pass

    return 1800