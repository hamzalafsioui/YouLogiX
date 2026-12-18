from app.colis.enums import StatutColis

ALLOWED_TRANSITIONS: dict[StatutColis, frozenset[StatutColis]] = {
    StatutColis.CREE: frozenset({StatutColis.COLLECTE}),
    StatutColis.COLLECTE: frozenset({StatutColis.EN_STOCK}),
    StatutColis.EN_STOCK: frozenset({StatutColis.EN_TRANSIT}),
    StatutColis.EN_TRANSIT: frozenset({StatutColis.LIVRE}),
    StatutColis.LIVRE: frozenset(),
}


def is_transition_allowed(current: StatutColis, target: StatutColis) -> bool:
    return target in ALLOWED_TRANSITIONS[current]


def describe_next_statuts(current: StatutColis) -> str:
    nxt = ALLOWED_TRANSITIONS[current]
    return ", ".join(sorted(s.value for s in nxt)) if nxt else "none (final status)"
