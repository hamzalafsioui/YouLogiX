from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

from app.auth.enums import RoleUtilisateur
from app.auth.mapper import to_user_out
from app.chatbot.mapper import to_chat_response
from app.clients.mapper import to_client_out, to_client_page
from app.colis.enums import PrioriteColis, StatutColis
from app.colis.mapper import to_colis_out, to_colis_page, to_public_colis_statut_out
from app.core.pagination import PaginationParams
from app.destinataires.mapper import to_destinataire_out, to_destinataire_page
from app.historique.mapper import to_historique_out, to_historique_page
from app.livreurs.mapper import to_livreur_out, to_livreur_page
from app.zones.mapper import to_zone_out, to_zone_page


def test_zone_mapper() -> None:
    zone = SimpleNamespace(id=1, nom="Casablanca Centre", code_postal="20000")
    out = to_zone_out(zone)
    assert out.id == 1 and out.nom == "Casablanca Centre" and out.code_postal == "20000"
    page = to_zone_page([zone], 1, PaginationParams(page=1, size=20))
    assert page.total == 1 and page.pages == 1 and len(page.items) == 1


def test_client_and_destinataire_mappers() -> None:
    client = SimpleNamespace(
        id=2,
        nom="Alaoui",
        prenom="Karim",
        email="karim@example.com",
        telephone="0612345678",
        address="12 rue Hassan II",
    )
    c_out = to_client_out(client)
    assert c_out.adresse == "12 rue Hassan II"
    assert to_client_page([client], 1, PaginationParams(page=1, size=10)).total == 1

    dest = SimpleNamespace(
        id=3,
        nom="Bennani",
        prenom="Salma",
        email=None,
        telephone="0612345679",
        adresse="5 avenue Mohammed V",
    )
    d_out = to_destinataire_out(dest)
    assert d_out.email is None and d_out.adresse == "5 avenue Mohammed V"
    assert to_destinataire_page([dest], 1, PaginationParams(page=1, size=10)).total == 1


def test_livreur_mapper_with_and_without_zone() -> None:
    zone = SimpleNamespace(id=1, nom="Rabat Agdal", code_postal="10000")
    l1 = SimpleNamespace(
        id=1,
        nom="Amrani",
        prenom="Youssef",
        telephone="0600000001",
        vehicule="Moto",
        zone_assignee=zone,
    )
    l2 = SimpleNamespace(
        id=2,
        nom="Zaidi",
        prenom="Omar",
        telephone="0600000002",
        vehicule="Van",
        zone_assignee=None,
    )
    assert to_livreur_out(l1).zone_assignee.nom == "Rabat Agdal"
    assert to_livreur_out(l2).zone_assignee is None
    page = to_livreur_page([l1, l2], 2, PaginationParams(page=1, size=1))
    assert page.pages == 2 and len(page.items) == 2


def test_colis_and_public_mappers() -> None:
    now = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)
    zone = SimpleNamespace(id=1, nom="Rabat Agdal", code_postal="10000")
    sender = SimpleNamespace(id=2, nom="Alaoui", prenom="Karim")
    dest = SimpleNamespace(id=3, nom="Bennani", prenom="Salma")
    livreur = SimpleNamespace(id=4, nom="Amrani", prenom="Youssef")

    colis = SimpleNamespace(
        id=10,
        description="Laptop",
        poids=Decimal("2.50"),
        status=StatutColis.EN_TRANSIT,
        priorite=PrioriteColis.URGENTE,
        ville_destination="Rabat",
        created_at=now,
        zone=zone,
        client_expediteur=sender,
        destinataire=dest,
        livreur=livreur,
    )
    out = to_colis_out(colis)
    assert out.poids == 2.5 and out.statut == StatutColis.EN_TRANSIT
    assert out.livreur is not None and out.livreur.id == 4
    assert to_colis_page([colis], 1, PaginationParams(page=1, size=10)).total == 1

    pub = to_public_colis_statut_out(StatutColis.EN_TRANSIT, now, "Rabat")
    assert pub.statut == StatutColis.EN_TRANSIT
    assert pub.derniere_mise_a_jour == now
    assert pub.ville_destination == "Rabat"


def test_historique_auth_and_chatbot_mappers() -> None:
    now = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)
    entry = SimpleNamespace(
        id=1,
        colis_id=10,
        ancien_statut=None,
        nouveau_statut=StatutColis.CREE,
        timestamp=now,
        livreur_id=None,
    )
    assert to_historique_out(entry).nouveau_statut == StatutColis.CREE
    assert to_historique_page([entry], 1, PaginationParams(page=1, size=10)).total == 1

    user = SimpleNamespace(
        id=5,
        email="admin@youexpress.ma",
        role=RoleUtilisateur.GESTIONNAIRE,
        actif=True,
        created_at=now,
        client_expediteur_id=None,
        livreur_id=None,
    )
    assert to_user_out(user).role == RoleUtilisateur.GESTIONNAIRE
    assert to_chat_response("Hello").answer == "Hello"
