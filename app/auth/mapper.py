from app.auth.models import Utilisateur
from app.auth.schemas import UserOut


def to_user_out(user: Utilisateur) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        role=user.role,
        actif=user.actif,
        created_at=user.created_at,
        client_expediteur_id=user.client_expediteur_id,
        livreur_id=user.livreur_id,
    )
