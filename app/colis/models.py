from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.colis.enums import PrioriteColis, StatutColis
from app.core.database import Base

if TYPE_CHECKING:
    from app.clients.models import ClientExpediteur
    from app.destinataires.models import Destinataire
    from app.historique.models import HistoriqueStatut
    from app.livreurs.models import Livreur
    from app.zones.models import Zone

class Colis(Base):
    __tablename__ = "colis"
    __table_args__ = (CheckConstraint("poids > 0", name="ck_colis_poids_positif"),)

    id:Mapped[int] = mapped_column(primary_key=True)
    description:Mapped[str] = mapped_column(String(500))
    poids:Mapped[Decimal] = mapped_column(Numeric(10,2))
    status:Mapped[StatutColis] = mapped_column(Enum(StatutColis,name="statut_colis"),
                                               default=StatutColis.CREE,
                                               index=True,)

    priorite:Mapped[PrioriteColis] = mapped_column(Enum(PrioriteColis,name="priorite_colis"),
                                                   default=PrioriteColis.NORMAL,
                                                   index=True,)

    ville_destination:Mapped[str] = mapped_column(String(100),index=True)
    created_at:Mapped[DateTime] = mapped_column(DateTime(timezone=True),server_default=func.now()
                                                )
    livreur_id:Mapped[int | None] = mapped_column(ForeignKey("livreurs.id",ondelete="SET NULL")
                                                  )
    client_expediteur_id:Mapped[int] = mapped_column(ForeignKey("clients_expediteurs.id"))
    destinataire_id:Mapped[int] = mapped_column(ForeignKey("destinataires.id"))
    zone_id:Mapped[int] = mapped_column(ForeignKey("zones.id"))

    livreur:Mapped[Livreur | None] = relationship(back_populates="colis")
    client_expediteur:Mapped[ClientExpediteur] = relationship(back_populates="colis")
    destinataire:Mapped[Destinataire] = relationship(back_populates="colis")
    zone:Mapped[Zone] = relationship(back_populates="colis")
    historique:Mapped[list[HistoriqueStatut]] = relationship(
        back_populates="colis",
        cascade="all, delete-orphan",
        order_by="HistoriqueStatut.timestamp",
    )
