from dataclasses import dataclass

from app.colis.enums import PrioriteColis, StatutColis


@dataclass(frozen=True)
class ColisFilters:
    statut: StatutColis | None = None
    priorite: PrioriteColis | None = None
    zone_id: int | None = None
    ville: str | None = None
    livreur_id: int | None = None
    client_expediteur_id: int | None = None
    destinataire_id: int | None = None
    q: str | None = None
