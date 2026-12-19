from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped,mapped_column,relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.colis.models import Colis
    from app.livreurs.models import Livreur


class Zone(Base):
    __tablename__ = "zones"

    id:Mapped[int] = mapped_column(primary_key=True)
    nom:Mapped[str] = mapped_column(String(100),unique=True)
    code_postal:Mapped[str] = mapped_column(String(10),index = True)

    livreurs:Mapped[list[Livreur]] = relationship(back_populates="zone_assignee")
    colis:Mapped[list[Colis]] = relationship(back_populates="zone")