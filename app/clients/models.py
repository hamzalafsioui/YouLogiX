from __future__ import annotations
from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped,mapped_column,relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.auth.models import Utilisateur
    from app.colis.models import Colis


class ClientExpediteur(Base):
    __tablename__ = "clients_expediteurs"

    id:Mapped[int] = mapped_column(primary_key=True)
    nom:Mapped[str] = mapped_column(String(100))
    prenom:Mapped[str] = mapped_column(String(100))
    email:Mapped[str] = mapped_column(String(255),unique=True)
    telephone:Mapped[str] = mapped_column(String(10))
    address: Mapped[str] = mapped_column(String(255))

    colis: Mapped[list[Colis]] = relationship(back_populates="client_expediteur")
    utilisateur: Mapped[Utilisateur | None] = relationship(
        back_populates="client_expediteur", uselist=False
    )