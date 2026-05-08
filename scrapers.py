from __future__ import annotations
import os
import re
import requests
import json
import csv
from datetime import datetime, timedelta
from pathlib import Path
from models import Job

def fetch_jobs(source: str, query_terms: list[str], limit: int = 50) -> list[Job]:
    source = source.strip().lower()
    if source == "linkedin":
        path = os.getenv("LINKEDIN_INPUT_FILE") or ""
        return load_linkedin_from_file(path, limit=limit) if path else []
    if source == "remoteok":
        return _fetch_remoteok(query_terms, limit)
    if source == "remotive":
        return _fetch_remotive(query_terms, limit)
    return []

def _keyword_filter(jobs: list[Job], query_terms: list[str]) -> list[Job]:
    if not query_terms: return jobs
    pattern = re.compile("|".join(re.escape(q.strip().lower()) for q in query_terms if q.strip()), re.IGNORECASE)
    return [j for j in jobs if pattern.search(f"{j.title} {j.company} {j.description} {' '.join(j.tags or [])}")]

def _fetch_remoteok(query_terms: list[str], limit: int) -> list[Job]:
    resp = requests.get("https://remoteok.com/api", headers={"User-Agent": "ai-job-agent/2.0"}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, list): return []
    jobs = []
    for item in data[1:]:  # First item is metadata
        if len(jobs) >= limit: break
        pub_date = None
        if item.get("date"):
            try: pub_date = datetime.fromisoformat(item["date"].replace("Z", "+00:00"))
            except: pass
        jobs.append(Job(
            source="remoteok",
            source_id=str(item.get("id")),
            title=str(item.get("position") or ""),
            company=item.get("company"),
            location=item.get("location"),
            url=item.get("url"),
            description=item.get("description"),
            tags=item.get("tags"),
            published_at=pub_date
        ))
    return _keyword_filter(jobs, query_terms)

def _fetch_remotive(query_terms: list[str], limit: int) -> list[Job]:
    all_jobs = []
    seen_ids = set()
    # If no query terms, fetch all
    search_terms = query_terms if query_terms else [""]
    for term in search_terms:
        params = {"search": term} if term else {}
        try:
            resp = requests.get("https://remotive.com/api/remote-jobs", params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            for item in data.get("jobs", []):
                jid = str(item.get("id"))
                if jid in seen_ids: continue
                seen_ids.add(jid)
                pub_date = None
                if item.get("publication_date"):
                    try: pub_date = datetime.fromisoformat(item["publication_date"].replace("Z", "+00:00"))
                    except: pass
                all_jobs.append(Job(
                    source="remotive",
                    source_id=jid,
                    title=str(item.get("title") or ""),
                    company=item.get("company_name"),
                    location=item.get("candidate_required_location"),
                    url=item.get("url"),
                    description=item.get("description"),
                    tags=item.get("tags"),
                    published_at=pub_date
                ))
                if len(all_jobs) >= limit: break
        except Exception as e:
            print(f"[scrapers] Remotive error for '{term}': {e}")
        if len(all_jobs) >= limit: break
    return _keyword_filter(all_jobs, query_terms)

def load_linkedin_from_file(path: str, limit: int) -> list[Job]:
    p = Path(path).expanduser()
    if not p.exists(): return []
    out = []
    with p.open(encoding="utf-8") as f:
        if p.suffix.lower() == ".csv":
            reader = csv.DictReader(f)
            for row in reader:
                out.append(_linkedin_row_to_job(row))
        else: # JSON/JSONL
            for line in f:
                try: row = json.loads(line); out.append(_linkedin_row_to_job(row))
                except: continue
    return [j for j in out if j][:limit]

def _linkedin_row_to_job(item: dict) -> Job | None:
    url = item.get("url") or item.get("job_url") or ""
    if not url: return None
    return Job(
        source="linkedin",
        source_id=str(item.get("id") or url),
        title=item.get("title") or "",
        company=item.get("company") or item.get("company_name"),
        location=item.get("location"),
        url=url,
        description=item.get("description") or item.get("desc")
    )
