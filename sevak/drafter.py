"""Write reply drafts with Claude in the user's own tone.

Drafts are kept in data/drafts.json until the user approves (saved to Gmail
Drafts) or discards them. Nothing here sends email.
"""
import json

import anthropic

from .config import ANTHROPIC_API_KEY, DATA_DIR

MODEL = "claude-opus-5-5"
DRAFTS_PATH = DATA_DIR / "drafts.json"

SYSTEM = """You draft email replies for the person whose mailbox this is.
Write as them, in first person, matching the tone, length, greeting and sign-off
of their sample emails. Be concise and natural. Do not invent facts, dates,
amounts, or commitments: where the reply needs information you don't have, put
a clear placeholder in square brackets, like [confirm date].
Output only the reply body text, with no subject line and no quoted original."""


def _client(client=None):
    if client is not None:
        return client
    return anthropic.Anthropic(api_key=ANTHROPIC_API_KEY) if ANTHROPIC_API_KEY else anthropic.Anthropic()


def write_reply(message: dict, samples: list[str], me: str = "", instructions: str = "", client=None) -> str:
    style = "\n\n---\n\n".join(samples) or "(no samples available; use a friendly, brief tone)"
    prompt = (
        f"My email address: {me}\n\n"
        f"Samples of emails I've written:\n\n{style}\n\n"
        f"=== Email to reply to ===\n"
        f"From: {message['from']}\nSubject: {message['subject']}\nDate: {message['date']}\n\n"
        f"{message.get('body', message.get('snippet', ''))[:12000]}\n\n"
    )
    if instructions:
        prompt += f"My instructions for this reply: {instructions}\n\n"
    prompt += "Write my reply."
    resp = _client(client).messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        output_config={"effort": "medium"},
        messages=[{"role": "user", "content": prompt}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError("Claude declined to draft this reply.")
    return "".join(b.text for b in resp.content if b.type == "text").strip()


def load_drafts() -> dict:
    if DRAFTS_PATH.exists():
        return json.loads(DRAFTS_PATH.read_text())
    return {}


def save_drafts(drafts: dict) -> None:
    DRAFTS_PATH.write_text(json.dumps(drafts, indent=1))
