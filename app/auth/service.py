import logging

from app.auth.enums import RoleUtilisateur
from app.auth.models import Utilisateur
from app.auth.repository import AuthRepository
from app.auth.schemas import LivreurAccountCreate, LoginRequest, RegisterClientRequest
from app.clients.models import ClientExpediteur
from app.clients.repository import ClientRepository
from app.core.config import Settings
from app.core.exceptions import (
    AlreadyExistsException,
    NotFoundException,
    UnauthorizedException,
)
from app.core.security import create_access_token, hash_password, verify_password
from app.livreurs.repository import LivreurRepository

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(
        self,
        repository: AuthRepository,
        client_repository: ClientRepository,
        livreur_repository: LivreurRepository,
        settings: Settings,
    ) -> None:
        self.repository = repository
        self.client_repository = client_repository
        self.livreur_repository = livreur_repository
        self.settings = settings

    def register_client(self, data: RegisterClientRequest) -> Utilisateur:
        self._ensure_email_available(data.email)
        client = self.client_repository.add(
            ClientExpediteur(
                nom=data.nom,
                prenom=data.prenom,
                email=data.email,
                telephone=data.telephone,
                address=data.adresse,
            )
        )
        user = self.repository.add(
            Utilisateur(
                email=data.email,
                mot_de_passe_hash=hash_password(data.mot_de_passe),
                role=RoleUtilisateur.CLIENT_EXPEDITEUR,
                client_expediteur_id=client.id,
            )
        )
        self.repository.commit()
        logger.info(
            "Client account registered user_id=%s client_id=%s",
            user.id,
            client.id,
        )
        return user

    def login(self, data: LoginRequest) -> str:
        user = self.repository.get_by_email(data.email)
        if user is None or not verify_password(
            data.mot_de_passe, user.mot_de_passe_hash
        ):
            raise UnauthorizedException("Invalid email or password")
        if not user.actif:
            raise UnauthorizedException("User account is inactive")

        token = create_access_token(user.id, user.role, self.settings)
        logger.info("User logged in user_id=%s role=%s", user.id, user.role.value)
        return token

    def create_livreur_account(self, data: LivreurAccountCreate) -> Utilisateur:
        if self.livreur_repository.get(data.livreur_id) is None:
            raise NotFoundException(f"Livreur {data.livreur_id} not found")
        if self.repository.get_by_email(data.email) is not None:
            raise AlreadyExistsException(
                f"A user with email '{data.email}' already exists"
            )
        if self.repository.get_by_livreur_id(data.livreur_id) is not None:
            raise AlreadyExistsException(
                f"Livreur {data.livreur_id} already has an account"
            )

        user = self.repository.add(
            Utilisateur(
                email=data.email,
                mot_de_passe_hash=hash_password(data.mot_de_passe),
                role=RoleUtilisateur.LIVREUR,
                livreur_id=data.livreur_id,
            )
        )
        self.repository.commit()
        logger.info(
            "Livreur account created user_id=%s livreur_id=%s",
            user.id,
            data.livreur_id,
        )
        return user

    def _ensure_email_available(self, email: str) -> None:
        if (
            self.repository.get_by_email(email) is not None
            or self.client_repository.get_by_email(email) is not None
        ):
            raise AlreadyExistsException(
                f"An account with email '{email}' already exists"
            )
