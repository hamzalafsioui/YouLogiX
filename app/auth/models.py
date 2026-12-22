from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.auth.enums import RoleUtilisateur
from app.core.database import Base

if TYPE_CHECKING:
    from app.clients.models import ClientExpediteur
    from app.livreurs.models import Livreur


class Utilisateur(Base):
    __tablename__ = "utilisateurs"
    __table_args__ = (
        CheckConstraint(
            "NOT (client_expediteur_id IS NOT NULL AND livreur_id IS NOT NULL)",
            name="ck_utilisateurs_single_profile",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[RoleUtilisateur] = mapped_column(
        Enum(RoleUtilisateur, name="role_utilisateur"),
        index=True,
    )
    actif: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    client_expediteur_id: Mapped[int | None] = mapped_column(
        ForeignKey("clients_expediteurs.id", ondelete="SET NULL"),
        unique=True,
    )
    livreur_id: Mapped[int | None] = mapped_column(
        ForeignKey("livreurs.id", ondelete="SET NULL"),
        unique=True,
    )

    client_expediteur: Mapped[ClientExpediteur | None] = relationship(
        back_populates="utilisateur"
    )
    livreur: Mapped[Livreur | None] = relationship(back_populates="utilisateur")
