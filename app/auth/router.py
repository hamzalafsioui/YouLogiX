from fastapi import APIRouter, Depends, status

from app.auth.dependencies import get_auth_service, get_current_user, require_roles
from app.auth.enums import RoleUtilisateur
from app.auth.mapper import to_user_out
from app.auth.models import Utilisateur
from app.auth.schemas import (
    LivreurAccountCreate,
    LoginRequest,
    RegisterClientRequest,
    TokenResponse,
    UserOut,
)
from app.auth.service import AuthService
from app.core.exceptions import ERROR_RESPONSES

router = APIRouter(prefix="/auth", tags=["Authentication"], responses=ERROR_RESPONSES)


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new sender client account",
)
def register(
    payload: RegisterClientRequest,
    service: AuthService = Depends(get_auth_service),
) -> UserOut:
    return to_user_out(service.register_client(payload))


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate and obtain a JWT access token",
)
def login(
    payload: LoginRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    return TokenResponse(access_token=service.login(payload))


@router.get(
    "/me",
    response_model=UserOut,
    summary="Get the currently authenticated user profile",
)
def me(current_user: Utilisateur = Depends(get_current_user)) -> UserOut:
    return to_user_out(current_user)


@router.post(
    "/livreurs",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a courier user account (manager only)",
)
def create_livreur_account(
    payload: LivreurAccountCreate,
    _: Utilisateur = Depends(require_roles(RoleUtilisateur.GESTIONNAIRE)),
    service: AuthService = Depends(get_auth_service),
) -> UserOut:
    return to_user_out(service.create_livreur_account(payload))
