from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime,ForeignKey,func
from sqlalchemy.dialects.postgresql import ENUM as PgEnum
from sqlalchemy.orm import Mapped,mapped_column,relationship

from app.colis.enums import StatutColis
from app.core.database import Base

if TYPE_CHECKING:
    from app.colis.models import Colis


class HistoriqueStatut(Base):
    __tablename__ = "historique_status"

    id:Mapped[int] = mapped_column(primary_key=True)
    colis_id:Mapped[int] = mapped_column(ForeignKey("colis.id",ondelete="CASCADE"),index=True)
    ancien_statut: Mapped[StatutColis | None] = mapped_column(
        PgEnum(StatutColis, name="statut_colis", create_type=False)
    )
    nouveau_statut: Mapped[StatutColis] = mapped_column(
        PgEnum(StatutColis, name="statut_colis", create_type=False)
    )
    timestamp:Mapped[datetime] = mapped_column(
        DateTime(timezone=True),server_default=func.now()
    )
    livreur_id:Mapped[int | None] = mapped_column(ForeignKey("livreurs.id",ondelete="SET NULL"))

    colis:Mapped[Colis] = relationship(back_populates="historique")
