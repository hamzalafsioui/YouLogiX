import dataclasses
import logging
from collections.abc import Sequence
from datetime import datetime

from app.auth.enums import RoleUtilisateur
from app.auth.models import Utilisateur
from app.clients.repository import ClientRepository
from app.colis.enums import StatutColis
from app.colis.filters import ColisFilters
from app.colis.models import Colis
from app.colis.repository import ColisRepository
from app.colis.rules import describe_next_statuts, is_transition_allowed
from app.colis.schemas import ColisCreate, ColisUpdate
from app.core.exceptions import (
    BusinessRuleException,
    ForbiddenException,
    InvalidStatusTransitionException,
    NotFoundException,
)
from app.core.pagination import PaginationParams, SortOrder
from app.destinataires.repository import DestinataireRepository
from app.historique.models import HistoriqueStatut
from app.historique.repository import HistoriqueRepository
from app.livreurs.repository import LivreurRepository
from app.zones.repository import ZoneRepository

logger = logging.getLogger(__name__)


class ColisService:
    def __init__(
        self,
        repository: ColisRepository,
        historique_repository: HistoriqueRepository,
        client_repository: ClientRepository,
        destinataire_repository: DestinataireRepository,
        zone_repository: ZoneRepository,
        livreur_repository: LivreurRepository,
    ) -> None:
        self.repository = repository
        self.historique_repository = historique_repository
        self.client_repository = client_repository
        self.destinataire_repository = destinataire_repository
        self.zone_repository = zone_repository
        self.livreur_repository = livreur_repository

    # ---------- create / read ----------

    def create(
        self, data: ColisCreate, current_user: Utilisateur | None = None
    ) -> Colis:
        if (
            current_user is not None
            and current_user.role == RoleUtilisateur.CLIENT_EXPEDITEUR
            and data.client_expediteur_id != current_user.client_expediteur_id
        ):
            raise ForbiddenException(
                "You can only create colis for your own client account"
            )

        self._ensure_client_exists(data.client_expediteur_id)
        self._ensure_destinataire_exists(data.destinataire_id)
        self._ensure_zone_exists(data.zone_id)

        colis = self.repository.add(Colis(**data.model_dump(), status=StatutColis.CREE))
        self.historique_repository.add(
            HistoriqueStatut(
                colis_id=colis.id,
                ancien_statut=None,
                nouveau_statut=StatutColis.CREE,
                livreur_id=None,
            )
        )
        self.repository.commit()  # colis + history: ONE transaction
        logger.info(
            "Colis created id=%s client=%s destinataire=%s zone=%s",
            colis.id,
            colis.client_expediteur_id,
            colis.destinataire_id,
            colis.zone_id,
        )
        return colis

    def get(
        self, colis_id: int, current_user: Utilisateur | None = None
    ) -> Colis:
        colis = self.repository.get(colis_id)
        if colis is None:
            raise NotFoundException(f"Colis {colis_id} not found")
        if (
            current_user is not None
            and current_user.role == RoleUtilisateur.CLIENT_EXPEDITEUR
            and colis.client_expediteur_id != current_user.client_expediteur_id
        ):
            raise ForbiddenException("You cannot access another client's colis")
        return colis

    def get_public_status(self, colis_id: int) -> tuple[StatutColis, datetime, str]:
        result = self.repository.get_public_status(colis_id)
        if result is None:
            raise NotFoundException(f"Colis {colis_id} not found")
        return result

    def list_colis(
        self,
        filters: ColisFilters,
        params: PaginationParams,
        sort_by: str,
        order: SortOrder,
        current_user: Utilisateur | None = None,
    ) -> tuple[Sequence[Colis], int]:
        if (
            current_user is not None
            and current_user.role == RoleUtilisateur.CLIENT_EXPEDITEUR
        ):
            if (
                filters.client_expediteur_id is not None
                and filters.client_expediteur_id != current_user.client_expediteur_id
            ):
                raise ForbiddenException("You cannot view another client's colis")
            filters = dataclasses.replace(
                filters, client_expediteur_id=current_user.client_expediteur_id
            )
        return self.repository.get_page(
            filters=filters,
            offset=params.offset,
            limit=params.size,
            sort_by=sort_by,
            order=order,
        )

    def list_for_livreur(
        self,
        livreur_id: int,
        filters: ColisFilters,
        params: PaginationParams,
        sort_by: str,
        order: SortOrder,
        current_user: Utilisateur | None = None,
    ) -> tuple[Sequence[Colis], int]:
        if (
            current_user is not None
            and current_user.role == RoleUtilisateur.LIVREUR
            and current_user.livreur_id != livreur_id
        ):
            raise ForbiddenException("You can only view your own assigned colis")
        self._ensure_livreur_exists(livreur_id)
        scoped = dataclasses.replace(filters, livreur_id=livreur_id)
        return self.list_colis(scoped, params, sort_by, order)

    # ---------- update / delete ----------

    def update(self, colis_id: int, data: ColisUpdate) -> Colis:
        colis = self._get_for_update(colis_id)
        if colis.status == StatutColis.LIVRE:
            raise BusinessRuleException("A delivered colis cannot be modified")

        changes = data.model_dump(exclude_unset=True)
        if "destinataire_id" in changes:
            self._ensure_destinataire_exists(changes["destinataire_id"])
        if "zone_id" in changes and changes["zone_id"] != colis.zone_id:
            if colis.status != StatutColis.CREE:
                raise BusinessRuleException(
                    "Zone can only be modified while the colis status is 'cree'"
                )
            self._ensure_zone_exists(changes["zone_id"])
            if colis.livreur_id is not None:
                # the livreur belongs to the old zone: the assignment is released
                changes["livreur_id"] = None
                logger.info(
                    "Colis %s: unassigned livreur %s due to zone change",
                    colis.id,
                    colis.livreur_id,
                )

        self.repository.update(colis, changes)
        self.repository.commit()
        logger.info("Colis updated id=%s fields=%s", colis.id, list(changes))
        return colis

    def delete(self, colis_id: int) -> None:
        colis = self._get_for_update(colis_id)
        if colis.status == StatutColis.EN_TRANSIT:
            raise BusinessRuleException("A colis in transit cannot be deleted")
        status_value = colis.status.value
        self.repository.delete(colis)
        self.repository.commit()
        logger.info("Colis deleted id=%s status=%s", colis_id, status_value)

    # ---------- assignment ----------

    def assign(self, colis_id: int, livreur_id: int) -> Colis:
        livreur = self.livreur_repository.get(livreur_id)
        if livreur is None:
            raise NotFoundException(f"Livreur {livreur_id} not found")
        colis = self._get_for_update(colis_id)
        if colis.status == StatutColis.LIVRE:
            raise BusinessRuleException("A delivered colis cannot be reassigned")
        if livreur.zone_assignee_id != colis.zone_id:
            raise BusinessRuleException(
                f"Livreur {livreur_id} is not assigned to colis zone {colis.zone_id}"
            )
        if colis.livreur_id == livreur_id:
            return colis  # idempotent

        previous = colis.livreur_id
        self.repository.update(colis, {"livreur_id": livreur_id})
        self.repository.commit()
        logger.info(
            "Colis %s assigned to livreur %s (previous=%s)",
            colis.id,
            livreur_id,
            previous,
        )
        return colis

    # ---------- status ----------

    def change_status(self, colis_id: int, nouveau_statut: StatutColis) -> Colis:
        colis = self._get_for_update(colis_id)
        return self._apply_transition(colis, nouveau_statut)

    def change_status_as_livreur(
        self,
        livreur_id: int,
        colis_id: int,
        nouveau_statut: StatutColis,
        current_user: Utilisateur | None = None,
    ) -> Colis:
        if (
            current_user is not None
            and current_user.role == RoleUtilisateur.LIVREUR
            and current_user.livreur_id != livreur_id
        ):
            raise ForbiddenException("You can only update your own assigned colis")
        self._ensure_livreur_exists(livreur_id)
        colis = self._get_for_update(colis_id)
        if colis.livreur_id != livreur_id:
            raise ForbiddenException(
                f"Colis {colis_id} is not assigned to livreur {livreur_id}"
            )
        return self._apply_transition(colis, nouveau_statut)

    def _apply_transition(self, colis: Colis, nouveau_statut: StatutColis) -> Colis:
        if colis.livreur_id is None:
            raise BusinessRuleException(
                "Colis must be assigned to a livreur before changing status"
            )
        ancien_statut = colis.status
        if not is_transition_allowed(ancien_statut, nouveau_statut):
            raise InvalidStatusTransitionException(
                f"Forbidden transition: {ancien_statut.value} -> {nouveau_statut.value}. "
                f"Allowed next status: {describe_next_statuts(ancien_statut)}"
            )

        self.repository.update(colis, {"status": nouveau_statut})
        self.historique_repository.add(
            HistoriqueStatut(
                colis_id=colis.id,
                ancien_statut=ancien_statut,
                nouveau_statut=nouveau_statut,
                livreur_id=colis.livreur_id,
            )
        )
        self.repository.commit()  # status + history: ONE transaction
        logger.info(
            "Colis %s status changed %s -> %s (livreur=%s)",
            colis.id,
            ancien_statut.value,
            nouveau_statut.value,
            colis.livreur_id,
        )
        return colis

    # ---------- helpers ----------

    def _get_for_update(self, colis_id: int) -> Colis:
        colis = self.repository.get_for_update(colis_id)
        if colis is None:
            raise NotFoundException(f"Colis {colis_id} not found")
        return colis

    def _ensure_client_exists(self, client_id: int) -> None:
        if self.client_repository.get(client_id) is None:
            raise NotFoundException(f"Client expediteur {client_id} not found")

    def _ensure_destinataire_exists(self, destinataire_id: int) -> None:
        if self.destinataire_repository.get(destinataire_id) is None:
            raise NotFoundException(f"Destinataire {destinataire_id} not found")

    def _ensure_zone_exists(self, zone_id: int) -> None:
        if self.zone_repository.get(zone_id) is None:
            raise NotFoundException(f"Zone {zone_id} not found")

    def _ensure_livreur_exists(self, livreur_id: int) -> None:
        if self.livreur_repository.get(livreur_id) is None:
            raise NotFoundException(f"Livreur {livreur_id} not found")
