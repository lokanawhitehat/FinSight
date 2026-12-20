from datetime import date, timedelta
from numbers import Integral
from pathlib import Path

import numpy as np
import pandas as pd

from .data_processing import (
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
    TRANSACTION_COLUMNS,
    validate_transactions,
)

DEFAULT_TRANSACTION_COUNT = 1_200
DEFAULT_RANDOM_SEED = 2_025
_USERS = ("user_001", "user_002", "user_003")
_SALARY_CENTS = {
    "user_001": 425_000,
    "user_002": 550_000,
    "user_003": 625_000,
}
_FIXED_MONTHLY_EXPENSES = {
    "Housing": {"user_001": 130_000, "user_002": 150_000, "user_003": 175_000},
    "Utilities": {"user_001": 12_000, "user_002": 15_000, "user_003": 18_000},
    "Insurance": {"user_001": 14_000, "user_002": 17_000, "user_003": 20_000},
}
_INCOME_RANGES = {
    "Freelance Income": (15_000, 180_000),
    "Investments": (1_500, 60_000),
    "Rental Income": (45_000, 180_000),
    "Other Income": (2_500, 40_000),
}
_EXPENSE_RANGES = {
    "Housing": (2_500, 50_000),
    "Groceries": (1_000, 16_000),
    "Transportation": (200, 10_000),
    "Utilities": (4_000, 30_000),
    "Healthcare": (500, 30_000),
    "Education": (1_000, 40_000),
    "Entertainment": (300, 8_000),
    "Shopping": (500, 25_000),
    "Dining": (300, 8_500),
    "Insurance": (2_000, 40_000),
    "Travel": (5_000, 160_000),
}
_INCOME_WEIGHTS = (0.45, 0.18, 0.20, 0.17)
_VARIABLE_EXPENSE_CATEGORIES = tuple(
    category
    for category in EXPENSE_CATEGORIES
    if category not in _FIXED_MONTHLY_EXPENSES
)
_VARIABLE_EXPENSE_WEIGHTS = {
    "Housing": 0.04,
    "Groceries": 0.28,
    "Transportation": 0.14,
    "Healthcare": 0.07,
    "Education": 0.04,
    "Entertainment": 0.10,
    "Shopping": 0.13,
    "Dining": 0.19,
    "Travel": 0.01,
}
_expense_weights = np.array(
    [_VARIABLE_EXPENSE_WEIGHTS[category] for category in _VARIABLE_EXPENSE_CATEGORIES],
    dtype=np.float64,
)
_expense_weights /= _expense_weights.sum()
_expense_weights[-1] = 1.0 - _expense_weights[:-1].sum()
_EXPENSE_WEIGHTS = tuple(float(weight) for weight in _expense_weights)
_SUBCATEGORIES = {
    "Salary": ("Monthly payroll",),
    "Freelance Income": ("Consulting", "Design work", "Contract project"),
    "Investments": ("Dividend", "Interest", "Capital gains"),
    "Rental Income": ("Rent received", "Property income"),
    "Other Income": ("Gift", "Reimbursement", "Cashback"),
    "Housing": ("Rent", "Mortgage", "Home maintenance"),
    "Groceries": ("Supermarket", "Farmers market"),
    "Transportation": ("Fuel", "Public transit", "Rideshare"),
    "Utilities": ("Electricity", "Internet", "Water"),
    "Healthcare": ("Pharmacy", "Doctor", "Dental"),
    "Education": ("Tuition", "Books", "Online course"),
    "Entertainment": ("Streaming", "Events", "Hobbies"),
    "Shopping": ("Clothing", "Electronics", "Household"),
    "Dining": ("Restaurant", "Coffee", "Takeout"),
    "Insurance": ("Health", "Auto", "Home"),
    "Travel": ("Flights", "Hotels", "Local transit"),
}
_DESCRIPTIONS = {
    "Salary": "Payroll deposit",
    "Freelance Income": "Freelance project payment",
    "Investments": "Investment income",
    "Rental Income": "Rental payment received",
    "Other Income": "Other income received",
    "Housing": "Housing expense",
    "Groceries": "Grocery purchase",
    "Transportation": "Transportation expense",
    "Utilities": "Utility bill",
    "Healthcare": "Healthcare expense",
    "Education": "Education expense",
    "Entertainment": "Entertainment purchase",
    "Shopping": "Shopping purchase",
    "Dining": "Dining purchase",
    "Insurance": "Insurance premium",
    "Travel": "Travel expense",
}
_PAYMENT_METHODS = (
    "Credit Card",
    "Debit Card",
    "Bank Transfer",
    "Cash",
    "Digital Wallet",
)
_INCOME_STATUSES = ("completed", "pending", "reversed")
_EXPENSE_STATUSES = ("completed", "pending", "reversed")


def _random_date(rng: np.random.Generator) -> date:
    return date(2025, 1, 1) + timedelta(days=int(rng.integers(0, 365)))


