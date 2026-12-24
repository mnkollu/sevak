"""Guard for Sevak's draft-only rule: no code may call a Gmail send endpoint."""
import re
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "sevak"
FORBIDDEN = re.compile(r"\.send\s*\(|messages\(\)\.send|drafts\(\)\.send")


def test_no_send_calls():
    offenders = [
        f"{p.relative_to(SRC.parent)}:{i}"
        for p in SRC.rglob("*.py")
        for i, line in enumerate(p.read_text().splitlines(), 1)
        if FORBIDDEN.search(line)
    ]
    assert not offenders, f"Send calls found (draft-only rule): {offenders}"


def test_outlook_never_requests_send_permission():
    from sevak import outlook_client
    assert not any("send" in s.lower() for s in outlook_client.SCOPES)
