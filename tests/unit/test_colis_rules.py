import pytest

from app.colis.enums import StatutColis
from app.colis.rules import describe_next_statuts, is_transition_allowed

LIFECYCLE = list(StatutColis)


def test_each_step_forward_is_allowed() -> None:
    for current, target in zip(LIFECYCLE, LIFECYCLE[1:]):
        assert is_transition_allowed(current, target)


@pytest.mark.parametrize("current", LIFECYCLE)
def test_same_status_is_refused(current: StatutColis) -> None:
    assert not is_transition_allowed(current, current)


def test_skipping_a_step_is_refused() -> None:
    assert not is_transition_allowed(StatutColis.CREE, StatutColis.EN_STOCK)


def test_going_backwards_is_refused() -> None:
    assert not is_transition_allowed(StatutColis.EN_TRANSIT, StatutColis.COLLECTE)


def test_delivered_is_final() -> None:
    assert all(not is_transition_allowed(StatutColis.LIVRE, s) for s in LIFECYCLE)
    assert describe_next_statuts(StatutColis.LIVRE) == "none (final status)"


def test_describe_next_statuts_returns_next_step() -> None:
    assert describe_next_statuts(StatutColis.CREE) == "collect"
