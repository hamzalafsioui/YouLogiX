from collections.abc import Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth.enums import RoleUtilisateur
from app.auth.models import Utilisateur
from app.auth.repository import AuthRepository
from app.auth.service import AuthService
from app.clients.dependencies import get_client_repository
from app.clients.repository import ClientRepository
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import decode_access_token
from app.livreurs.dependencies import get_livreur_repository
from app.livreurs.repository import LivreurRepository

_bearer_scheme = HTTPBearer(auto_error=False)


def get_auth_repository(db: Session = Depends(get_db)) -> AuthRepository:
    return AuthRepository(db)


def get_auth_service(
    repository: AuthRepository = Depends(get_auth_repository),
    client_repository: ClientRepository = Depends(get_client_repository),
    livreur_repository: LivreurRepository = Depends(get_livreur_repository),
    settings: Settings = Depends(get_settings),
) -> AuthService:
    return AuthService(repository, client_repository, livreur_repository, settings)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    repository: AuthRepository = Depends(get_auth_repository),
    settings: Settings = Depends(get_settings),
) -> Utilisateur:
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials
    ):
        raise UnauthorizedException("Authentication required")

    payload = decode_access_token(credentials.credentials, settings)
    user = repository.get(int(payload["sub"]))
    if user is None:
        raise UnauthorizedException("User not found")
    if not user.actif:
        raise UnauthorizedException("User account is inactive")
    return user


def require_roles(*roles: RoleUtilisateur) -> Callable[..., Utilisateur]:
    allowed = frozenset(roles)

    def _role_checker(
        current_user: Utilisateur = Depends(get_current_user),
    ) -> Utilisateur:
        if current_user.role not in allowed:
            raise ForbiddenException("Insufficient permissions")
        return current_user

    return _role_checker