def _make_transaction(
    transaction_number: int,
    user_id: str,
    transaction_date: date,
    category: str,
    rng: np.random.Generator,
    salary_base_cents: int | None = None,
    fixed_expense_base_cents: int | None = None,
) -> dict[str, object]:
    transaction_type = "income" if category in INCOME_CATEGORIES else "expense"
    if category == "Salary" and salary_base_cents is not None:
        amount_cents = salary_base_cents + int(rng.integers(-5_000, 5_001))
    elif fixed_expense_base_cents is not None:
        variance_cents = max(250, fixed_expense_base_cents // 20)
        amount_cents = fixed_expense_base_cents + int(
            rng.integers(-variance_cents, variance_cents + 1)
        )
    else:
        low, high = (
            _INCOME_RANGES[category]
            if transaction_type == "income"
            else _EXPENSE_RANGES[category]
        )
        amount_cents = int(rng.integers(low, high + 1))

    subcategory = str(rng.choice(_SUBCATEGORIES[category]))
    status_choices = (
        _INCOME_STATUSES
        if transaction_type == "income"
        else _EXPENSE_STATUSES
    )
    status = str(rng.choice(status_choices, p=(0.96, 0.025, 0.015)))
    return {
        "transaction_id": f"txn-{transaction_number:06d}",
        "user_id": user_id,
        "transaction_date": transaction_date.isoformat(),
        "transaction_type": transaction_type,
        "category": category,
        "subcategory": subcategory,
        "description": f"{_DESCRIPTIONS[category]} - {subcategory}",
        "amount_cents": amount_cents,
        "payment_method": str(rng.choice(_PAYMENT_METHODS)),
        "currency": "USD",
        "transaction_status": status,
    }


def generate_synthetic_transactions(
    transaction_count: int = DEFAULT_TRANSACTION_COUNT,
    seed: int = DEFAULT_RANDOM_SEED,
) -> pd.DataFrame:
    if (
        isinstance(transaction_count, bool)
        or not isinstance(transaction_count, Integral)
        or transaction_count < 1_000
    ):
        raise ValueError("transaction_count must be at least 1,000")
    if isinstance(seed, bool) or not isinstance(seed, Integral):
        raise ValueError("seed must be an integer")
    transaction_count = int(transaction_count)
    seed = int(seed)

    rng = np.random.default_rng(seed)
    rows: list[dict[str, object]] = []
    transaction_number = 1

    for user_id in _USERS:
        for month in range(1, 13):
            transaction_date = date(2025, month, 25)
            rows.append(
                _make_transaction(
                    transaction_number,
                    user_id,
                    transaction_date,
                    "Salary",
                    rng,
                    _SALARY_CENTS[user_id],
                )
            )
            transaction_number += 1
            for category, user_amounts in _FIXED_MONTHLY_EXPENSES.items():
                rows.append(
                    _make_transaction(
                        transaction_number,
                        user_id,
                        transaction_date,
                        category,
                        rng,
                        fixed_expense_base_cents=user_amounts[user_id],
                    )
                )
                transaction_number += 1

    income_target = max(
        len(_USERS) * 12 + len(INCOME_CATEGORIES) - 1,
        round(transaction_count * 0.095),
    )
    other_income_categories = INCOME_CATEGORIES[1:]
    for category in other_income_categories:
        rows.append(
            _make_transaction(
                transaction_number,
                str(rng.choice(_USERS)),
                _random_date(rng),
                category,
                rng,
            )
        )
        transaction_number += 1

    random_income_count = income_target - len(_USERS) * 12
    for _ in range(random_income_count - len(other_income_categories)):
        category = str(rng.choice(other_income_categories, p=_INCOME_WEIGHTS))
        rows.append(
            _make_transaction(
                transaction_number,
                str(rng.choice(_USERS)),
                _random_date(rng),
                category,
                rng,
            )
        )
        transaction_number += 1

    expense_count = transaction_count - income_target
    expense_coverage_categories = _VARIABLE_EXPENSE_CATEGORIES
    for category in expense_coverage_categories:
        rows.append(
            _make_transaction(
                transaction_number,
                str(rng.choice(_USERS)),
                _random_date(rng),
                category,
                rng,
            )
        )
        transaction_number += 1

    fixed_expense_count = len(_USERS) * 12 * len(_FIXED_MONTHLY_EXPENSES)
    remaining_variable_expenses = (
        expense_count - fixed_expense_count - len(expense_coverage_categories)
    )
    for _ in range(remaining_variable_expenses):
        category = str(
            rng.choice(_VARIABLE_EXPENSE_CATEGORIES, p=_EXPENSE_WEIGHTS)
        )
        rows.append(
            _make_transaction(
                transaction_number,
                str(rng.choice(_USERS)),
                _random_date(rng),
                category,
                rng,
            )
        )
        transaction_number += 1

    transactions = pd.DataFrame(rows, columns=TRANSACTION_COLUMNS)
    transactions = transactions.sort_values(
        ["transaction_date", "transaction_id"], ignore_index=True
    )
    validate_transactions(transactions)
    return transactions


def save_synthetic_transactions(
    output_path: str | Path,
    transaction_count: int = DEFAULT_TRANSACTION_COUNT,
    seed: int = DEFAULT_RANDOM_SEED,
) -> pd.DataFrame:
    transactions = generate_synthetic_transactions(transaction_count, seed)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    transactions.to_csv(destination, index=False)
    return transactions


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[3]
    output_file = project_root / "data" / "sample" / "transactions.csv"
    saved = save_synthetic_transactions(output_file)
    print(f"Saved {len(saved)} synthetic transactions to {output_file}")
