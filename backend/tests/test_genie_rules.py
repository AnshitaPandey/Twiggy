"""No database, network or API quota needed."""
import asyncio
import json
from types import SimpleNamespace

import pytest

from app.genie import picker, rules
from app.genie.agent import Session, run_turn
from app.genie.llm import LLMUnavailable, Provider, Router


@pytest.mark.parametrize("text", ["yes", "Yes!", "place the order", "haan"])
def test_clear_yes(text: str) -> None:
    assert rules.is_yes(text)


@pytest.mark.parametrize("text", ["yes but make it two", "no", "ok what about dessert", "maybe"])
def test_not_a_yes(text: str) -> None:
    assert not rules.is_yes(text)


def test_allergens_and_limits_from_chat() -> None:
    assert rules.mentioned_allergens("I'm also allergic to dairy") == ["dairy"]
    assert rules.mentioned_allergens("no peanuts, I'm vegetarian") == ["peanut"]
    assert rules.mentioned_allergens("something gluten-free") == ["gluten"]
    assert rules.mentioned_allergens("tree nut allergy") == ["tree_nut"]
    assert rules.mentioned_allergens("I love paneer") == []
    assert rules.spending_limit("spicy under ₹300 within 30 minutes") == 300
    assert rules.spending_limit("arrives within 30 minutes") is None
    assert rules.wants_vegetarian("I'm vegetarian")
    assert not rules.wants_vegetarian("non-veg please")


class FakeTools:
    def __init__(self, total: int = 343) -> None:
        self.total, self.calls, self.asked = total, [], False

    async def list_tools(self) -> list[dict]:
        names = ["add_to_cart", "view_cart", "preview_order", "place_order", "cancel_order"]
        return [{"name": n, "inputSchema": {"type": "object", "properties": {}}} for n in names]

    async def call(self, name: str, arguments: dict):
        self.calls.append((name, dict(arguments)))
        line = {"dish_id": "D0001", "name": "Dosa", "quantity": 1, "line_total": self.total}
        data = {"restaurant_name": "R", "items": [line], "total": self.total, "eta_minutes": 20,
                "warnings": [], "confirmation_id": "secret-id", "order_id": "o1", "status": "PLACED",
                "delivery_address": {"city": "Bengaluru"}}
        if name == "place_order" and self.total > 2000 and not self.asked:
            self.asked = True
            return None, {"code": "HIGH_VALUE_NOT_CONFIRMED", "message": "ask"}
        return data, None


class FakeLLM:
    def __init__(self, *names: str) -> None:
        self.names, self.seen = list(names), []

    async def chat(self, messages, tools):
        self.seen.append((json.dumps(messages), [t["function"]["name"] for t in tools]))
        name = self.names.pop(0)
        call = {"id": "1", "type": "function", "function": {"name": name, "arguments": "{}"}}
        return {"tool_calls": [call]}, "fake"


def turn(session: Session, text: str, llm, tools) -> list[dict]:
    async def collect():
        return [e async for e in run_turn(session, text, {}, llm, tools)]

    return asyncio.run(collect())


def placed(tools: FakeTools) -> list[dict]:
    return [a for n, a in tools.calls if n == "place_order"]


def test_model_never_sees_place_order_and_yes_places_it() -> None:
    session, tools, llm = Session(), FakeTools(), FakeLLM("preview_order")
    events = turn(session, "order a dosa, I'm allergic to dairy, under 400", llm, tools)
    assert "place_order" not in llm.seen[0][1]
    preview_args = [a for n, a in tools.calls if n == "preview_order"][0]
    assert preview_args == {"exclude_allergens": ["dairy"], "max_total": 400}
    assert "secret-id" not in json.dumps(events)
    assert not placed(tools)
    turn(session, "yes", llm, tools)
    assert placed(tools) == [{"confirmation_id": "secret-id"}]


def test_model_cannot_call_place_order_itself() -> None:
    session, tools = Session(), FakeTools()
    turn(session, "just order it now", FakeLLM("place_order", "preview_order"), tools)
    assert not placed(tools)


