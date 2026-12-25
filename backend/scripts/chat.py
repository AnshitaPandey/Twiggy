"""Talk to Genie from the terminal. The server must be running.  python -m scripts.chat"""
import json

import httpx

BASE = "http://localhost:8000"
PROFILE = {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}


def main() -> None:
    token = httpx.post(f"{BASE}/api/eval/token", json=PROFILE).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    session_id = None
    print(f"Profile: {PROFILE}\nType 'exit' to stop.")
    while (message := input("\nyou> ").strip()) != "exit":
        if not message:
            continue
        body = {"message": message, "session_id": session_id}
        with httpx.stream("POST", f"{BASE}/api/genie/chat", json=body, headers=headers, timeout=120) as r:
            if r.status_code != 200:
                r.read()
                print(r.text)
                continue
            for line in r.iter_lines():
                if not line.startswith("data: "):
                    continue
                event = json.loads(line[6:])
                if event["type"] == "session":
                    session_id = event["session_id"]
                elif event["type"] == "tool_call":
                    print(f"  → {event['name']} {event.get('arguments', '')} [{event.get('provider', 'code')}]")
                elif event["type"] == "tool_result" and not event["ok"]:
                    print(f"    {event['summary']}")
                elif event["type"] in {"message", "error"}:
                    print(f"genie> {event.get('text') or event.get('message')}")


if __name__ == "__main__":
    main()