"""Decisions made by code, not by the model. No third-party imports, so easy to test."""
import re
import unicodedata
from typing import Any, Optional

from app.core.catalog import normalize_allergens

_YES = {
    "yes", "y", "yes please", "yeah", "yep", "confirm", "confirmed", "yes confirm",
    "go ahead", "yes go ahead", "place it", "yes place it", "place order",
    "place the order", "yes place the order", "haan", "haan kar do",
    "haan ji", "ji haan", "kar do", "order kar do", "haan order kar do", "confirm karo",
}
_NO = {"no", "n", "nope", "no thanks", "dont", "don't", "stop", "not now", "nahi",
       "nahin", "mat karo", "rehne do", "nahi chahiye"}

_ALLERGEN_WORDS = (
    r"tree[ _-]?nuts?|groundnuts?|peanuts?|nuts?|dairy|milk|lactose|gluten|wheat|"
    r"soya?|eggs?|shellfish|shrimp|prawns?|"
    r"doodh|dudh|and[ae]|gehun|gehoon|gehu|mo?o?ng ?pha?li|mungfali|moongfali|kaju|badam|akhrot|pista|jhee?nga"
)

# Hindi food words, mapped to the English names the allergen list understands.
_HINDI = {
    "doodh": "dairy", "dudh": "dairy", "anda": "egg", "ande": "egg",
    "gehu": "gluten", "gehun": "gluten", "gehoon": "gluten",
    "kaju": "tree_nut", "badam": "tree_nut", "akhrot": "tree_nut", "pista": "tree_nut",
    "jhinga": "shellfish", "jheenga": "shellfish",
}
_DEVANAGARI = {
    "मूंगफली": "peanut", "दूध": "dairy", "अंडा": "egg", "अंडे": "egg", "गेहूं": "gluten",
    "काजू": "tree_nut", "बादाम": "tree_nut", "झींगा": "shellfish", "सोया": "soy",
}


def _plain(text: str) -> str:
    return " ".join(re.sub(r"[^\w' ]", " ", text.lower()).split())


def is_yes(text: str) -> bool:
    """Only a clear, whole-message yes counts. "yes but add one more" does not."""
    return _plain(text) in _YES


def is_no(text: str) -> bool:
    return _plain(text) in _NO


def mentioned_allergens(text: str) -> list[str]:
    """Allergies named in chat. Errs towards blocking too much rather than too little."""
    lowered = text.lower()
    if "allerg" in lowered or "alerji" in lowered:
        words = re.findall(rf"\b(?:{_ALLERGEN_WORDS})\b", lowered)
    else:
        words = []
        listed = rf"(?:{_ALLERGEN_WORDS})(?:\s*(?:,|and|or)\s*(?:{_ALLERGEN_WORDS}))*"
        for match in re.finditer(rf"\b(?:no|without|avoid)\s+({listed})\b", lowered):
            words += re.findall(rf"\b(?:{_ALLERGEN_WORDS})\b", match.group(1))
        words += re.findall(rf"\b({_ALLERGEN_WORDS})[ -]free\b", lowered)
        # Hinglish: "bina doodh", "peanut nahi chahiye", "kaju mat dalna", "anda ke bina"
        words += re.findall(rf"\bbina\s+({_ALLERGEN_WORDS})\b", lowered)
        words += re.findall(rf"\b({_ALLERGEN_WORDS})\s+(?:nahi|nahin|mat|ke bina)\b", lowered)
    found: set[str] = set()
    if any(cue in text for cue in ("एलर्जी", "बिना", "नहीं", "मत")):
        words += [english for hindi, english in _DEVANAGARI.items() if hindi in text]
    for word in words:
        if word.replace(" ", "").endswith(("phali", "phli", "fali")):
            word = "peanut"
        word = _HINDI.get(word, word)
        key = re.sub(r"[ _-]+", "_", word)
        if key.replace("_", "") == "treenuts" or key == "tree_nuts":
            key = "tree_nut"
        found.update(normalize_allergens([key]))
    return sorted(found)


def spending_limit(text: str) -> Optional[int]:
    """"under ₹300" gives 300; "within 30 minutes" gives nothing."""
    match = re.search(
        r"(?:under|below|less than|within|max(?:imum)?|budget(?: of| is)?)\s*"
        r"(?:₹|rs\.?|inr)?\s*(\d{2,5})(?!\d|\s*(?:min|mins|minutes|km))",
        text.lower(),
    ) or re.search(  # Hinglish: "300 ke andar", "250 rupaye se kam", "400 tak"
        r"(?<!\d)(\d{2,5})\s*(?:₹|rs\.?|rupees?|rupaye|rupay)?\s*"
        r"(?:ke andar|ke under|ke niche|ke neeche|se kam|tak)\b",
        text.lower(),
    )
    return int(match.group(1)) if match else None


def wants_vegetarian(text: str) -> bool:
    return bool(re.search(r"(?<!non[ -])\b(?:vegetarian|veg|shakahari)\b", text.lower()))


_CLEAR_REQUEST = re.compile(
    r"^\W*(?:please\s+|can you\s+)?(?:clear|empty)\s+(?:(?:the|my|whole|entire)\s+)*cart\b"
    r"(?:\s+(?:completely|fully|entirely|first|please))*"
    r"(?=\s*(?:$|[.,!;]|then\b|and\b))"
    r"[\s.,!;]*(?:(?:and|then)\b[\s,]*)*",
    re.IGNORECASE,
)


