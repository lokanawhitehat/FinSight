from decimal import Decimal, ROUND_HALF_UP

PERCENT_QUANTUM = Decimal("0.01")


def calculate_net_cash_flow(income_cents: int, expense_cents: int) -> int:
    return income_cents - expense_cents


def calculate_savings_rate(
    income_cents: int,
    expense_cents: int,
) -> Decimal | None:
    if income_cents == 0:
        return None

    rate = Decimal(income_cents - expense_cents) * 100 / Decimal(income_cents)
    return rate.quantize(PERCENT_QUANTUM, rounding=ROUND_HALF_UP)


def calculate_percentage_change(
    previous_value: int,
    current_value: int,
) -> Decimal | None:
    if previous_value == 0:
        return None

    change = (
        Decimal(current_value - previous_value)
        * 100
        / Decimal(abs(previous_value))
    )
    return change.quantize(PERCENT_QUANTUM, rounding=ROUND_HALF_UP)
