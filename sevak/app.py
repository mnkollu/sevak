from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pathlib import Path

from . import gmail_client

app = FastAPI(title="Sevak")
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


@app.get("/", response_class=HTMLResponse)
def inbox(request: Request, account: Optional[str] = None):
    accounts = gmail_client.list_accounts()
    account = account or (accounts[0] if accounts else None)
    messages, error = [], None
    if account:
        try:
            messages = gmail_client.recent_messages(account)
        except Exception as exc:  # show the problem on the page instead of a 500
            error = str(exc)
    return templates.TemplateResponse(
        request, "inbox.html",
        {"accounts": accounts, "account": account, "messages": messages, "error": error},
    )