def split_clear_request(message: str) -> tuple[bool, str]:
    """"Clear the cart, then X" gives (True, "X"). "Clear the idli" is not a full clear."""
    match = _CLEAR_REQUEST.match(message)
    if not match:
        return False, message
    return True, message[match.end():].strip()


def may_clear_cart(message: str, previous_reply: str) -> bool:
    """Emptying the cart needs the user to ask, or to say yes to being asked."""
    if re.search(r"\b(clear|empty|start over|remove (all|everything)|replace|khali)\b", message.lower()):
        return True
    asked = "?" in previous_reply and re.search(r"\b(clear|empty|replace)\b", previous_reply.lower())
    return bool(asked) and is_yes(message)


def clean_schema(schema: Any) -> Any:
    """Shrink an MCP input schema: fewer tokens, and no constructs some models reject."""
    if isinstance(schema, list):
        return [clean_schema(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    if "anyOf" in schema:
        choices = [c for c in schema["anyOf"] if c.get("type") != "null"]
        if len(choices) == 1:
            schema = {**{k: v for k, v in schema.items() if k != "anyOf"}, **choices[0]}
    result: dict[str, Any] = {}
    for key, value in schema.items():
        if key == "properties":
            result[key] = {name: clean_schema(sub) for name, sub in value.items()}
        elif key not in {"title", "default"}:
            result[key] = clean_schema(value)
    return result


def _dish(d: dict) -> str:
    allergens = ",".join(d.get("allergens") or []) or "-"
    return (
        f"{d['id']}|{d['name']}|{d['veg_type']}|₹{d['price']}|spice {d['spice_level']}"
        f"|{d['eta_minutes']}min|{allergens}"
    )


def compact(tool: str, data: dict) -> str:
    """A short text view of a tool result, to stay inside free-tier token limits."""
    if tool == "search_restaurants":
        rows = data.get("restaurants", [])
        per_restaurant = 3 if len(rows) <= 8 else 1
        lines = [f"{data.get('city')}: {len(rows)} restaurants (dish|name|type|price|spice|eta|allergens)"]
        for r in rows:
            state = "" if r.get("accepting_orders", True) else ", CLOSED"
            if not r["top_dishes"]:
                state += ", no dishes safe for this user"
            lines.append(
                f"{r['id']} {r['name']} ({r['cuisine']}, {r['rating']}★, {r['eta_minutes']}min{state})"
            )
            lines += [f"  {_dish(d)}" for d in r["top_dishes"][:per_restaurant]]
        return "\n".join(lines)
    if tool == "get_menu":
        r = data["restaurant"]
        head = f"{r['id']} {r['name']}, open={r['accepting_orders']}, hidden unsafe={data['hidden_unsafe_count']}"
        return "\n".join([head] + [_dish(d) for d in data["dishes"]])
    if tool in {"add_to_cart", "view_cart", "preview_order", "track_order", "cancel_order", "place_order"}:
        items = ", ".join(f"{i['quantity']}x {i['dish_id']} {i['name']}" for i in data.get("items", []))
        text = f"{data.get('restaurant_name') or 'empty cart'}: {items or 'no items'}; total ₹{data.get('total', 0)}"
        if data.get("status"):
            text += f"; order {data['order_id']} is {data['status']}"
        if data.get("eta_minutes"):
            text += f"; eta {data['eta_minutes']} min"
        if data.get("warnings"):
            text += "; warnings: " + " ".join(data["warnings"])
        return text
    return str(data)[:1500]


def preview_message(p: dict, avoiding: tuple = ()) -> str:
    """The summary the user approves is written by code, from the server's own numbers."""
    lines = [f"Order preview from {p['restaurant_name']}:"]
    lines += [f"- {i['quantity']} x {i['name']}: ₹{i['line_total']}" for i in p["items"]]
    address = p.get("delivery_address") or {}
    count = sum(i["quantity"] for i in p["items"])
    if avoiding:
        lines.append(f"Avoiding: {', '.join(avoiding)}")
    lines.append(f"Items: {count}")
    lines.append(f"Total ₹{p['total']}, arriving in about {p['eta_minutes']} minutes.")
    lines.append(f"Deliver to: {address.get('line1', 'city centre (no street address saved)')}, {address.get('city', '')}")
    lines += [f"Note: {w}" for w in p.get("warnings", [])]
    lines.append("Reply yes (or haan) to place this order, or tell me what to change.")
    return "\n".join(lines)


def adapt_messages(messages: list[dict], provider: str) -> list[dict]:
    """Gemini needs its thought signatures back; other providers reject the extra field."""
    adapted = []
    for message in messages:
        if not message.get("tool_calls"):
            adapted.append(message)
            continue
        calls = []
        for call in message["tool_calls"]:
            call = dict(call)
            if provider != "gemini":
                call.pop("extra_content", None)
            elif not call.get("extra_content", {}).get("google", {}).get("thought_signature"):
                # Documented placeholder for calls that another provider produced.
                call["extra_content"] = {"google": {"thought_signature": "skip_thought_signature_validator"}}
            calls.append(call)
        adapted.append({**message, "tool_calls": calls})
    return adapted


def _other_script(text: str) -> bool:
    return any(c.isalpha() and not unicodedata.name(c, "").startswith("LATIN") for c in text)


def wrong_script(reply: str, message: str) -> bool:
    """True if the reply uses, say, Devanagari although the user's message did not."""
    return _other_script(reply) and not _other_script(message)
