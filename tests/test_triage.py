import json
from types import SimpleNamespace

from sevak import triage


class FakeClient:
    def __init__(self, results):
        self.calls = 0
        self.messages = self
        self._results = results

    def create(self, **kwargs):
        self.calls += 1
        self.kwargs = kwargs
        block = SimpleNamespace(type="text", text=json.dumps({"results": self._results}))
        return SimpleNamespace(content=[block], stop_reason="end_turn")


def test_triage_sorts_and_caches(tmp_path, monkeypatch):
    monkeypatch.setattr(triage, "CACHE_PATH", tmp_path / "cache.json")
    msgs = [
        {"id": "a", "from": "x", "subject": "Bill due", "snippet": "pay by Dec 30"},
        {"id": "b", "from": "y", "subject": "Sale!", "snippet": "50% off"},
    ]
    client = FakeClient([
        {"id": "a", "category": "needs_reply", "summary": "Bill due Dec 30"},
        {"id": "b", "category": "ignore", "summary": "Promo"},
    ])
    out = triage.triage(msgs, client=client)
    assert [m["category"] for m in out] == ["needs_reply", "ignore"]
    triage.triage(msgs, client=client)
    assert client.calls == 1  # second run served from cache
