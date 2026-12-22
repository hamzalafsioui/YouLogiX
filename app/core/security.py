from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from pwdlib import PasswordHash

from app.auth.enums import RoleUtilisateur
from app.core.config import Settings
from app.core.exceptions import UnauthorizedException

_password_hash = PasswordHash.recommended()


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2."""
    return _password_hash.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against its stored hash."""
    return _password_hash.verify(plain_password, hashed_password)


def create_access_token(
    user_id: int, role: RoleUtilisateur, settings: Settings
) -> str:
    """Create a short-lived signed JWT containing sub, role, and exp claims."""
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.jwt_access_token_expire_minutes
    )

    payload = {
        "sub": str(user_id),
        "role": role.value,
        "exp": expire,
    }
    
    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str, settings: Settings) -> dict[str, Any]:
    """Decode and validate a JWT access token, raising 401 on any failure."""
    
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "role", "exp"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedException("Access token has expired") from exc
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedException("Invalid access token") from exc

    if not isinstance(payload.get("sub"), str) or not payload["sub"].isdigit():
        raise UnauthorizedException("Invalid token subject")
    try:
        RoleUtilisateur(payload.get("role"))
    except ValueError as exc:
        raise UnauthorizedException("Invalid token role") from exc

    return payload
