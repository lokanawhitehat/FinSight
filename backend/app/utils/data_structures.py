from collections.abc import Iterable


def aggregate_cents_by_key(items: Iterable[tuple[str, int]]) -> dict[str, int]:
    totals: dict[str, int] = {}
    for key, amount_cents in items:
        totals[key] = totals.get(key, 0) + int(amount_cents)
    return totals
