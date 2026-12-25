from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.auth.enums import RoleUtilisateur
from app.core.config import Settings
from app.core.exceptions import UnauthorizedException
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

SETTINGS = Settings(
    database_url="postgresql+psycopg2://x:x@localhost/x",
    jwt_secret_key="test-secret-key-with-at-least-32-bytes-len",
    jwt_algorithm="HS256",
    jwt_access_token_expire_minutes=30,
)


def test_password_hash_and_verify() -> None:
    hashed = hash_password("StrongPass123!")
    assert hashed != "StrongPass123!"
    assert verify_password("StrongPass123!", hashed)
    assert not verify_password("WrongPass123!", hashed)


def test_create_and_decode_access_token() -> None:
    token = create_access_token(42, RoleUtilisateur.CLIENT_EXPEDITEUR, SETTINGS)
    payload = decode_access_token(token, SETTINGS)
    assert payload["sub"] == "42"
    assert payload["role"] == "CLIENT_EXPEDITEUR"
    assert "exp" in payload


def test_expired_token_raises_unauthorized() -> None:
    expired_settings = SETTINGS.model_copy(
        update={"jwt_access_token_expire_minutes": -1}
    )
    token = create_access_token(1, RoleUtilisateur.GESTIONNAIRE, expired_settings)
    with pytest.raises(UnauthorizedException) as exc_info:
        decode_access_token(token, SETTINGS)
    assert exc_info.value.status_code == 401


def test_tampered_token_raises_unauthorized() -> None:
    token = create_access_token(1, RoleUtilisateur.LIVREUR, SETTINGS)
    bad_token = token[:-4] + "xxxx"
    with pytest.raises(UnauthorizedException):
        decode_access_token(bad_token, SETTINGS)


def test_missing_claims_token_raises_unauthorized() -> None:
    token = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        SETTINGS.jwt_secret_key,
        algorithm=SETTINGS.jwt_algorithm,
    )
    with pytest.raises(UnauthorizedException):
        decode_access_token(token, SETTINGS)


def test_invalid_subject_or_role_claims_raise_unauthorized() -> None:
    bad_sub = jwt.encode(
        {
            "sub": "abc",
            "role": "GESTIONNAIRE",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        SETTINGS.jwt_secret_key,
        algorithm=SETTINGS.jwt_algorithm,
    )
    with pytest.raises(UnauthorizedException):
        decode_access_token(bad_sub, SETTINGS)

    bad_role = jwt.encode(
        {
            "sub": "1",
            "role": "SUPERADMIN",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        SETTINGS.jwt_secret_key,
        algorithm=SETTINGS.jwt_algorithm,
    )
    with pytest.raises(UnauthorizedException):
        decode_access_token(bad_role, SETTINGS)
