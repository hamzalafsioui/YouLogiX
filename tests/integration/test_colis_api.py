from collections.abc import Generator

import pytest

from app.auth.enums import RoleUtilisateur
from app.auth.models import Utilisateur
from app.clients.models import ClientExpediteur
from app.core.security import hash_password
from app.destinataires.models import Destinataire
from app.livreurs.models import Livreur
from app.zones.models import Zone


@pytest.fixture
def colis_env(db_env) -> Generator[dict, None, None]:
    client, TestingSession = db_env

    with TestingSession() as db:
        z1 = Zone(nom="Casablanca Centre", code_postal="20000")
        z2 = Zone(nom="Rabat Agdal", code_postal="10000")
        c1 = ClientExpediteur(
            nom="Alaoui",
            prenom="Karim",
            email="karim@example.com",
            telephone="0611111111",
            address="12 rue Hassan II, Casablanca",
        )
        d1 = Destinataire(
            nom="Bennani",
            prenom="Salma",
            email=None,
            telephone="0622222222",
            adresse="5 avenue Mohammed V, Rabat",
        )
        db.add_all([z1, z2, c1, d1])
        db.flush()

        l1 = Livreur(
            nom="Youssef",
            prenom="Amrani",
            telephone="0633333333",
            vehicule="Moto",
            zone_assignee_id=z1.id,
        )
        l2 = Livreur(
            nom="Sara",
            prenom="Idrissi",
            telephone="0644444444",
            vehicule="Van",
            zone_assignee_id=z2.id,
        )
        mgr = Utilisateur(
            email="admin@youexpress.ma",
            mot_de_passe_hash=hash_password("ManagerPass123!"),
            role=RoleUtilisateur.GESTIONNAIRE,
        )
        db.add_all([l1, l2, mgr])
        db.commit()

        ids = {
            "z1_id": z1.id,
            "z2_id": z2.id,
            "c1_id": c1.id,
            "d1_id": d1.id,
            "l1_id": l1.id,
            "l2_id": l2.id,
        }

    token = client.post(
        "/auth/login",
        json={"email": "admin@youexpress.ma", "mot_de_passe": "ManagerPass123!"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    yield {"client": client, "headers": headers, **ids}


def test_colis_lifecycle_history_and_guards(colis_env) -> None:
    client = colis_env["client"]
    h = colis_env["headers"]

    created = client.post(
        "/colis",
        headers=h,
        json={
            "description": "Laptop Dell",
            "poids": 2.5,
            "priorite": "urgente",
            "ville_destination": "Rabat",
            "client_expediteur_id": colis_env["c1_id"],
            "destinataire_id": colis_env["d1_id"],
            "zone_id": colis_env["z1_id"],
        },
    )
    assert created.status_code == 201, created.text
    colis_id = created.json()["id"]
    assert created.json()["statut"] == "cree"

    assert (
        client.patch(
            f"/colis/{colis_id}/statut",
            headers=h,
            json={"nouveau_statut": "collect"},
        ).status_code
        == 422
    )
    assert (
        client.patch(
            f"/colis/{colis_id}/assign",
            headers=h,
            json={"livreur_id": colis_env["l2_id"]},
        ).status_code
        == 422
    )

    assigned = client.patch(
        f"/colis/{colis_id}/assign",
        headers=h,
        json={"livreur_id": colis_env["l1_id"]},
    )
    assert assigned.status_code == 200
    assert assigned.json()["livreur"]["id"] == colis_env["l1_id"]

    re_zoned = client.put(
        f"/colis/{colis_id}",
        headers=h,
        json={"zone_id": colis_env["z2_id"]},
    )
    assert re_zoned.status_code == 200
    assert re_zoned.json()["zone"]["id"] == colis_env["z2_id"]
    assert re_zoned.json()["livreur"] is None

    assert (
        client.patch(
            f"/colis/{colis_id}/assign",
            headers=h,
            json={"livreur_id": colis_env["l2_id"]},
        ).status_code
        == 200
    )

    skip = client.patch(
        f"/colis/{colis_id}/statut",
        headers=h,
        json={"nouveau_statut": "en_transit"},
    )
    assert skip.status_code == 409
    assert skip.json()["error"]["code"] == "invalid_status_transition"

    for step in ("collect", "en_stock", "en_transit"):
        res = client.patch(
            f"/colis/{colis_id}/statut",
            headers=h,
            json={"nouveau_statut": step},
        )
        assert res.status_code == 200

    assert client.delete(f"/colis/{colis_id}", headers=h).status_code == 422

    assert (
        client.patch(
            f"/colis/{colis_id}/statut",
            headers=h,
            json={"nouveau_statut": "livre"},
        ).status_code
        == 200
    )

    hist = client.get(f"/colis/{colis_id}/historique", headers=h)
    assert hist.status_code == 200
    assert hist.json()["total"] == 5

    assert (
        client.put(
            f"/colis/{colis_id}", headers=h, json={"description": "Edited"}
        ).status_code
        == 422
    )
    assert (
        client.patch(
            f"/colis/{colis_id}/assign",
            headers=h,
            json={"livreur_id": colis_env["l2_id"]},
        ).status_code
        == 422
    )

    assert client.delete(f"/colis/{colis_id}", headers=h).status_code == 204
    assert client.get(f"/colis/{colis_id}/historique", headers=h).status_code == 404


def test_colis_pagination_filters_and_sorting(colis_env) -> None:
    client = colis_env["client"]
    h = colis_env["headers"]

    samples = [
        ("Laptop Pro", "1.00", "normale", "Casablanca", colis_env["z1_id"]),
        ("Laptop Air", "2.00", "urgente", "Rabat", colis_env["z2_id"]),
        ("Tablet Mini", "3.00", "urgente", "Rabat", colis_env["z2_id"]),
        ("Phone Case", "0.50", "normale", "Fes", colis_env["z1_id"]),
    ]
    created_ids = []
    for desc, poids, prio, ville, zone_id in samples:
        res = client.post(
            "/colis",
            headers=h,
            json={
                "description": desc,
                "poids": poids,
                "priorite": prio,
                "ville_destination": ville,
                "client_expediteur_id": colis_env["c1_id"],
                "destinataire_id": colis_env["d1_id"],
                "zone_id": zone_id,
            },
        )
        assert res.status_code == 201
        created_ids.append(res.json()["id"])

    # Assign and move one parcel to 'collect'
    client.patch(
        f"/colis/{created_ids[1]}/assign",
        headers=h,
        json={"livreur_id": colis_env["l2_id"]},
    )
    client.patch(
        f"/colis/{created_ids[1]}/statut",
        headers=h,
        json={"nouveau_statut": "collect"},
    )

    # Pagination: page 1 & page 2 of size 2
    p1 = client.get("/colis?page=1&size=2&sort_by=id&order=asc", headers=h).json()
    p2 = client.get("/colis?page=2&size=2&sort_by=id&order=asc", headers=h).json()
    assert p1["total"] == 4 and p1["pages"] == 2 and len(p1["items"]) == 2
    assert len(p2["items"]) == 2
    assert {i["id"] for i in p1["items"]}.isdisjoint({i["id"] for i in p2["items"]})

    # Filter by priorite + ville (case-insensitive) + search q + sort_by poids desc
    filtered = client.get(
        "/colis?priorite=urgente&ville=rabat&sort_by=poids&order=desc", headers=h
    ).json()
    assert filtered["total"] == 2
    assert [item["description"] for item in filtered["items"]] == [
        "Tablet Mini",
        "Laptop Air",
    ]

    # Filter by statut=collect + zone_id
    by_status = client.get(
        f"/colis?statut=collect&zone_id={colis_env['z2_id']}", headers=h
    ).json()
    assert by_status["total"] == 1
    assert by_status["items"][0]["id"] == created_ids[1]

    # Search q
    by_q = client.get("/colis?q=laptop", headers=h).json()
    assert by_q["total"] == 2
