from __future__ import annotations

import bcrypt
from itsdangerous import BadSignature, URLSafeTimedSerializer

from app.infrastructure.config import config

_serializer = URLSafeTimedSerializer(config.session_secret_key, salt="vs-session")

SESSION_MAX_AGE_SECONDS = 60 * 60 * 24 * 14  # 14 days


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def create_session_token() -> str:
    return _serializer.dumps({"authenticated": True})


def verify_session_token(token: str) -> bool:
    try:
        data = _serializer.loads(token, max_age=SESSION_MAX_AGE_SECONDS)
        return bool(data.get("authenticated"))
    except BadSignature:
        return False
