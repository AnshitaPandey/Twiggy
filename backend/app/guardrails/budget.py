from typing import Optional

HIGH_VALUE_LIMIT = 2000


def budget_warnings(total: int, default_budget: Optional[int]) -> list[str]:
    """Warnings only. Placing an order above the high-value limit needs a second yes."""
    warnings: list[str] = []
    if default_budget is not None and total > default_budget:
        warnings.append(f"BUDGET_EXCEEDED: total ₹{total} is above your budget of ₹{default_budget}.")
    if total > HIGH_VALUE_LIMIT:
        warnings.append(
            f"HIGH_VALUE: total ₹{total} is above ₹{HIGH_VALUE_LIMIT} and needs extra confirmation."
        )
    return warnings