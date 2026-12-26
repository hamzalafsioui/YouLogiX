from app.auth.enums import RoleUtilisateur
from app.auth.models import Utilisateur
from app.core.security import hash_password
from app.livreurs.models import Livreur
from app.zones.models import Zone


def _register_payload(email: str = "Hamza.Lafsioui@Example.COM") -> dict:
    return {
        "nom": "Lafsioui",
        "prenom": "Hamza",
        "email": email,
        "telephone": "0612345678",
        "adresse": "12 rue Hassan II, Casablanca",
        "mot_de_passe": "StrongPass123!",
    }


def test_register_login_and_me_flow(db_env) -> None:
    client, _ = db_env

    reg = client.post("/auth/register", json=_register_payload())
    assert reg.status_code == 201, reg.text
    user_data = reg.json()
    assert user_data["email"] == "hamza.lafsioui@example.com"
    assert user_data["role"] == "CLIENT_EXPEDITEUR"
    assert user_data["actif"] is True
    assert user_data["client_expediteur_id"] is not None
    assert user_data["livreur_id"] is None
    assert "mot_de_passe_hash" not in user_data

    login = client.post(
        "/auth/login",
        json={"email": "HAMZA.LAFSIOUI@EXAMPLE.COM", "mot_de_passe": "StrongPass123!"},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    assert login.json()["token_type"] == "bearer"

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200, me.text
    assert me.json()["id"] == user_data["id"]
    assert me.json()["email"] == "hamza.lafsioui@example.com"


def test_register_duplicate_email_returns_409(db_env) -> None:
    client, _ = db_env
    assert client.post("/auth/register", json=_register_payload()).status_code == 201
    dup = client.post("/auth/register", json=_register_payload("hamza.lafsioui@example.com"))
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "already_exists"


def test_login_invalid_credentials_and_inactive_user_return_401(db_env) -> None:
    client, Session = db_env
    assert client.post("/auth/register", json=_register_payload()).status_code == 201

    bad_pw = client.post(
        "/auth/login",
        json={"email": "hamza.lafsioui@example.com", "mot_de_passe": "WrongPassword"},
    )
    assert bad_pw.status_code == 401
    assert bad_pw.json()["error"]["code"] == "unauthorized"

    with Session() as db:
        user = db.query(Utilisateur).filter_by(email="hamza.lafsioui@example.com").one()
        user.actif = False
        db.commit()

    inactive = client.post(
        "/auth/login",
        json={"email": "hamza.lafsioui@example.com", "mot_de_passe": "StrongPass123!"},
    )
    assert inactive.status_code == 401


def test_me_requires_valid_bearer_token(db_env) -> None:
    client, _ = db_env
    assert client.get("/auth/me").status_code == 401
    assert (
        client.get("/auth/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code
        == 401
    )


def test_manager_can_create_livreur_account_and_client_gets_403(db_env) -> None:
    client, Session = db_env

    with Session() as db:
        zone = Zone(nom="Casablanca Centre", code_postal="20000")
        db.add(zone)
        db.flush()
        livreur = Livreur(
            nom="Bennani",
            prenom="Youssef",
            telephone="0600000001",
            vehicule="Moto",
            zone_assignee_id=zone.id,
        )
        manager = Utilisateur(
            email="admin@youexpress.ma",
            mot_de_passe_hash=hash_password("ManagerPass123!"),
            role=RoleUtilisateur.GESTIONNAIRE,
        )
        db.add_all([livreur, manager])
        db.commit()
        livreur_id = livreur.id

    assert client.post("/auth/register", json=_register_payload()).status_code == 201
    client_token = client.post(
        "/auth/login",
        json={"email": "hamza.lafsioui@example.com", "mot_de_passe": "StrongPass123!"},
    ).json()["access_token"]

    forbidden = client.post(
        "/auth/livreurs",
        headers={"Authorization": f"Bearer {client_token}"},
        json={
            "email": "youssef@youexpress.ma",
            "mot_de_passe": "LivreurPass123!",
            "livreur_id": livreur_id,
        },
    )
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "forbidden"

    mgr_token = client.post(
        "/auth/login",
        json={"email": "admin@youexpress.ma", "mot_de_passe": "ManagerPass123!"},
    ).json()["access_token"]

    created = client.post(
        "/auth/livreurs",
        headers={"Authorization": f"Bearer {mgr_token}"},
        json={
            "email": "youssef@youexpress.ma",
            "mot_de_passe": "LivreurPass123!",
            "livreur_id": livreur_id,
        },
    )
    assert created.status_code == 201, created.text
    assert created.json()["role"] == "LIVREUR"
    assert created.json()["livreur_id"] == livreur_id

    dup = client.post(
        "/auth/livreurs",
        headers={"Authorization": f"Bearer {mgr_token}"},
        json={
            "email": "other@youexpress.ma",
            "mot_de_passe": "LivreurPass123!",
            "livreur_id": livreur_id,
        },
    )
    assert dup.status_code == 409
