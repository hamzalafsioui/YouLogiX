from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import Utilisateur


class AuthRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: int) -> Utilisateur | None:
        return self.db.get(Utilisateur, user_id)

    def get_by_email(self, email: str) -> Utilisateur | None:
        return self.db.scalar(select(Utilisateur).where(Utilisateur.email == email))

    def get_by_livreur_id(self, livreur_id: int) -> Utilisateur | None:
        return self.db.scalar(
            select(Utilisateur).where(Utilisateur.livreur_id == livreur_id)
        )

    def add(self, user: Utilisateur) -> Utilisateur:
        self.db.add(user)
        self.db.flush()
        self.db.refresh(user)
        return user

    def commit(self) -> None:
        self.db.commit()
