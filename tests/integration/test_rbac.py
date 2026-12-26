from collections.abc import Generator

import httpx
import pytest

from app.auth.enums import RoleUtilisateur
from app.auth.models import Utilisateur
from app.chatbot.dependencies import get_llm_client
from app.chatbot.llm_client import LLMClient
from app.clients.models import ClientExpediteur
from app.colis.enums import PrioriteColis, StatutColis
from app.colis.models import Colis
from app.core.config import Settings
from app.core.security import hash_password
from app.destinataires.models import Destinataire
from app.livreurs.models import Livreur
from app.main import app
from app.zones.models import Zone


@pytest.fixture
def rbac_env(db_env) -> Generator[dict, None, None]:
    client, TestingSession = db_env

    with TestingSession() as db:
        zone = Zone(nom="Casablanca Centre", code_postal="20000")
        db.add(zone)
        db.flush()

        c1 = ClientExpediteur(
            nom="Client",
            prenom="One",
            email="client1@example.com",
            telephone="0611111111",
            address="12 rue Hassan II, Casablanca",
        )
        c2 = ClientExpediteur(
            nom="Client",
            prenom="Two",
            email="client2@example.com",
            telephone="0622222222",
            address="45 boulevard Zerktouni, Casablanca",
        )
        dest = Destinataire(
            nom="Bennani",
            prenom="Salma",
            email=None,
            telephone="0633333333",
            adresse="5 avenue Mohammed V, Rabat",
        )
        l1 = Livreur(
            nom="Livreur",
            prenom="One",
            telephone="0644444444",
            vehicule="Moto",
            zone_assignee_id=zone.id,
        )
        l2 = Livreur(
            nom="Livreur",
            prenom="Two",
            telephone="0655555555",
            vehicule="Van",
            zone_assignee_id=zone.id,
        )
        db.add_all([c1, c2, dest, l1, l2])
        db.flush()

        pw = hash_password("SecretPass123!")
        u_mgr = Utilisateur(
            email="admin@youexpress.ma",
            mot_de_passe_hash=pw,
            role=RoleUtilisateur.GESTIONNAIRE,
        )
        u_c1 = Utilisateur(
            email="client1@example.com",
            mot_de_passe_hash=pw,
            role=RoleUtilisateur.CLIENT_EXPEDITEUR,
            client_expediteur_id=c1.id,
        )
        u_c2 = Utilisateur(
            email="client2@example.com",
            mot_de_passe_hash=pw,
            role=RoleUtilisateur.CLIENT_EXPEDITEUR,
            client_expediteur_id=c2.id,
        )
        u_l1 = Utilisateur(
            email="livreur1@youexpress.ma",
            mot_de_passe_hash=pw,
            role=RoleUtilisateur.LIVREUR,
            livreur_id=l1.id,
        )
        u_l2 = Utilisateur(
            email="livreur2@youexpress.ma",
            mot_de_passe_hash=pw,
            role=RoleUtilisateur.LIVREUR,
            livreur_id=l2.id,
        )
        db.add_all([u_mgr, u_c1, u_c2, u_l1, u_l2])
        db.flush()

        colis_c1_l1 = Colis(
            description="Client 1 parcel assigned to Livreur 1",
            poids=1.5,
            status=StatutColis.CREE,
            priorite=PrioriteColis.NORMAL,
            ville_destination="Casablanca",
            client_expediteur_id=c1.id,
            destinataire_id=dest.id,
            zone_id=zone.id,
            livreur_id=l1.id,
        )
        colis_c2_l2 = Colis(
            description="Client 2 parcel assigned to Livreur 2",
            poids=2.0,
            status=StatutColis.CREE,
            priorite=PrioriteColis.URGENTE,
            ville_destination="Rabat",
            client_expediteur_id=c2.id,
            destinataire_id=dest.id,
            zone_id=zone.id,
            livreur_id=l2.id,
        )
        db.add_all([colis_c1_l1, colis_c2_l2])
        db.commit()

        data = {
            "zone_id": zone.id,
            "c1_id": c1.id,
            "c2_id": c2.id,
            "dest_id": dest.id,
            "l1_id": l1.id,
            "l2_id": l2.id,
            "colis_c1_l1_id": colis_c1_l1.id,
            "colis_c2_l2_id": colis_c2_l2.id,
        }

    def _auth_header(email: str) -> dict[str, str]:
        resp = client.post(
            "/auth/login", json={"email": email, "mot_de_passe": "SecretPass123!"}
        )
        assert resp.status_code == 200, resp.text
        return {"Authorization": f"Bearer {resp.json()['access_token']}"}

    data["client"] = client
    data["mgr_headers"] = _auth_header("admin@youexpress.ma")
    data["c1_headers"] = _auth_header("client1@example.com")
    data["l1_headers"] = _auth_header("livreur1@youexpress.ma")

    yield data


def test_unauthenticated_requests_to_protected_routes_return_401(rbac_env) -> None:
    client = rbac_env["client"]
    endpoints = [
        ("GET", "/zones"),
        ("GET", "/clients"),
        ("GET", "/destinataires"),
        ("GET", "/livreurs"),
        ("GET", "/colis"),
        ("GET", f"/colis/{rbac_env['colis_c1_l1_id']}"),
        ("GET", f"/colis/{rbac_env['colis_c1_l1_id']}/historique"),
        ("GET", f"/livreurs/{rbac_env['l1_id']}/colis"),
    ]
    for method, path in endpoints:
        resp = client.request(method, path)
        assert resp.status_code == 401, f"{method} {path} returned {resp.status_code}"
        assert resp.json()["error"]["code"] == "unauthorized"


