# Sevak

Personal assistant app. Phase 1: read email and draft replies for approval.

**Rule: Sevak never sends anything.** It only saves drafts. You review and send them yourself.
Gmail has no "drafts only" permission, so this is enforced in code: `sevak/gmail_client.py`
has no send function, and `tests/test_no_send.py` fails if one is ever added.

## Plan

1. App skeleton and Gmail personal inbox. (done)
2. Sort mail with Claude into "needs reply", "FYI", "ignore", with a one-line summary. (done)
3. Draft replies in your tone; approved drafts are saved to Gmail Drafts. (done)
4. Add Gmail business and Hotmail (Outlook). (done) Later: bills and social media.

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

### 4. Turn on Claude sorting

1. Either install the `ant` CLI and run `ant auth login` (no key needed), or create a key at https://platform.claude.com/settings/keys.
2. Add billing credit under **Billing** if asked (sorting a week of mail costs a few cents).
3. If you made a key, paste it in `.env` after `ANTHROPIC_API_KEY=`. With `ant auth login`, leave it blank.
4. Stop the app (Ctrl+C) and run `python -m sevak serve` again.

Each email is sent to Claude once; results are cached in `data/triage_cache.json`.

Tokens are stored in `data/` on your Mac only and are git-ignored.

## Add more accounts

### Another Gmail account (for example, Gmail business)

1. In Google Cloud Console, open **Google Auth Platform > Audience** and add the other address under **Test users**.
2. Run `python -m sevak connect business` and sign in with that account.
   If Google says your organization blocks the app, a Google Workspace admin must allow it under
   **Admin console > Security > API controls > App access control**.

### Hotmail / Outlook.com

Sevak asks Microsoft only for **Mail.ReadWrite** and **User.Read**, never **Mail.Send**, so Microsoft
itself blocks sending from this app.

1. Sign in to https://entra.microsoft.com with your Hotmail account (create a free Azure account if asked).
2. Go to **App registrations > New registration**.
   - Name: `Sevak`
   - Supported account types: **Personal Microsoft accounts only**
   - Redirect URI: platform **Public client/native (mobile & desktop)**, value `http://localhost`
   - Click **Register**.
3. Copy the **Application (client) ID** and paste it into `.env` after `OUTLOOK_CLIENT_ID=`.
4. Under **API permissions > Add a permission > Microsoft Graph > Delegated permissions**, add
   `Mail.ReadWrite` and `User.Read`. Do not add `Mail.Send`.
5. Run `python -m sevak connect-outlook hotmail` and sign in.

## Tests

```bash
pip install pytest
pytest
```
