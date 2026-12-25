from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.auth.enums import RoleUtilisateur
from app.auth.schemas import LivreurAccountCreate, LoginRequest, RegisterClientRequest
from app.auth.service import AuthService
from app.chatbot.schemas import ChatMessage, ChatRequest
from app.chatbot.service import ChatbotService
from app.clients.schemas import ClientCreate, ClientUpdate
from app.clients.service import ClientService
from app.core.config import Settings
from app.core.exceptions import (
    AlreadyExistsException,
    NotFoundException,
    ResourceInUseException,
    UnauthorizedException,
)
from app.core.pagination import PaginationParams, SortOrder
from app.core.security import hash_password
from app.destinataires.schemas import DestinataireCreate, DestinataireUpdate
from app.destinataires.service import DestinataireService
from app.historique.service import HistoriqueService
from app.livreurs.schemas import LivreurCreate, LivreurUpdate
from app.livreurs.service import LivreurService
from app.zones.schemas import ZoneCreate, ZoneUpdate
from app.zones.service import ZoneService

SETTINGS = Settings(
    database_url="postgresql+psycopg2://x:x@localhost/x",
    jwt_secret_key="test-secret-key-with-at-least-32-bytes-len",
    jwt_algorithm="HS256",
    jwt_access_token_expire_minutes=30,
)


def test_zone_service_crud_and_guards() -> None:
    repo = MagicMock()
    svc = ZoneService(repo)
    params = PaginationParams(page=1, size=20)

    repo.get_by_nom.return_value = None
    repo.add.side_effect = lambda z: setattr(z, "id", 1) or z
    created = svc.create(ZoneCreate(nom="Rabat", code_postal="10000"))
    assert created.id == 1
    repo.commit.assert_called_once()

    repo.get_by_nom.return_value = SimpleNamespace(id=1)
    with pytest.raises(AlreadyExistsException):
        svc.create(ZoneCreate(nom="Rabat", code_postal="10000"))

    repo.get.return_value = None
    with pytest.raises(NotFoundException):
        svc.get(99)

    zone = SimpleNamespace(id=1, nom="Rabat", code_postal="10000")
    repo.get.return_value = zone
    repo.get_by_nom.return_value = None
    svc.update(1, ZoneUpdate(nom="Rabat Agdal"))
    repo.update.assert_called_once_with(zone, {"nom": "Rabat Agdal"})

    repo.get_page.return_value = ([zone], 1)
    assert svc.list(params, "id", SortOrder.ASC) == ([zone], 1)

    repo.has_colis.return_value = True
    with pytest.raises(ResourceInUseException):
        svc.delete(1)
    repo.has_colis.return_value = False
    svc.delete(1)
    repo.delete.assert_called_once_with(zone)


def test_client_service_crud_and_guards() -> None:
    repo = MagicMock()
    svc = ClientService(repo)
    params = PaginationParams(page=1, size=20)

    repo.get_by_email.return_value = None
    repo.add.side_effect = lambda c: setattr(c, "id", 2) or c
    created = svc.create(
        ClientCreate(
            nom="Alaoui",
            prenom="Karim",
            email="karim@example.com",
            telephone="0612345678",
            adresse="12 rue Hassan II",
        )
    )
    assert created.id == 2 and created.address == "12 rue Hassan II"

    repo.get_by_email.return_value = SimpleNamespace(id=2)
    with pytest.raises(AlreadyExistsException):
        svc.create(
            ClientCreate(
                nom="Alaoui",
                prenom="Karim",
                email="karim@example.com",
                telephone="0612345678",
                adresse="12 rue Hassan II",
            )
        )

    client = SimpleNamespace(id=2, email="karim@example.com", address="12 rue Hassan II")
    repo.get.return_value = client
    repo.get_by_email.return_value = None
    svc.update(2, ClientUpdate(email="new@example.com", adresse="New address"))
    repo.update.assert_called_once_with(
        client, {"email": "new@example.com", "address": "New address"}
    )

    repo.get_page.return_value = ([client], 1)
    assert svc.list(params, "id", SortOrder.ASC, "karim") == ([client], 1)

    repo.has_colis.return_value = True
    with pytest.raises(ResourceInUseException):
        svc.delete(2)
    repo.has_colis.return_value = False
    svc.delete(2)
    repo.delete.assert_called_once_with(client)


def test_destinataire_service_crud_and_guards() -> None:
    repo = MagicMock()
    svc = DestinataireService(repo)
    params = PaginationParams(page=1, size=20)

    repo.add.side_effect = lambda d: setattr(d, "id", 3) or d
    created = svc.create(
        DestinataireCreate(
            nom="Bennani",
            prenom="Salma",
            email=None,
            telephone="0612345679",
            adresse="5 avenue Mohammed V",
        )
    )
    assert created.id == 3

    repo.get.return_value = None
    with pytest.raises(NotFoundException):
        svc.get(99)

    dest = SimpleNamespace(id=3, email="old@example.com")
    repo.get.return_value = dest
    svc.update(3, DestinataireUpdate(email=None))
    repo.update.assert_called_once_with(dest, {"email": None})

    repo.get_page.return_value = ([dest], 1)
    assert svc.list(params, "id", SortOrder.ASC, None) == ([dest], 1)

    repo.has_colis.return_value = True
    with pytest.raises(ResourceInUseException):
        svc.delete(3)
    repo.has_colis.return_value = False
    svc.delete(3)
    repo.delete.assert_called_once_with(dest)


