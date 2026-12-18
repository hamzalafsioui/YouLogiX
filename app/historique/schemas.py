from datetime import datetime

from pydantic import BaseModel

from app.colis.enums import StatutColis


class HistoriqueOut(BaseModel):
    id: int
    colis_id: int
    ancien_statut: StatutColis | None
    nouveau_statut: StatutColis
    timestamp: datetime
    livreur_id: int | None
