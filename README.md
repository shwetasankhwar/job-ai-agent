# AI Job Agent

Fetches AI/ML/GenAI developer jobs from a couple of public job APIs, optionally uses ChatGPT to rank relevance, stores seen jobs in SQLite, and notifies you (console/Slack/Telegram/Email).

## Architecture

LinkedIn (from your export file) + RemoteOK API + Remotive API  
→ Code Dedup (URL + title/company + similarity)  
→ LLM Dedup + Scoring (strict JSON prompt)  
→ Top N Selection  
→ Notification (no redundancy)

Workflow details: see `docs/WORKFLOW.md`.

## Quickstart

1) Create a virtualenv and install deps:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2) Configure:

```bash
cp .env.example .env
```

3) Run once:

```bash
python app.py --once
```

4) Run continuously (every 60 minutes):

```bash
python app.py --watch --interval-min 60
```

## Notes

- If `OPENAI_API_KEY` is not set, the agent falls back to keyword filtering (no ChatGPT ranking).
- Seen jobs are stored in `data/seen_jobs.db`.

## Email via Google Cloud Console (Gmail API)

If you don’t want SMTP, you can send alerts using the Gmail API:

1) In Google Cloud Console:
   - Create a project
   - Enable **Gmail API**
   - Configure **OAuth consent screen**
   - Create **OAuth Client ID** (Application type: Desktop app)
   - Download the JSON credentials file

2) In `.env`:
   - Set `NOTIFIERS=gmail`
   - Set `GMAIL_CREDENTIALS_FILE=/full/path/to/client_secret.json`
   - Set `GMAIL_FROM=yourgmail@gmail.com`
   - Set `GMAIL_TO=yourgmail@gmail.com` (comma-separated for multiple)

3) First run will open a browser to authorize and will save a refresh token to `data/gmail_token.json`.
   - If you see `ModuleNotFoundError: No module named 'google'`, install deps: `pip install -r requirements.txt`.

Tip: to force Gmail OAuth and send a test email, run `python app.py --gmail-test-email`.
