# Sevak

Personal assistant app. Phase 1: read email and draft replies for approval.

**Rule: Sevak never sends anything.** It only saves drafts. You review and send them yourself.
Gmail has no "drafts only" permission, so this is enforced in code: `sevak/gmail_client.py`
has no send function, and `tests/test_no_send.py` fails if one is ever added.

## Plan

1. App skeleton and Gmail personal inbox (this step).
2. Sort mail with Claude into "needs reply", "FYI", "ignore", with a one-line summary.
3. Draft replies in your tone; approved drafts are saved to Gmail Drafts.
4. Add Gmail business and Hotmail (Outlook). Later: bills and social media.

## Setup on your Mac

### 1. Install

```bash
git clone https://github.com/<you>/sevak.git
cd sevak
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### 2. Create Google OAuth credentials (one time)

1. Open https://console.cloud.google.com/ and create a project named "Sevak".
2. Go to **APIs & Services > Library**, search "Gmail API", and click **Enable**.
3. Go to **APIs & Services > OAuth consent screen** (Google Auth Platform). Choose **External**,
   fill in the app name and your email, and add your Gmail address under **Test users**.
4. Go to **Clients** (or **Credentials > Create credentials > OAuth client ID**).
   Choose **Desktop app**, create it, and download the JSON.
5. Save the file as `credentials.json` in the `sevak` folder. It is git-ignored.

### 3. Connect your Gmail and run

```bash
python -m sevak connect personal   # opens a browser to sign in
python -m sevak serve              # then open http://127.0.0.1:8000
```

Tokens are stored in `data/` on your Mac only and are git-ignored.

## Tests

```bash
pip install pytest
pytest
```
