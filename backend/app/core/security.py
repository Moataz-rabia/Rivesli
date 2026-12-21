from datetime import UTC, datetime, timedelta

# =============================================================================
# Fichier: security.py
# Projet: Rivesli - Application de révision en français
# Description: Hachage de mots de passe et gestion des tokens d'authentification.
# =============================================================================
import bcrypt
import jwt

from .config import settings
from .exceptions import AuthError


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("ascii"))
    except (TypeError, ValueError):
        return False


def _secret() -> str:
    if not settings.auth_secret_key:
        raise RuntimeError("AUTH_SECRET_KEY est absente de la configuration.")
    return settings.auth_secret_key


def create_token(user_id: str, is_guest: bool) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": user_id,
        "guest": is_guest,
        "iat": now,
        "exp": now + timedelta(days=settings.auth_token_days),
    }
    return jwt.encode(payload, _secret(), algorithm="HS256")


def decode_token(token: str) -> tuple[str, bool]:
    try:
        payload = jwt.decode(token, _secret(), algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise AuthError() from exc
    user_id = payload.get("sub")
    is_guest = payload.get("guest")
    if not isinstance(user_id, str) or not isinstance(is_guest, bool):
        raise AuthError()
    return user_id, is_guest
