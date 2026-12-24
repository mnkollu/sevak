from pathlib import Path
from urllib.parse import quote
from typing import Optional

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from . import drafter, mail, triage

app = FastAPI(title="Sevak")
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

SECTIONS = [
    ("needs_reply", "Needs reply"),
    ("fyi", "FYI"),
    ("ignore", "Ignore"),
]


def _check_account(account: str) -> None:
    if account not in mail.list_accounts():
        raise HTTPException(404, "Unknown account")


@app.get("/", response_class=HTMLResponse)
def inbox(request: Request, account: Optional[str] = None, notice: Optional[str] = None):
    accounts = mail.list_accounts()
    account = account or (accounts[0] if accounts else None)
    messages, error, warning = [], None, None
    if account:
        try:
            messages = mail.recent_messages(account)
        except Exception as exc:  # show the problem on the page instead of a 500
            error = str(exc)
    if messages:
        try:
            messages = triage.triage(messages)
        except Exception as exc:  # still show the inbox if sorting fails
            warning = f"Could not sort mail with Claude: {exc}"
    drafts = drafter.load_drafts()
    for m in messages:
        m["draft_status"] = drafts.get(f"{account}:{m['id']}", {}).get("status")
    grouped = {key: [m for m in messages if m.get("category", "fyi") == key] for key, _ in SECTIONS}
    return templates.TemplateResponse(
        request, "inbox.html",
        {"accounts": accounts, "account": account, "sections": SECTIONS, "grouped": grouped,
         "sorted": warning is None, "messages": messages, "error": error, "warning": warning,
         "notice": notice},
    )


@app.get("/reply/{account}/{message_id:path}", response_class=HTMLResponse)
def reply_page(request: Request, account: str, message_id: str, error: Optional[str] = None):
    _check_account(account)
    message = mail.get_message(account, message_id)
    draft = drafter.load_drafts().get(f"{account}:{message_id}")
    return templates.TemplateResponse(
        request, "reply.html",
        {"account": account, "m": message, "draft": draft, "error": error},
    )


@app.post("/write/{account}/{message_id:path}")
def write_draft(account: str, message_id: str, instructions: str = Form("")):
    _check_account(account)
    try:
        message = mail.get_message(account, message_id)
        text = drafter.write_reply(
            message,
            mail.sent_samples(account),
            me=mail.my_address(account),
            instructions=instructions,
        )
    except Exception as exc:
        return RedirectResponse(f"/reply/{account}/{quote(message_id, safe='/')}?error={quote(str(exc))}", status_code=303)
    drafts = drafter.load_drafts()
    drafts[f"{account}:{message_id}"] = {"status": "pending", "body": text, "instructions": instructions}
    drafter.save_drafts(drafts)
    return RedirectResponse(f"/reply/{account}/{quote(message_id, safe='/')}", status_code=303)


@app.post("/approve/{account}/{message_id:path}")
def approve_draft(account: str, message_id: str, body: str = Form(...)):
    """Save the (possibly edited) reply into Gmail Drafts. It is NOT sent."""
    _check_account(account)
    message = mail.get_message(account, message_id)
    gmail_id = mail.create_reply_draft(account, message, body)
    drafts = drafter.load_drafts()
    drafts[f"{account}:{message_id}"] = {"status": "saved", "body": body, "gmail_draft_id": gmail_id}
    drafter.save_drafts(drafts)
    notice = "Reply saved to your Gmail Drafts. Open Gmail to review and send it."
    return RedirectResponse(f"/?account={account}&notice={quote(notice)}", status_code=303)


@app.post("/discard/{account}/{message_id:path}")
def discard_draft(account: str, message_id: str):
    _check_account(account)
    drafts = drafter.load_drafts()
    drafts.pop(f"{account}:{message_id}", None)
    drafter.save_drafts(drafts)
    return RedirectResponse(f"/?account={account}", status_code=303)
