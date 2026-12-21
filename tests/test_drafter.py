import json
from types import SimpleNamespace

from sevak import drafter, gmail_client


class FakeClient:
    def __init__(self):
        self.messages = self
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=" Hi Sam,\nSounds good.\nMurthy ")],
                               stop_reason="end_turn")


def test_write_reply_uses_samples_and_instructions():
    client = FakeClient()
    msg = {"from": "Sam <s@x.com>", "subject": "Lunch?", "date": "today", "body": "Lunch Tuesday?"}
    out = drafter.write_reply(msg, ["Thanks!\nMurthy"], me="me@x.com", instructions="say yes", client=client)
    assert out == "Hi Sam,\nSounds good.\nMurthy"
    prompt = client.kwargs["messages"][0]["content"]
    assert "Thanks!\nMurthy" in prompt and "say yes" in prompt and "Lunch Tuesday?" in prompt


def test_body_text_prefers_plain_and_strips_html():
    import base64
    enc = lambda s: base64.urlsafe_b64encode(s.encode()).decode()
    html_only = {"mimeType": "text/html", "body": {"data": enc("<p>Hello <b>there</b></p><style>x{}</style>")}}
    assert gmail_client._body_text(html_only) == "Hello there"
    multi = {"mimeType": "multipart/alternative", "body": {}, "parts": [
        {"mimeType": "text/plain", "body": {"data": enc("plain body")}}, html_only]}
    assert gmail_client._body_text(multi) == "plain body"
