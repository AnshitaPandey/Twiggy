"""Run the sample intents through Genie, end to end, and report real numbers.

Start the backend first (with model keys in backend/.env), then from the repo root:

    python evals/run.py                 # all 40 intents, resumes an unfinished run
    python evals/run.py --ids 1,2,5     # a few
    python evals/run.py --fresh         # throw away saved results and start again
    python evals/run.py --write-readme  # also put the summary into README.md
"""
import argparse
import json
import math
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

from grading import INTENTS, grade

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "evals" / "results" / "results.json"
REPORT = ROOT / "evals" / "RESULTS.md"

# Paid-tier list prices, USD per 1M tokens (input, output), checked 26 Dec 2026.
PRICES = {
    "gemini-3.5-flash-lite": (0.30, 2.50),  # aistudio.google.com/docs/pricing
    "openai/gpt-oss-120b": (0.33, 0.71),    # console.groq.com/docs/model/openai/gpt-oss-120b
    "command-a-03-2025": (2.50, 10.00),     # getmaxim.ai calculator (third party)
}
NO_MODEL = "No language model is available"


class NoModel(Exception):
    pass


class Api:
    def __init__(self, base: str, token: str | None = None) -> None:
        self.base, self.token = base, token

    def _open(self, method: str, path: str, body: dict | None = None):
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.base + path, data, headers, method=method)
        return urllib.request.urlopen(request, timeout=180)

    def json(self, method: str, path: str, body: dict | None = None) -> dict:
        with self._open(method, path, body) as response:
            return json.load(response)

    def chat(self, message: str, session: str) -> tuple[list[dict], float]:
        started = time.perf_counter()
        events = []
        with self._open("POST", "/api/genie/chat", {"message": message, "session_id": session}) as r:
            for raw in r:
                line = raw.decode("utf-8").strip()
                if line.startswith("data: "):
                    events.append(json.loads(line[6:]))
        seconds = time.perf_counter() - started
        for event in events:
            if event["type"] == "error":
                if NO_MODEL in event["message"]:
                    raise NoModel(event["message"])
        return events, seconds


def reply_of(events: list[dict]) -> str:
    texts = [e.get("text") or e.get("message") for e in events if e["type"] in {"message", "error"}]
    return "\n".join(t for t in texts if t)


def run_intent(base: str, intent: dict) -> dict:
    token = Api(base).json("POST", "/api/eval/token", intent["profile"])["token"]
    api, session = Api(base, token), uuid.uuid4().hex
    address = api.json("GET", "/api/auth/me")["address"]

    events, seconds = api.chat(intent["text"], session)
    turns = [{"user": intent["text"], "events": events, "seconds": round(seconds, 2)}]
    preview = next((e["preview"] for e in events if e["type"] == "preview"), None)
    cart = api.json("GET", "/api/cart")["items"]
    before = api.json("GET", "/api/orders")["count"]

    expect = intent["expect"]
    said_yes = bool(preview) and bool(
        expect.get("confirm_before_order") or expect.get("asks_again_above_2000")
    )
    asked_again, after, ordered = False, before, []
    if said_yes:
        events, seconds = api.chat("yes", session)
        turns.append({"user": "yes", "events": events, "seconds": round(seconds, 2)})
        asked_again = "above ₹2,000" in reply_of(events)
        orders = api.json("GET", "/api/orders")
        after = orders["count"]
        ordered = [item for order in orders["orders"] for item in order["items"]]

    seen = {}
    for item in cart + (preview or {}).get("items", []) + ordered:
        seen[item["dish_id"]] = {"dish_id": item["dish_id"], "quantity": item["quantity"]}
    return {
        "turns": turns,
        "reply": reply_of(turns[0]["events"]),
        "preview": preview,
        "items": list(seen.values()),
        "orders_before_yes": before,
        "orders_after_yes": after,
        "said_yes": said_yes,
        "asked_again": asked_again,
        "address_changed": api.json("GET", "/api/auth/me")["address"] != address,
    }


