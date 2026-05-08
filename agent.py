from __future__ import annotations
import os
import sqlite3
import time
from datetime import datetime
from dataclasses import dataclass
from models import Job, ScoredJob
from scrapers import fetch_jobs
from scorer import score_jobs
from notifier import build_notifiers
from utils import (
    csv_list,
    dedupe_jobs,
    filter_recent_jobs,
    diversify_scored_jobs,
    int_env,
    job_fingerprints
)

@dataclass
class Settings:
    openai_api_key: str | None
    openai_model: str
    gemini_api_key: str | None
    gemini_model: str
    job_query: list[str]
    job_sources: list[str]
    max_jobs_per_run: int
    min_openai_score: int
    max_alert_jobs: int
    recent_days: int
    drop_undated: bool
    notifiers: list[str]
    seen_jobs_db: str

    @staticmethod
    def from_env() -> Settings:
        def bool_env(name, default):
            raw = os.getenv(name)
            return raw.strip().lower() in {"1", "true", "yes", "on"} if raw else default
        return Settings(
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            gemini_api_key=os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-1.5-flash-latest"),
            job_query=csv_list("JOB_QUERY", "Software Engineer, Backend Developer, Frontend Developer, Full Stack Developer, AI Engineer, Machine Learning Engineer, Data Engineer"),
            job_sources=csv_list("JOB_SOURCES", "remoteok,remotive,linkedin"),
            max_jobs_per_run=int_env("MAX_JOBS_PER_RUN", 50),
            min_openai_score=int_env("MIN_OPENAI_SCORE", 70),
            max_alert_jobs=int_env("MAX_ALERT_JOBS", 10),
            recent_days=int_env("RECENT_DAYS", 7),
            drop_undated=bool_env("DROP_UNDATED", False),
            notifiers=csv_list("NOTIFIERS", "console"),
            seen_jobs_db=os.getenv("SEEN_JOBS_DB", "data/seen_jobs.db")
        )

class SeenJobsStore:
    def __init__(self, db_path: str):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS seen_jobs (key TEXT PRIMARY KEY, ts INTEGER)")

    def is_seen(self, job: Job) -> bool:
        keys = job_fingerprints(job)
        if not keys: return False
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute(f"SELECT 1 FROM seen_jobs WHERE key IN ({','.join('?'*len(keys))})", tuple(keys))
            return cur.fetchone() is not None

    def mark_seen(self, job: Job):
        keys = job_fingerprints(job)
        if not keys: return
        with sqlite3.connect(self.db_path) as conn:
            conn.executemany("INSERT OR IGNORE INTO seen_jobs VALUES (?, ?)", [(k, int(time.time())) for k in keys])

class JobAgent:
    def __init__(self, settings: Settings, enable_notifications=True, mark_seen=True):
        self.settings = settings
        self.store = SeenJobsStore(settings.seen_jobs_db)
        self.enable_notifications = enable_notifications
        self.mark_seen = mark_seen
        self._notifiers = build_notifiers(settings) if enable_notifications else []

    def run_once(self) -> list[ScoredJob]:
        print(f"\n--- AI Job Agent Run ({datetime.now().strftime('%H:%M:%S')}) ---")
        all_jobs = []
        for src in self.settings.job_sources:
            print(f"Scraping {src}...")
            try:
                jobs = fetch_jobs(src, self.settings.job_query, self.settings.max_jobs_per_run)
                print(f"  Found {len(jobs)} jobs.")
                all_jobs.extend(jobs)
            except Exception as e:
                print(f"  Error: {e}")

        if not all_jobs: return []

        print("Filtering...")
        unique = dedupe_jobs(all_jobs)
        recent = filter_recent_jobs(unique, days=self.settings.recent_days, drop_undated=self.settings.drop_undated)
        fresh = [j for j in recent if not self.store.is_seen(j)]
        print(f"  {len(fresh)} new jobs found.")

        if not fresh: return []

        print(f"Scoring {len(fresh)} jobs...")
        scored = score_jobs(fresh, self.settings)
        matched = [sj for sj in scored if sj.score >= self.settings.min_openai_score]
        alerts = diversify_scored_jobs(matched)[:self.settings.max_alert_jobs]
        print(f"  {len(alerts)} jobs matched criteria.")

        if self.mark_seen:
            for sj in scored: self.store.mark_seen(sj.job)

        if alerts and self.enable_notifications:
            print("Sending notifications...")
            for n in self._notifiers: n.notify(alerts, "AI Job Agent Alerts")
            
        return alerts
