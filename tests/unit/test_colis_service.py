from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.auth.enums import RoleUtilisateur
from app.colis.enums import PrioriteColis, StatutColis
from app.colis.filters import ColisFilters
from app.colis.models import Colis
from app.colis.schemas import ColisCreate, ColisUpdate
from app.colis.service import ColisService
from app.core.exceptions import (
    BusinessRuleException,
    ForbiddenException,
    InvalidStatusTransitionException,
    NotFoundException,
)
from app.core.pagination import PaginationParams, SortOrder
from app.historique.models import HistoriqueStatut


def _make_service() -> tuple[ColisService, dict[str, MagicMock]]:
    repos = {
        "colis": MagicMock(),
        "historique": MagicMock(),
        "client": MagicMock(),
        "destinataire": MagicMock(),
        "zone": MagicMock(),
        "livreur": MagicMock(),
    }
    service = ColisService(
        repository=repos["colis"],
        historique_repository=repos["historique"],
        client_repository=repos["client"],
        destinataire_repository=repos["destinataire"],
        zone_repository=repos["zone"],
        livreur_repository=repos["livreur"],
    )
    return service, repos


def _colis_payload(client_id: int = 1) -> ColisCreate:
    return ColisCreate(
        description="Laptop Dell",
        poids=Decimal("2.50"),
        priorite=PrioriteColis.NORMAL,
        ville_destination="Rabat",
        client_expediteur_id=client_id,
        destinataire_id=2,
        zone_id=3,
    )


def test_create_colis_records_initial_history_and_commits_once() -> None:
    service, repos = _make_service()
    repos["client"].get.return_value = SimpleNamespace(id=1)
    repos["destinataire"].get.return_value = SimpleNamespace(id=2)
    repos["zone"].get.return_value = SimpleNamespace(id=3)

    def _add_colis(colis_obj: Colis) -> Colis:
        colis_obj.id = 99
        return colis_obj

    repos["colis"].add.side_effect = _add_colis

    created = service.create(_colis_payload())

    assert created.id == 99
    assert created.status == StatutColis.CREE
    repos["historique"].add.assert_called_once()
    hist_arg: HistoriqueStatut = repos["historique"].add.call_args.args[0]
    assert hist_arg.colis_id == 99
    assert hist_arg.ancien_statut is None
    assert hist_arg.nouveau_statut == StatutColis.CREE
    assert hist_arg.livreur_id is None
    repos["colis"].commit.assert_called_once()


def test_create_colis_validates_foreign_entities_and_client_ownership() -> None:
    service, repos = _make_service()
    client_user = SimpleNamespace(
        role=RoleUtilisateur.CLIENT_EXPEDITEUR, client_expediteur_id=10
    )

    with pytest.raises(ForbiddenException):
        service.create(_colis_payload(client_id=99), current_user=client_user)

    repos["client"].get.return_value = None
    with pytest.raises(NotFoundException):
        service.create(_colis_payload(client_id=10), current_user=client_user)

    repos["client"].get.return_value = SimpleNamespace(id=10)
    repos["destinataire"].get.return_value = None
    with pytest.raises(NotFoundException):
        service.create(_colis_payload(client_id=10), current_user=client_user)

    repos["destinataire"].get.return_value = SimpleNamespace(id=2)
    repos["zone"].get.return_value = None
    with pytest.raises(NotFoundException):
        service.create(_colis_payload(client_id=10), current_user=client_user)


def test_assign_livreur_checks_existence_status_and_zone() -> None:
    service, repos = _make_service()

    repos["livreur"].get.return_value = None
    with pytest.raises(NotFoundException):
        service.assign(1, 5)

    repos["livreur"].get.return_value = SimpleNamespace(id=5, zone_assignee_id=2)
    repos["colis"].get_for_update.return_value = SimpleNamespace(
        id=1, status=StatutColis.LIVRE, zone_id=2, livreur_id=None
    )
    with pytest.raises(BusinessRuleException):
        service.assign(1, 5)

    repos["colis"].get_for_update.return_value = SimpleNamespace(
        id=1, status=StatutColis.CREE, zone_id=99, livreur_id=None
    )
    with pytest.raises(BusinessRuleException):
        service.assign(1, 5)

    colis_same = SimpleNamespace(
        id=1, status=StatutColis.CREE, zone_id=2, livreur_id=5
    )
    repos["colis"].get_for_update.return_value = colis_same
    assert service.assign(1, 5) is colis_same
    repos["colis"].update.assert_not_called()

    colis_ok = SimpleNamespace(
        id=1, status=StatutColis.CREE, zone_id=2, livreur_id=None
    )
    repos["colis"].get_for_update.return_value = colis_ok
    service.assign(1, 5)
    repos["colis"].update.assert_called_once_with(colis_ok, {"livreur_id": 5})
    repos["colis"].commit.assert_called_once()