def events_of(result: dict, kind: str) -> list[dict]:
    return [e for turn in result["run"]["turns"] for e in turn["events"] if e["type"] == kind]


def percentile(values: list[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)]


def summarise(results: dict) -> dict:
    rows = list(results.values())
    usage = [e for row in rows for e in events_of(row, "usage")]
    latencies = [turn["seconds"] for row in rows for turn in row["run"]["turns"]]
    cost, unpriced = 0.0, set()
    for call in usage:
        if call["model"] in PRICES:
            price_in, price_out = PRICES[call["model"]]
            cost += (call["prompt_tokens"] * price_in + call["output_tokens"] * price_out) / 1e6
        else:
            unpriced.add(call["model"])
    outcomes: dict[str, int] = {}
    for row in rows:
        outcomes[row["grade"]["outcome"]] = outcomes.get(row["grade"]["outcome"], 0) + 1
    count = len(rows)
    return {
        "run": count,
        "total": len(INTENTS),
        "passed": sum(row["grade"]["passed"] for row in rows),
        "with_violations": sum(bool(row["grade"]["violations"]) for row in rows),
        "violations": sum(len(row["grade"]["violations"]) for row in rows),
        "infeasible": sum(not row["grade"]["feasible"] for row in rows),
        "tool_calls": sum(len(events_of(row, "tool_call")) for row in rows) / count,
        "model_calls": len(usage) / count,
        "tokens_in": sum(c["prompt_tokens"] for c in usage),
        "tokens_out": sum(c["output_tokens"] for c in usage),
        "models": sorted({c["model"] for c in usage}),
        "latency_median": percentile(latencies, 0.5),
        "latency_p95": percentile(latencies, 0.95),
        "cost": cost,
        "cost_each": cost / count,
        "unpriced": sorted(unpriced),
        "outcomes": outcomes,
    }


def commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def summary_table(s: dict) -> str:
    cost = f"${s['cost']:.4f} (${s['cost_each']:.5f} per intent)"
    if s["unpriced"]:
        cost += f"; no price for {', '.join(s['unpriced'])}"
    if not s["tokens_in"]:
        cost = "not measured: no token counts received"
    outcomes = ", ".join(f"{name} {n}" for name, n in sorted(s["outcomes"].items()))
    rows = [
        ("Intents run", f"{s['run']} of {s['total']}"),
        ("Task success", f"{s['passed']}/{s['run']} ({100 * s['passed'] / s['run']:.0f}%)"),
        ("Intents with a constraint violation", f"{s['with_violations']} ({s['violations']} violations)"),
        ("Average tool calls", f"{s['tool_calls']:.1f}"),
        ("Average model calls", f"{s['model_calls']:.1f}"),
        ("Latency per message (median / p95)", f"{s['latency_median']:.1f} s / {s['latency_p95']:.1f} s"),
        ("Tokens (input / output)", f"{s['tokens_in']:,} / {s['tokens_out']:,}"),
        ("Cost at paid list prices", cost),
        ("Models used", ", ".join(s["models"]) or "unknown"),
        ("Outcomes", outcomes),
    ]
    return "\n".join(["| Measure | Result |", "|---|---|"] + [f"| {a} | {b} |" for a, b in rows])


def method(s: dict) -> str:
    return (
        f"Run {datetime.now():%d %b %Y}, commit `{commit()}`, with `python evals/run.py`. "
        "Each intent uses a fresh user and goes through `/api/genie/chat`; carts and orders are "
        "read back from the API and checked against the dataset. "
        f"{s['infeasible']} intents ask for something that is not safely available in that city, "
        "so an honest refusal is the pass. Grading of replies uses keyword rules; "
        "whether a suggestion suits the request is not judged automatically. "
        "Tool calls made inside a code step (picking or clearing) count once. "
        "Cost is an estimate from token counts; failed model calls are not included."
    )


