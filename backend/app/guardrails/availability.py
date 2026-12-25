from datetime import datetime, time, timedelta, timezone
from typing import Optional

IST = timezone(timedelta(hours=5, minutes=30))


def within_hours(open_hours: Optional[str], now: time) -> bool:
    """open_hours looks like '10:00-23:00' or '18:00-02:00' (past midnight)."""
    if not open_hours:
        return False
    try:
        start, end = (time.fromisoformat(part.strip()) for part in open_hours.split("-"))
    except ValueError:
        return False
    if start <= end:
        return start <= now < end
    return now >= start or now < end


def accepting_orders(
    is_open: bool,
    open_hours: Optional[str],
    enforce_hours: bool,
    now: Optional[datetime] = None,
) -> bool:
    if not is_open:
        return False
    if not enforce_hours:
        return True
    current = (now or datetime.now(IST)).astimezone(IST)
    return within_hours(open_hours, current.time())