def test_livreur_service_crud_and_guards() -> None:
    repo = MagicMock()
    zone_repo = MagicMock()
    svc = LivreurService(repo, zone_repo)
    params = PaginationParams(page=1, size=20)

    zone_repo.get.return_value = None
    with pytest.raises(NotFoundException):
        svc.create(
            LivreurCreate(
                nom="Amrani",
                prenom="Youssef",
                telephone="0600000001",
                vehicule="Moto",
                zone_assignee_id=99,
            )
        )

    zone_repo.get.return_value = SimpleNamespace(id=1)
    repo.add.side_effect = lambda l: setattr(l, "id", 4) or l
    created = svc.create(
        LivreurCreate(
            nom="Amrani",
            prenom="Youssef",
            telephone="0600000001",
            vehicule="Moto",
            zone_assignee_id=1,
        )
    )
    assert created.id == 4

    livreur = SimpleNamespace(id=4, zone_assignee_id=1)
    repo.get.return_value = livreur
    svc.update(4, LivreurUpdate(zone_assignee_id=None))
    repo.update.assert_called_once_with(livreur, {"zone_assignee_id": None})

    repo.get_page.return_value = ([livreur], 1)
    assert svc.list(params, "id", SortOrder.ASC, None, 1) == ([livreur], 1)

    repo.has_active_colis.return_value = True
    with pytest.raises(ResourceInUseException):
        svc.delete(4)
    repo.has_active_colis.return_value = False
    svc.delete(4)
    repo.delete.assert_called_once_with(livreur)


def test_auth_service_register_login_and_create_livreur() -> None:
    auth_repo = MagicMock()
    client_repo = MagicMock()
    livreur_repo = MagicMock()
    svc = AuthService(auth_repo, client_repo, livreur_repo, SETTINGS)

    auth_repo.get_by_email.return_value = None
    client_repo.get_by_email.return_value = None
    client_repo.add.side_effect = lambda c: setattr(c, "id", 10) or c
    auth_repo.add.side_effect = lambda u: setattr(u, "id", 20) or u

    user = svc.register_client(
        RegisterClientRequest(
            nom="Alaoui",
            prenom="Karim",
            email="karim@example.com",
            telephone="0612345678",
            adresse="12 rue Hassan II",
            mot_de_passe="StrongPass123!",
        )
    )
    assert user.id == 20 and user.client_expediteur_id == 10
    auth_repo.commit.assert_called_once()

    auth_repo.get_by_email.return_value = SimpleNamespace(
        id=20,
        email="karim@example.com",
        mot_de_passe_hash=hash_password("StrongPass123!"),
        role=RoleUtilisateur.CLIENT_EXPEDITEUR,
        actif=True,
    )
    token = svc.login(
        LoginRequest(email="karim@example.com", mot_de_passe="StrongPass123!")
    )
    assert isinstance(token, str) and len(token) > 10

    with pytest.raises(UnauthorizedException):
        svc.login(LoginRequest(email="karim@example.com", mot_de_passe="WrongPass"))

    livreur_repo.get.return_value = None
    with pytest.raises(NotFoundException):
        svc.create_livreur_account(
            LivreurAccountCreate(
                email="liv@example.com", mot_de_passe="StrongPass123!", livreur_id=99
            )
        )


def test_historique_and_chatbot_services() -> None:
    hist_repo = MagicMock()
    hist_svc = HistoriqueService(hist_repo)
    params = PaginationParams(page=1, size=20)

    hist_repo.colis_exists.return_value = False
    with pytest.raises(NotFoundException):
        hist_svc.list_for_colis(1, params, "timestamp", SortOrder.DESC)

    hist_repo.colis_exists.return_value = True
    hist_repo.get_page_by_colis.return_value = ([], 0)
    assert hist_svc.list_for_colis(1, params, "timestamp", SortOrder.DESC) == ([], 0)

    llm_client = MagicMock()
    llm_client.chat.return_value = "Stored in warehouse."
    chat_svc = ChatbotService(llm_client)
    answer = chat_svc.ask(
        ChatRequest(
            question="What is en_stock?",
            history=[ChatMessage(role="user", content="Hi")],
        )
    )
    assert answer == "Stored in warehouse."
    sent_messages = llm_client.chat.call_args.args[0]
    assert [m["role"] for m in sent_messages] == ["system", "user", "user"]
