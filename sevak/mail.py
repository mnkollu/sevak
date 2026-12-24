"""One interface over every connected mailbox (Gmail and Outlook)."""
from . import gmail_client, outlook_client

PROVIDERS = {"gmail": gmail_client, "outlook": outlook_client}


def list_accounts() -> list[str]:
    return sorted(set(gmail_client.list_accounts()) | set(outlook_client.list_accounts()))


def provider(account: str):
    if account in gmail_client.list_accounts():
        return gmail_client
    if account in outlook_client.list_accounts():
        return outlook_client
    raise KeyError(account)


def recent_messages(account: str) -> list[dict]:
    return provider(account).recent_messages(account)


def get_message(account: str, message_id: str) -> dict:
    return provider(account).get_message(account, message_id)


def my_address(account: str) -> str:
    return provider(account).my_address(account)


def sent_samples(account: str) -> list[str]:
    return provider(account).sent_samples(account)


def create_reply_draft(account: str, original: dict, body: str) -> str:
    return provider(account).create_reply_draft(account, original, body)
