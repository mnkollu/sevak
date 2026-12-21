"""Gmail access for Sevak.

Draft-only rule: Gmail has no OAuth scope that allows creating drafts without
also allowing send, so the rule is enforced here in code. This module exposes
read and create-draft helpers only. It must never call messages.send or
drafts.send. tests/test_no_send.py checks this.
"""
import base64
import html
import re
import json
from email.message import EmailMessage
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from .config import DATA_DIR, GOOGLE_CLIENT_SECRETS

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.compose",  # needed to create drafts
]


def _token_path(account: str) -> Path:
    return DATA_DIR / f"gmail_token_{account}.json"


def list_accounts() -> list[str]:
    return sorted(p.stem.removeprefix("gmail_token_") for p in DATA_DIR.glob("gmail_token_*.json"))


def connect(account: str) -> None:
    """Run the Google sign-in flow in the browser and save the token locally."""
    flow = InstalledAppFlow.from_client_secrets_file(GOOGLE_CLIENT_SECRETS, SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent")
    _token_path(account).write_text(creds.to_json())


def _service(account: str):
    path = _token_path(account)
    if not path.exists():
        raise RuntimeError(f"Account '{account}' is not connected. Run: python -m sevak connect {account}")
    creds = Credentials.from_authorized_user_info(json.loads(path.read_text()), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        path.write_text(creds.to_json())
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def _summary(msg: dict) -> dict:
    headers = {h["name"]: h["value"] for h in msg["payload"].get("headers", [])}
    return {
        "id": msg["id"],
        "thread_id": msg["threadId"],
        "from": headers.get("From", ""),
        "to": headers.get("To", ""),
        "subject": headers.get("Subject", "(no subject)"),
        "date": headers.get("Date", ""),
        "message_id": headers.get("Message-ID", ""),
        "snippet": html.unescape(msg.get("snippet", "")),
        "unread": "UNREAD" in msg.get("labelIds", []),
    }


def recent_messages(account: str, max_results: int = 25, query: str = "in:inbox newer_than:7d") -> list[dict]:
    svc = _service(account)
    resp = svc.users().messages().list(userId="me", q=query, maxResults=max_results).execute()
    out = []
    for ref in resp.get("messages", []):
        msg = svc.users().messages().get(
            userId="me", id=ref["id"], format="metadata",
            metadataHeaders=["From", "To", "Subject", "Date", "Message-ID"],
        ).execute()
        out.append(_summary(msg))
    return out


def _decode(data: str) -> str:
    return base64.urlsafe_b64decode(data.encode()).decode("utf-8", errors="replace")


def _body_text(payload: dict) -> str:
    """Return the plain-text body, falling back to HTML with tags stripped."""
    plain, htm = [], []

    def walk(part):
        mime = part.get("mimeType", "")
        data = part.get("body", {}).get("data")
        if data and mime == "text/plain":
            plain.append(_decode(data))
        elif data and mime == "text/html":
            htm.append(_decode(data))
        for sub in part.get("parts", []) or []:
            walk(sub)

    walk(payload)
    if plain:
        return "\n".join(plain).strip()
    text = re.sub(r"(?is)<(script|style).*?</\1>", " ", "\n".join(htm))
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return re.sub(r"[ \t]+", " ", html.unescape(text)).strip()


def get_message(account: str, message_id: str) -> dict:
    """Full message: headers plus plain-text body."""
    svc = _service(account)
    msg = svc.users().messages().get(userId="me", id=message_id, format="full").execute()
    return {**_summary(msg), "body": _body_text(msg["payload"])}


def my_address(account: str) -> str:
    return _service(account).users().getProfile(userId="me").execute().get("emailAddress", "")


def sent_samples(account: str, count: int = 5) -> list[str]:
    """A few recent emails the user wrote, used to match their tone."""
    svc = _service(account)
    resp = svc.users().messages().list(userId="me", q="in:sent", maxResults=count).execute()
    samples = []
    for ref in resp.get("messages", []):
        msg = svc.users().messages().get(userId="me", id=ref["id"], format="full").execute()
        body = _body_text(msg["payload"])
        # keep only what the user wrote, not the quoted thread below it
        body = re.split(r"\n\s*On .{0,200}wrote:|\n>", body, maxsplit=1)[0].strip()
        if body:
            samples.append(body[:1500])
    return samples


def create_reply_draft(account: str, original: dict, body: str) -> str:
    """Save a reply as a Gmail draft. The user reviews and sends it from Gmail."""
    svc = _service(account)
    reply = EmailMessage()
    reply["To"] = original["from"]
    subject = original["subject"]
    reply["Subject"] = subject if subject.lower().startswith("re:") else f"Re: {subject}"
    if original.get("message_id"):
        reply["In-Reply-To"] = original["message_id"]
        reply["References"] = original["message_id"]
    reply.set_content(body)
    raw = base64.urlsafe_b64encode(reply.as_bytes()).decode()
    draft = svc.users().drafts().create(
        userId="me", body={"message": {"raw": raw, "threadId": original["thread_id"]}}
    ).execute()
    return draft["id"]
