"""Sort email with Claude into needs_reply / fyi / ignore, with a one-line summary.

Results are cached in data/triage_cache.json by Gmail message id, so each email
is only sent to Claude once.
"""
import json

import anthropic

from .config import ANTHROPIC_API_KEY, DATA_DIR

MODEL = "claude-sonnet-5-5"
CATEGORIES = ["needs_reply", "fyi", "ignore"]
CACHE_PATH = DATA_DIR / "triage_cache.json"

SYSTEM = """You sort a person's email so they only look at what matters.
For each email choose one category:
- needs_reply: a real person or organization expects a response from them, or they must act (bills due, appointments, requests, personal messages).
- fyi: worth knowing but no reply needed (receipts, statements, account notices, bills ready to view).
- ignore: newsletters, promotions, marketing, social notifications.
Write a one-line summary (max 15 words) of what the email is about and any action or due date."""

TOOL = {
    "name": "record_triage",
    "description": "Record the category and summary for each email.",
    "input_schema": {
        "type": "object",
        "properties": {
            "results": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "category": {"type": "string", "enum": CATEGORIES},
                        "summary": {"type": "string"},
                    },
                    "required": ["id", "category", "summary"],
                },
            }
        },
        "required": ["results"],
    },
}


def _load_cache() -> dict:
    if CACHE_PATH.exists():
        return json.loads(CACHE_PATH.read_text())
    return {}


def _save_cache(cache: dict) -> None:
    CACHE_PATH.write_text(json.dumps(cache, indent=1))


def triage(messages: list[dict], client=None) -> list[dict]:
    """Return messages with 'category' and 'summary' added."""
    cache = _load_cache()
    todo = [m for m in messages if m["id"] not in cache]
    if todo:
        if client is None:
            # Uses ANTHROPIC_API_KEY from .env if set; otherwise the SDK falls back
            # to the sign-in saved by `ant auth login` on this machine.
            client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY) if ANTHROPIC_API_KEY else anthropic.Anthropic()
        emails = "\n\n".join(
            f"id: {m['id']}\nfrom: {m['from']}\nsubject: {m['subject']}\npreview: {m['snippet']}"
            for m in todo
        )
        resp = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=SYSTEM,
            tools=[TOOL],
            tool_choice={"type": "tool", "name": "record_triage"},
            messages=[{"role": "user", "content": f"Sort these emails:\n\n{emails}"}],
        )
        for block in resp.content:
            if block.type == "tool_use":
                for r in block.input.get("results", []):
                    if r.get("category") in CATEGORIES:
                        cache[r["id"]] = {"category": r["category"], "summary": r["summary"]}
        _save_cache(cache)
    out = []
    for m in messages:
        info = cache.get(m["id"], {"category": "fyi", "summary": ""})
        out.append({**m, **info})
    return out
