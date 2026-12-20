from collections.abc import Mapping
from numbers import Integral

from .data_processing import EXPENSE_CATEGORIES


def validate_budget_mapping(budgets: Mapping[str, int]) -> dict[str, int]:
    if not isinstance(budgets, Mapping):
        raise TypeError("budgets must be a mapping of category to integer cents")

    canonical_categories = {
        category.casefold(): category for category in EXPENSE_CATEGORIES
    }
    validated: dict[str, int] = {}
    for category, amount_cents in budgets.items():
        if not isinstance(category, str):
            raise ValueError("budget categories must be strings")
        canonical_category = canonical_categories.get(category.strip().casefold())
        if canonical_category is None:
            raise ValueError(f"unsupported expense category: {category!r}")
        if isinstance(amount_cents, bool) or not isinstance(amount_cents, Integral):
            raise ValueError(f"budget for {category!r} must be integer cents")
        if amount_cents < 0:
            raise ValueError(f"budget for {category!r} cannot be negative")
        validated[canonical_category] = int(amount_cents)
    return validated