def test_chatbot_remains_accessible_without_authentication(rbac_env) -> None:
    settings = Settings(
        database_url="postgresql+psycopg2://x:x@localhost/x",
        jwt_secret_key="test-secret-key-with-at-least-32-bytes-len",
        llm_api_url="http://llm.test/v1/chat/completions",
        llm_model="test-model",
    )

    def override_llm():
        handler = lambda r: httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": "Public ok"}}]},
        )
        with httpx.Client(transport=httpx.MockTransport(handler)) as http:
            yield LLMClient(http, settings)

    app.dependency_overrides[get_llm_client] = override_llm
    resp = rbac_env["client"].post("/chatbot/ask", json={"question": "Hello?"})
    assert resp.status_code == 200
    assert resp.json() == {"answer": "Public ok"}


def test_client_expediteur_permissions_and_ownership(rbac_env) -> None:
    client = rbac_env["client"]
    h = rbac_env["c1_headers"]

    assert client.get("/zones", headers=h).status_code == 403
    assert client.get("/clients", headers=h).status_code == 403
    assert client.get("/destinataires", headers=h).status_code == 403
    assert client.get("/livreurs", headers=h).status_code == 403
    assert client.get(f"/livreurs/{rbac_env['l1_id']}/colis", headers=h).status_code == 403
    assert (
        client.get(
            f"/colis/{rbac_env['colis_c1_l1_id']}/historique", headers=h
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/colis/{rbac_env['colis_c1_l1_id']}/statut",
            headers=h,
            json={"nouveau_statut": "collect"},
        ).status_code
        == 403
    )

    listed = client.get("/colis", headers=h)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == rbac_env["colis_c1_l1_id"]

    assert (
        client.get(
            f"/colis?client_expediteur_id={rbac_env['c2_id']}", headers=h
        ).status_code
        == 403
    )
    assert client.get(f"/colis/{rbac_env['colis_c1_l1_id']}", headers=h).status_code == 200
    assert client.get(f"/colis/{rbac_env['colis_c2_l2_id']}", headers=h).status_code == 403

    own_payload = {
        "description": "My new parcel",
        "poids": 1.2,
        "ville_destination": "Casablanca",
        "client_expediteur_id": rbac_env["c1_id"],
        "destinataire_id": rbac_env["dest_id"],
        "zone_id": rbac_env["zone_id"],
    }
    assert client.post("/colis", headers=h, json=own_payload).status_code == 201

    other_payload = {**own_payload, "client_expediteur_id": rbac_env["c2_id"]}
    assert client.post("/colis", headers=h, json=other_payload).status_code == 403


def test_livreur_permissions_and_ownership(rbac_env) -> None:
    client = rbac_env["client"]
    h = rbac_env["l1_headers"]

    assert client.get("/zones", headers=h).status_code == 403
    assert client.get("/colis", headers=h).status_code == 403
    assert client.get(f"/colis/{rbac_env['colis_c1_l1_id']}", headers=h).status_code == 403
    assert (
        client.get(
            f"/colis/{rbac_env['colis_c1_l1_id']}/historique", headers=h
        ).status_code
        == 403
    )

    own_list = client.get(f"/livreurs/{rbac_env['l1_id']}/colis", headers=h)
    assert own_list.status_code == 200
    assert own_list.json()["total"] == 1
    assert client.get(f"/livreurs/{rbac_env['l2_id']}/colis", headers=h).status_code == 403

    ok_patch = client.patch(
        f"/livreurs/{rbac_env['l1_id']}/colis/{rbac_env['colis_c1_l1_id']}/statut",
        headers=h,
        json={"nouveau_statut": "collect"},
    )
    assert ok_patch.status_code == 200
    assert ok_patch.json()["statut"] == "collect"

    assert (
        client.patch(
            f"/livreurs/{rbac_env['l2_id']}/colis/{rbac_env['colis_c2_l2_id']}/statut",
            headers=h,
            json={"nouveau_statut": "collect"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/livreurs/{rbac_env['l1_id']}/colis/{rbac_env['colis_c2_l2_id']}/statut",
            headers=h,
            json={"nouveau_statut": "collect"},
        ).status_code
        == 403
    )


def test_gestionnaire_has_full_access(rbac_env) -> None:
    client = rbac_env["client"]
    h = rbac_env["mgr_headers"]

    assert client.get("/zones", headers=h).status_code == 200
    assert client.get("/clients", headers=h).status_code == 200
    assert client.get("/destinataires", headers=h).status_code == 200
    assert client.get("/livreurs", headers=h).status_code == 200
    assert client.get("/colis", headers=h).json()["total"] == 2
    assert (
        client.get(
            f"/colis/{rbac_env['colis_c1_l1_id']}/historique", headers=h
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/colis/{rbac_env['colis_c1_l1_id']}/statut",
            headers=h,
            json={"nouveau_statut": "collect"},
        ).status_code
        == 200
    )