def test_high_value_needs_two_yeses() -> None:
    session, tools, llm = Session(), FakeTools(total=4090), FakeLLM("preview_order")
    turn(session, "order ten", llm, tools)
    assert "above ₹2,000" in turn(session, "yes", llm, tools)[-1]["text"]
    turn(session, "yes", llm, tools)
    assert placed(tools)[-1] == {"confirmation_id": "secret-id", "confirm_high_value": True}


def test_stale_yes_does_not_order() -> None:
    session, tools = Session(), FakeTools()
    llm = FakeLLM("preview_order", *["view_cart"] * 10)
    turn(session, "order a dosa", llm, tools)
    turn(session, "what else is there", llm, tools)
    turn(session, "yes", llm, tools)
    assert not placed(tools)


def test_cancel_needs_the_user_to_ask() -> None:
    session, tools = Session(), FakeTools()
    turn(session, "show my cart", FakeLLM("cancel_order", "preview_order"), tools)
    assert not [n for n, _ in tools.calls if n == "cancel_order"]


def provider(name: str, **caps: int) -> Provider:
    return Provider(name, f"https://{name}", "k", "m", caps.get("minute", 10), caps.get("day", 10), 100)


def test_failover_and_daily_cap(tmp_path) -> None:
    hits: list[str] = []

    async def post(url, headers, body):
        hits.append(url)
        if "one" in url:
            return 429, {}, {"retry-after": "60"}
        return 200, {"choices": [{"message": {"content": "hi"}}]}, {}

    router = Router([provider("one"), provider("two", day=2)], str(tmp_path / "u.json"), post)
    assert asyncio.run(router.chat([], []))[1] == "two"
    assert asyncio.run(router.chat([], []))[1] == "two"
    with pytest.raises(LLMUnavailable):
        asyncio.run(router.chat([], []))
    assert hits == ["https://one", "https://two", "https://two"]


def test_thought_signatures_per_provider() -> None:
    message = [{"role": "assistant", "tool_calls": [{"id": "1", "extra_content": {"google": {"thought_signature": "s"}}}]}]
    assert "extra_content" not in rules.adapt_messages(message, "groq")[0]["tool_calls"][0]
    assert rules.adapt_messages(message, "gemini")[0]["tool_calls"][0]["extra_content"]["google"]["thought_signature"] == "s"


def test_clearing_the_cart_needs_consent() -> None:
    assert rules.may_clear_cart("clear my cart", "")
    assert rules.may_clear_cart("yes", "Shall I clear it and add other dishes?")
    assert not rules.may_clear_cart("yes", "Would you like a snack?")
    assert not rules.may_clear_cart("add two dosas", "")


def test_clear_cart_removes_every_item() -> None:
    session, tools = Session(), FakeTools()
    turn(session, "clear my cart", FakeLLM("clear_cart", "preview_order"), tools)
    assert ("add_to_cart", {"dish_id": "D0001", "quantity": 0, "mode": "set"}) in tools.calls


def test_preview_states_item_count_and_allergies() -> None:
    line = {"name": "Dosa", "quantity": 3, "line_total": 30}
    text = rules.preview_message(
        {"restaurant_name": "R", "items": [line], "total": 30, "eta_minutes": 9}, ("dairy",)
    )
    assert "Items: 3" in text and "Avoiding: dairy" in text


@pytest.mark.parametrize(
    "message, expected",
    [
        ("clear my cart", (True, "")),
        ("Clear the cart completely first then, Order 10 dishes", (True, "Order 10 dishes")),
        ("empty the cart and show dosas", (True, "show dosas")),
        ("CLear the 10x Idli Sambar first", (False, "CLear the 10x Idli Sambar first")),
        ("clear the cart of idli", (False, "clear the cart of idli")),
    ],
)
def test_split_clear_request(message: str, expected: tuple) -> None:
    assert rules.split_clear_request(message) == expected


