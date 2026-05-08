from __future__ import annotations
import base64
import os
from email.mime.text import MIMEText
import requests
from models import ScoredJob
from utils import csv_list

class ConsoleNotifier:
    def notify(self, jobs: list[ScoredJob], title: str) -> None:
        if not jobs: return
        print(f"\n--- {title} ({len(jobs)} matches) ---")
        for sj in jobs:
            print(f"[{sj.score}] {sj.job.title} @ {sj.job.company or 'N/A'}")
            print(f"  Url: {sj.job.url}")
            print(f"  Skills: {', '.join(sj.skills)}")
            print(f"  Summary: {sj.summary}\n")

class GmailApiNotifier:
    def __init__(self, credentials_file: str, token_file: str, sender: str, recipients: list[str]):
        self.credentials_file, self.token_file, self.sender, self.recipients = credentials_file, token_file, sender, recipients

    def _get_service(self):
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        scopes = ["https://www.googleapis.com/auth/gmail.send"]
        creds = None
        if os.path.exists(self.token_file):
            creds = Credentials.from_authorized_user_file(self.token_file, scopes=scopes)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token: creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(self.credentials_file, scopes=scopes)
                creds = flow.run_local_server(port=0)
            with open(self.token_file, "w") as f: f.write(creds.to_json())
        return build("gmail", "v1", credentials=creds)

    def notify(self, jobs: list[ScoredJob], title: str) -> None:
        if not jobs: return
        body = f"{title} ({len(jobs)} new roles)\n\n"
        for sj in jobs:
            body += f"[{sj.score}] {sj.job.title} at {sj.job.company}\n"
            body += f"Skills: {', '.join(sj.skills)}\n"
            body += f"Summary: {sj.summary}\n"
            body += f"Link: {sj.job.url}\n\n"
        
        msg = MIMEText(body)
        msg["to"], msg["from"], msg["subject"] = ", ".join(self.recipients), self.sender, f"{title} ({len(jobs)} new)"
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
        self._get_service().users().messages().send(userId="me", body={"raw": raw}).execute()

class SmtpNotifier:
    def __init__(self, host: str, port: int, username: str, password: str, use_tls: bool, sender: str, recipients: list[str]):
        self.host, self.port = host, port
        self.username, self.password = (username or "").strip(), (password or "").strip()
        self.use_tls, self.sender, self.recipients = use_tls, (sender or "").strip(), recipients

    def notify(self, jobs: list[ScoredJob], title: str) -> None:
        import smtplib
        if not jobs: return
        body = f"{title}\n\n"
        for sj in jobs:
            body += f"[{sj.score}] {sj.job.title} at {sj.job.company}\nLink: {sj.job.url}\n\n"
        
        msg = MIMEText(body)
        msg["Subject"] = title
        msg["From"], msg["To"] = self.sender, ", ".join(self.recipients)
        
        with smtplib.SMTP(self.host, self.port) as server:
            if self.use_tls: server.starttls()
            if self.username: server.login(self.username, self.password)
            server.send_message(msg)

def build_notifiers(settings) -> list[object]:
    names = [n.strip().lower() for n in settings.notifiers if n.strip()] or ["console"]
    out = []
    for name in names:
        if name == "console": out.append(ConsoleNotifier())
        elif name == "gmail" and os.getenv("GMAIL_CREDENTIALS_FILE"):
            out.append(GmailApiNotifier(
                os.getenv("GMAIL_CREDENTIALS_FILE"), 
                os.getenv("GMAIL_TOKEN_FILE", "data/gmail_token.json"), 
                os.getenv("GMAIL_FROM"), 
                csv_list("GMAIL_TO", "")
            ))
        elif name == "email" and os.getenv("SMTP_HOST"):
            out.append(SmtpNotifier(
                os.getenv("SMTP_HOST"),
                int(os.getenv("SMTP_PORT", "587")),
                os.getenv("SMTP_USERNAME"),
                os.getenv("SMTP_PASSWORD"),
                os.getenv("SMTP_USE_TLS", "true").lower() == "true",
                os.getenv("EMAIL_FROM") or os.getenv("SMTP_USERNAME"),
                csv_list("EMAIL_TO", "")
            ))
    return out