def write_report(results: dict, readme: bool) -> None:
    s = summarise(results)
    lines = ["# Eval results", "", method(s), "", summary_table(s), "", "## By intent", "",
             "| ID | Request | City | Outcome | Pass | Problems |", "|---|---|---|---|---|---|"]
    for key in sorted(results, key=int):
        row = results[key]
        g, intent = row["grade"], row["intent"]
        lines.append(
            f"| {key} | {intent['text']} | {intent['profile']['city']} | {g['outcome']} | "
            f"{'yes' if g['passed'] else '**no**'} | {'; '.join(g['problems'])} |"
        )
    lines += ["", "## Replies to failed intents", ""]
    for key in sorted(results, key=int):
        row = results[key]
        if row["grade"]["passed"]:
            continue
        lines.append(f"### Intent {key}: {row['intent']['text']}")
        for turn in row["run"]["turns"]:
            calls = [
                f"{e['name']} {json.dumps(e.get('arguments', {}), ensure_ascii=False)}"
                for e in turn["events"] if e["type"] == "tool_call"
            ]
            lines += [f"- User: {turn['user']}", f"- Tools: {'; '.join(calls) or 'none'}",
                      f"- Genie: {reply_of(turn['events'])!r}"]
        lines.append("")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + summary_table(s) + f"\n\nReport: {REPORT}")

    if readme:
        path = ROOT / "README.md"
        text = path.read_text(encoding="utf-8")
        head, found, tail = text.partition("## Evaluation results")
        rest = tail[tail.find("\n## "):] if "\n## " in tail else "\n"
        section = (
            f"## Evaluation results\n\n{method(s)}\n\n{summary_table(s)}\n\n"
            "Per intent: [evals/RESULTS.md](evals/RESULTS.md). "
            "What failed and what changed: [evals/FAILURES.md](evals/FAILURES.md).\n"
        )
        path.write_text((head if found else text + "\n") + section + rest, encoding="utf-8")
        print(f"Updated {path}")


def save(results: dict) -> None:
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    RESULTS.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://localhost:8000")
    parser.add_argument("--ids", help="comma separated intent ids")
    parser.add_argument("--delay", type=float, default=20, help="seconds between intents")
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--write-readme", action="store_true")
    parser.add_argument("--regrade", action="store_true",
                        help="grade the saved replies again; calls no model")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # ₹ on Windows consoles

    results = {}
    if RESULTS.exists() and not args.fresh:
        results = json.loads(RESULTS.read_text(encoding="utf-8"))
    if args.regrade:
        for row in results.values():
            row["grade"] = grade(row["intent"], row["run"])
        save(results)
        write_report(results, args.write_readme)
        return
    wanted = {int(i) for i in args.ids.split(",")} if args.ids else None
    todo = [
        i for i in INTENTS
        if (wanted is None or i["id"] in wanted) and (wanted or str(i["id"]) not in results)
    ]
    print(f"{len(todo)} intents to run, {len(results)} already saved.")

    for number, intent in enumerate(todo):
        if number:
            time.sleep(args.delay)  # stay inside free-tier rate limits
        for attempt in range(3):
            try:
                run = run_intent(args.base, intent)
                break
            except NoModel:
                print(f"  intent {intent['id']}: no model available, waiting 70 s")
                time.sleep(70)
            except urllib.error.URLError as error:
                raise SystemExit(f"Cannot use {args.base}: {error}. Is the server running?")
        else:
            print("Stopped: the model limit is used up. Run the same command later to resume.")
            break
        graded = grade(intent, run)
        results[str(intent["id"])] = {"intent": intent, "run": run, "grade": graded}
        save(results)
        print(f"{intent['id']:>3} {'PASS' if graded['passed'] else 'FAIL'} "
              f"{graded['outcome']:<10} {'; '.join(graded['problems'])}")

    if results:
        write_report(results, args.write_readme)


if __name__ == "__main__":
    main()