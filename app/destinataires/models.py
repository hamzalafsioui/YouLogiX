from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped,mapped_column,relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.colis.models import Colis

class Destinataire(Base):
    __tablename__ = "destinataires"

    id:Mapped[int] = mapped_column(primary_key=True)
    nom:Mapped[str] = mapped_column(String(100))
    prenom:Mapped[str] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    telephone: Mapped[str] = mapped_column(String(255))
    adresse: Mapped[str] = mapped_column(String(255))

    colis:Mapped[list[Colis]] = relationship(back_populates="destinataire")
