from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from . import gmail_client, triage

app = FastAPI(title="Sevak")
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

SECTIONS = [
    ("needs_reply", "Needs reply"),
    ("fyi", "FYI"),
    ("ignore", "Ignore"),
]


@app.get("/", response_class=HTMLResponse)
def inbox(request: Request, account: Optional[str] = None):
    accounts = gmail_client.list_accounts()
    account = account or (accounts[0] if accounts else None)
    messages, error, warning = [], None, None
    if account:
        try:
            messages = gmail_client.recent_messages(account)
        except Exception as exc:  # show the problem on the page instead of a 500
            error = str(exc)
    if messages:
        try:
            messages = triage.triage(messages)
        except Exception as exc:  # still show the inbox if sorting fails
            warning = f"Could not sort mail with Claude: {exc}"
    grouped = {key: [m for m in messages if m.get("category", "fyi") == key] for key, _ in SECTIONS}
    return templates.TemplateResponse(
        request, "inbox.html",
        {"accounts": accounts, "account": account, "sections": SECTIONS, "grouped": grouped,
         "sorted": warning is None, "messages": messages, "error": error, "warning": warning},
    )
