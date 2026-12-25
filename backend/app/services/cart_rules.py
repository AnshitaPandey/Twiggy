"""Pure quantity rules for the cart."""
from app.core.errors import AppError

MAX_QUANTITY = 20


def new_quantity(current: int, quantity: int, mode: str) -> int:
    """'add' increases the quantity; 'set' replaces it, and 0 removes the dish."""
    if mode not in {"add", "set"}:
        raise AppError("INVALID_MODE", "mode must be 'add' or 'set'.", 422)
    if quantity < 0 or (mode == "add" and quantity == 0):
        raise AppError("INVALID_QUANTITY", "Quantity must be at least 1.", 422)
    result = current + quantity if mode == "add" else quantity
    if result > MAX_QUANTITY:
        raise AppError("QUANTITY_LIMIT", f"At most {MAX_QUANTITY} of one dish.", 422)
    return result