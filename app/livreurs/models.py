from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.auth.models import Utilisateur
    from app.colis.models import Colis
    from app.zones.models import Zone

class Livreur(Base):
    __tablename__ = "livreurs"


    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(100))
    prenom: Mapped[str] = mapped_column(String(100))
    telephone: Mapped[str] = mapped_column(String(20))
    vehicule: Mapped[str] = mapped_column(String(100))

    zone_assignee_id:Mapped[int | None] = mapped_column(ForeignKey("zones.id",ondelete="SET NULL"))

    zone_assignee: Mapped[Zone | None] = relationship(back_populates="livreurs")
    colis: Mapped[list[Colis]] = relationship(back_populates="livreur")
    utilisateur: Mapped[Utilisateur | None] = relationship(
        back_populates="livreur", uselist=False
    )