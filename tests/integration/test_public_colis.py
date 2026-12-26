from collections.abc import Generator
from datetime import datetime, timedelta, timezone

import pytest

from app.clients.models import ClientExpediteur
from app.colis.enums import PrioriteColis, StatutColis
from app.colis.models import Colis
from app.destinataires.models import Destinataire
from app.historique.models import HistoriqueStatut
from app.livreurs.models import Livreur
from app.zones.models import Zone


@pytest.fixture
def public_env(db_env) -> Generator[dict, None, None]:
    client, TestingSession = db_env

    t0 = datetime(2026, 12, 24, 10, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(hours=2)

    with TestingSession() as db:
        zone = Zone(nom="Rabat Agdal", code_postal="10000")
        client_exp = ClientExpediteur(
            nom="SecretSender",
            prenom="Karim",
            email="secret.sender@example.com",
            telephone="0611111111",
            address="12 rue Hassan II, Casablanca",
        )
        dest = Destinataire(
            nom="SecretRecipient",
            prenom="Salma",
            email="secret.dest@example.com",
            telephone="0622222222",
            adresse="5 avenue Mohammed V, Rabat",
        )
        livreur = Livreur(
            nom="SecretCourier",
            prenom="Youssef",
            telephone="0633333333",
            vehicule="Moto",
        )
        db.add_all([zone, client_exp, dest, livreur])
        db.flush()

        colis_with_history = Colis(
            description="Sensitive description",
            poids=3.5,
            status=StatutColis.EN_TRANSIT,
            priorite=PrioriteColis.URGENTE,
            ville_destination="Rabat",
            created_at=t0,
            client_expediteur_id=client_exp.id,
            destinataire_id=dest.id,
            zone_id=zone.id,
            livreur_id=livreur.id,
        )
        colis_without_history = Colis(
            description="Created only",
            poids=1.0,
            status=StatutColis.CREE,
            priorite=PrioriteColis.NORMAL,
            ville_destination="Fes",
            created_at=t0,
            client_expediteur_id=client_exp.id,
            destinataire_id=dest.id,
            zone_id=zone.id,
        )
        db.add_all([colis_with_history, colis_without_history])
        db.flush()

        db.add_all(
            [
                HistoriqueStatut(
                    colis_id=colis_with_history.id,
                    ancien_statut=None,
                    nouveau_statut=StatutColis.CREE,
                    timestamp=t0,
                    livreur_id=None,
                ),
                HistoriqueStatut(
                    colis_id=colis_with_history.id,
                    ancien_statut=StatutColis.CREE,
                    nouveau_statut=StatutColis.EN_TRANSIT,
                    timestamp=t1,
                    livreur_id=livreur.id,
                ),
            ]
        )
        db.commit()

        data = {
            "client": client,
            "colis_with_history_id": colis_with_history.id,
            "colis_without_history_id": colis_without_history.id,
            "t0": t0,
            "t1": t1,
        }

    yield data


def test_public_colis_status_returns_only_non_sensitive_fields(public_env) -> None:
    resp = public_env["client"].get(
        f"/public/colis/{public_env['colis_with_history_id']}/statut"
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert set(body.keys()) == {"statut", "derniere_mise_a_jour", "ville_destination"}
    assert body["statut"] == "en_transit"
    assert body["ville_destination"] == "Rabat"
    assert (
        datetime.fromisoformat(body["derniere_mise_a_jour"]).replace(tzinfo=None)
        == public_env["t1"].replace(tzinfo=None)
    )
    assert "Secret" not in resp.text
    assert "Sensitive" not in resp.text


def test_public_colis_status_falls_back_to_created_at_when_no_history(public_env) -> None:
    resp = public_env["client"].get(
        f"/public/colis/{public_env['colis_without_history_id']}/statut"
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert body["statut"] == "cree"
    assert body["ville_destination"] == "Fes"
    assert (
        datetime.fromisoformat(body["derniere_mise_a_jour"]).replace(tzinfo=None)
        == public_env["t0"].replace(tzinfo=None)
    )


def test_public_colis_status_returns_404_when_not_found(public_env) -> None:
    resp = public_env["client"].get("/public/colis/99999/statut")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "not_found"