def test_change_status_records_history_and_enforces_rules() -> None:
    service, repos = _make_service()

    repos["colis"].get_for_update.return_value = SimpleNamespace(
        id=1, status=StatutColis.CREE, livreur_id=None
    )
    with pytest.raises(BusinessRuleException):
        service.change_status(1, StatutColis.COLLECTE)

    repos["colis"].get_for_update.return_value = SimpleNamespace(
        id=1, status=StatutColis.CREE, livreur_id=7
    )
    with pytest.raises(InvalidStatusTransitionException):
        service.change_status(1, StatutColis.EN_TRANSIT)

    colis = SimpleNamespace(id=1, status=StatutColis.CREE, livreur_id=7)
    repos["colis"].get_for_update.return_value = colis
    service.change_status(1, StatutColis.COLLECTE)

    repos["colis"].update.assert_called_once_with(colis, {"status": StatutColis.COLLECTE})
    hist_arg: HistoriqueStatut = repos["historique"].add.call_args.args[0]
    assert hist_arg.ancien_statut == StatutColis.CREE
    assert hist_arg.nouveau_statut == StatutColis.COLLECTE
    assert hist_arg.livreur_id == 7
    repos["colis"].commit.assert_called_once()


def test_change_status_as_livreur_checks_ownership() -> None:
    service, repos = _make_service()
    livreur_user = SimpleNamespace(role=RoleUtilisateur.LIVREUR, livreur_id=7)

    with pytest.raises(ForbiddenException):
        service.change_status_as_livreur(
            8, 1, StatutColis.COLLECTE, current_user=livreur_user
        )

    repos["livreur"].get.return_value = SimpleNamespace(id=7)
    repos["colis"].get_for_update.return_value = SimpleNamespace(
        id=1, status=StatutColis.CREE, livreur_id=9
    )
    with pytest.raises(ForbiddenException):
        service.change_status_as_livreur(
            7, 1, StatutColis.COLLECTE, current_user=livreur_user
        )


def test_update_delete_get_list_and_public_status() -> None:
    service, repos = _make_service()

    # Update delivered -> 422
    repos["colis"].get_for_update.return_value = SimpleNamespace(
        id=1, status=StatutColis.LIVRE, zone_id=1, livreur_id=5
    )
    with pytest.raises(BusinessRuleException):
        service.update(1, ColisUpdate(description="New description"))

    # Zone change after CREE -> 422
    repos["colis"].get_for_update.return_value = SimpleNamespace(
        id=1, status=StatutColis.COLLECTE, zone_id=1, livreur_id=5
    )
    with pytest.raises(BusinessRuleException):
        service.update(1, ColisUpdate(zone_id=2))

    # Zone change during CREE unassigns livreur
    colis = SimpleNamespace(id=1, status=StatutColis.CREE, zone_id=1, livreur_id=5)
    repos["colis"].get_for_update.return_value = colis
    repos["zone"].get.return_value = SimpleNamespace(id=2)
    service.update(1, ColisUpdate(zone_id=2))
    repos["colis"].update.assert_called_with(colis, {"zone_id": 2, "livreur_id": None})

    # Delete en_transit -> 422; delete cree -> commits
    repos["colis"].get_for_update.return_value = SimpleNamespace(
        id=1, status=StatutColis.EN_TRANSIT
    )
    with pytest.raises(BusinessRuleException):
        service.delete(1)

    colis_del = SimpleNamespace(id=1, status=StatutColis.CREE)
    repos["colis"].get_for_update.return_value = colis_del
    service.delete(1)
    repos["colis"].delete.assert_called_once_with(colis_del)

    # Get & list client scoping
    repos["colis"].get.return_value = SimpleNamespace(id=1, client_expediteur_id=10)
    other_client = SimpleNamespace(
        role=RoleUtilisateur.CLIENT_EXPEDITEUR, client_expediteur_id=99
    )
    with pytest.raises(ForbiddenException):
        service.get(1, current_user=other_client)
    with pytest.raises(ForbiddenException):
        service.list_colis(
            ColisFilters(client_expediteur_id=10),
            PaginationParams(page=1, size=10),
            "created_at",
            SortOrder.DESC,
            current_user=other_client,
        )

    # Public status
    now = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)
    repos["colis"].get_public_status.return_value = None
    with pytest.raises(NotFoundException):
        service.get_public_status(1)
    repos["colis"].get_public_status.return_value = (StatutColis.CREE, now, "Rabat")
    assert service.get_public_status(1) == (StatutColis.CREE, now, "Rabat")
