"""Hotmail / Outlook.com access for Sevak through Microsoft Graph.

Draft-only rule: the app asks only for Mail.ReadWrite (read mail, create
drafts) and User.Read. It never requests Mail.Send, so Microsoft itself will
refuse any attempt to send. tests/test_no_send.py also checks the code.
"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import msal
import requests

from .config import DATA_DIR, OUTLOOK_CLIENT_ID

AUTHORITY = "https://login.microsoftonline.com/consumers"  # personal Microsoft accounts
SCOPES = ["Mail.ReadWrite", "User.Read"]
GRAPH = "https://graph.microsoft.com/v1.0"
SELECT = "id,conversationId,from,toRecipients,subject,receivedDateTime,bodyPreview,isRead,internetMessageId"


def _token_path(account: str) -> Path:
    return DATA_DIR / f"outlook_token_{account}.json"


def list_accounts() -> list[str]:
    return sorted(p.stem.removeprefix("outlook_token_") for p in DATA_DIR.glob("outlook_token_*.json"))


def _app(account: str):
    if not OUTLOOK_CLIENT_ID:
        raise RuntimeError("Set OUTLOOK_CLIENT_ID in .env (see README: Add Hotmail).")
    cache = msal.SerializableTokenCache()
    path = _token_path(account)
    if path.exists():
        cache.deserialize(path.read_text())
    return msal.PublicClientApplication(OUTLOOK_CLIENT_ID, authority=AUTHORITY, token_cache=cache), cache


def _save(account: str, cache) -> None:
    if cache.has_state_changed:
        _token_path(account).write_text(cache.serialize())


def connect(account: str) -> None:
    """Open the Microsoft sign-in page in the browser and save the token locally."""
    app, cache = _app(account)
    result = app.acquire_token_interactive(SCOPES, prompt="select_account")
    if "access_token" not in result:
        raise RuntimeError(result.get("error_description", "Microsoft sign-in failed"))
    _token_path(account).write_text(cache.serialize())


def _token(account: str) -> str:
    if not _token_path(account).exists():
        raise RuntimeError(f"Account '{account}' is not connected. Run: python -m sevak connect-outlook {account}")
    app, cache = _app(account)
    accounts = app.get_accounts()
    result = app.acquire_token_silent(SCOPES, account=accounts[0]) if accounts else None
    if not result or "access_token" not in result:
        raise RuntimeError(f"Sign-in for '{account}' expired. Run: python -m sevak connect-outlook {account}")
    _save(account, cache)
    return result["access_token"]


def _get(account: str, path: str, params=None, text_body: bool = False) -> dict:
    headers = {"Authorization": f"Bearer {_token(account)}"}
    if text_body:
        headers["Prefer"] = 'outlook.body-content-type="text"'
    resp = requests.get(f"{GRAPH}{path}", headers=headers, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()


def _addr(entry: dict) -> str:
    ea = (entry or {}).get("emailAddress", {})
    name, address = ea.get("name", ""), ea.get("address", "")
    return f"{name} <{address}>" if name and name != address else address


def _summary(m: dict) -> dict:
    return {
        "id": m["id"],
        "thread_id": m.get("conversationId", ""),
        "from": _addr(m.get("from")),
        "to": ", ".join(_addr(r) for r in m.get("toRecipients", [])),
        "subject": m.get("subject") or "(no subject)",
        "date": m.get("receivedDateTime", ""),
        "message_id": m.get("internetMessageId", ""),
        "snippet": m.get("bodyPreview", ""),
        "unread": not m.get("isRead", True),
    }


def recent_messages(account: str, max_results: int = 25, days: int = 7) -> list[dict]:
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    data = _get(account, "/me/mailFolders/inbox/messages", params={
        "$top": max_results, "$select": SELECT,
        "$filter": f"receivedDateTime ge {since}", "$orderby": "receivedDateTime desc",
    })
    return [_summary(m) for m in data.get("value", [])]


def get_message(account: str, message_id: str) -> dict:
    m = _get(account, f"/me/messages/{message_id}", params={"$select": SELECT + ",body"}, text_body=True)
    return {**_summary(m), "body": (m.get("body") or {}).get("content", "").strip()}


def my_address(account: str) -> str:
    me = _get(account, "/me")
    return me.get("mail") or me.get("userPrincipalName", "")


def sent_samples(account: str, count: int = 5) -> list[str]:
    data = _get(account, "/me/mailFolders/sentitems/messages",
                params={"$top": count, "$select": "uniqueBody"}, text_body=True)
    samples = []
    for m in data.get("value", []):
        body = (m.get("uniqueBody") or {}).get("content", "").strip()  # only what the user wrote
        if body:
            samples.append(body[:1500])
    return samples


def create_reply_draft(account: str, original: dict, body: str) -> str:
    """Create a reply draft in the Outlook Drafts folder. It is not sent."""
    resp = requests.post(
        f"{GRAPH}/me/messages/{original['id']}/createReply",
        headers={"Authorization": f"Bearer {_token(account)}", "Content-Type": "application/json"},
        data=json.dumps({"comment": body}),
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["id"]
