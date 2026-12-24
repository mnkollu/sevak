from sevak import outlook_client as oc


class Resp:
    def __init__(self, data):
        self._data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self._data


def test_recent_and_reply_draft(monkeypatch):
    calls = []
    monkeypatch.setattr(oc, "_token", lambda account: "tok")

    def fake_get(url, headers=None, params=None, timeout=None):
        calls.append(("GET", url, params))
        return Resp({"value": [{
            "id": "AAMk+/x=", "conversationId": "c1",
            "from": {"emailAddress": {"name": "Ann", "address": "ann@x.com"}},
            "toRecipients": [], "subject": "Hi", "receivedDateTime": "2026-12-20T10:00:00Z",
            "bodyPreview": "hello", "isRead": False, "internetMessageId": "<m@x>",
        }]})

    def fake_post(url, headers=None, data=None, timeout=None):
        calls.append(("POST", url, data))
        return Resp({"id": "draft1"})

    monkeypatch.setattr(oc.requests, "get", fake_get)
    monkeypatch.setattr(oc.requests, "post", fake_post)
    msgs = oc.recent_messages("hotmail")
    assert msgs[0]["from"] == "Ann <ann@x.com>" and msgs[0]["unread"]
    assert oc.create_reply_draft("hotmail", msgs[0], "Thanks!") == "draft1"
    method, url, data = calls[-1]
    assert url.endswith("/me/messages/AAMk+/x=/createReply") and '"comment": "Thanks!"' in data
