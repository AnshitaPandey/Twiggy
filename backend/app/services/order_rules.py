"""Order lifecycle. Status is worked out from the time since the order was placed."""
from datetime import datetime, timedelta

STATUS_FLOW = ("PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED")
CANCELLABLE = ("PLACED", "ACCEPTED")


def pending_transitions(
    status: str, placed_at: datetime, now: datetime, step_seconds: int
) -> list[tuple[str, datetime]]:
    """Statuses reached since `status`, each with the time it happened. Never goes back."""
    if status not in STATUS_FLOW:  # CANCELLED is final
        return []
    elapsed = max(0.0, (now - placed_at).total_seconds())
    reached = min(int(elapsed // step_seconds), len(STATUS_FLOW) - 1)
    return [
        (STATUS_FLOW[i], placed_at + timedelta(seconds=i * step_seconds))
        for i in range(STATUS_FLOW.index(status) + 1, reached + 1)
    ]


def can_cancel(status: str) -> bool:
    return status in CANCELLABLE