def test_clear_request_needs_no_model() -> None:
    session, tools, llm = Session(), FakeTools(), FakeLLM()
    events = turn(session, "clear my cart", llm, tools)
    assert events[-1]["text"] == "Your cart is now empty."
    assert not llm.seen


def _dish(dish_id: str, name: str, price: int) -> dict:
    return {"id": dish_id, "name": name, "price": price, "veg_type": "veg"}


def test_picker_counts_sizes_of_one_dish_once() -> None:
    menus = {
        "R1": [_dish("D1", "Dosa (Large)", 300), _dish("D2", "Dosa (Combo)", 300),
               _dish("D3", "Idli", 200)],
        "R2": [_dish("D4", "Vada", 900)],
    }
    picked = picker.choose(menus, 10, cheapest=False, veg_only=True)
    assert [d["id"] for d in picked] == ["D1", "D3"]


def test_empty_model_reply_is_retried_once() -> None:
    class Empty:
        calls = 0

        async def chat(self, messages, tools):
            self.calls += 1
            return {"content": ""}, "fake"

    llm = Empty()
    events = turn(Session(), "hello", llm, FakeTools())
    assert llm.calls == 2
    assert "empty answer" in events[-1]["text"]


class MenuTools(FakeTools):
    async def call(self, name: str, arguments: dict):
        if name == "search_restaurants":
            return {"restaurants": [{"id": "R1"}]}, None
        if name == "get_menu":
            return {"dishes": [_dish("D1", "Dosa", 300), _dish("D2", "Idli", 200)]}, None
        return await super().call(name, arguments)


class PickLLM(FakeLLM):
    async def chat(self, messages, tools):
        call = {"id": "1", "type": "function", "function": {
            "name": "pick_dishes", "arguments": '{"count": 10, "order": "most_expensive"}'}}
        return {"tool_calls": [call]}, "fake"


def test_pick_dishes_says_when_fewer_exist() -> None:
    session, tools = Session(), MenuTools()
    events = turn(session, "clear the cart and order 10 different dishes", PickLLM(), tools)
    assert events[-1]["text"].startswith("Only 2 different safe dishes")
    assert not placed(tools)


def test_reply_in_a_script_the_user_did_not_use_is_rewritten() -> None:
    class Hindi:
        def __init__(self, replies: list[str]) -> None:
            self.replies = replies

        async def chat(self, messages: list[dict], tools: list[dict]) -> tuple[dict, str]:
            return {"role": "assistant", "content": self.replies.pop(0)}, "groq"

    hindi = "\u0915\u094d\u092f\u093e \u091a\u093e\u0939\u093f\u090f?"
    events = turn(Session(), "jain food", Hindi([hindi, "Which dish?"]), FakeTools())
    assert events[-1]["text"] == "Which dish?"
    events = turn(Session(), "jain food", Hindi([hindi, hindi]), FakeTools())
    assert events[-1]["text"].startswith("Sorry")
    events = turn(Session(), hindi, Hindi([hindi]), FakeTools())
    assert events[-1]["text"] == hindi


@pytest.mark.parametrize("text, expected", [
    ("mujhe peanut se allergy hai", ["peanut"]),
    ("bina doodh ke kuch", ["dairy"]),
    ("moongphali nahi chahiye", ["peanut"]),
    ("kaju mat dalna", ["tree_nut"]),
    ("anda ke bina cake", ["egg"]),
    ("मुझे दूध से एलर्जी है", ["dairy"]),
    ("nahi, peanut chikki chahiye", []),
    ("anda curry khilao", []),
])
def test_hinglish_allergies(text: str, expected: list) -> None:
    assert rules.mentioned_allergens(text) == expected


def test_hinglish_limits_and_answers() -> None:
    assert rules.spending_limit("300 ke andar kuch teekha") == 300
    assert rules.spending_limit("250 rupaye se kam") == 250
    assert rules.spending_limit("30 minute tak aa jaye") is None
    assert rules.is_yes("haan ji") and rules.is_yes("order kar do")
    assert rules.is_no("rehne do") and not rules.is_yes("haan par ek aur add karo")
