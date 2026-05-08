from __future__ import annotations
import hashlib
import re
from datetime import datetime
from difflib import SequenceMatcher
from urllib.parse import parse_qs, urlparse
import os
from models import Job, ScoredJob

def csv_list(name: str, default: str) -> list[str]:
    raw = os.getenv(name, default)
    parts = [p.strip() for p in raw.split(",")]
    return [p for p in parts if p]

def int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default

_WS_RE = re.compile(r"\s+")
_TOKEN_RE = re.compile(r"[a-z0-9]+")

def normalize_text(text: str | None) -> str:
    if not text:
        return ""
    return _WS_RE.sub(" ", text.strip().lower())

def normalize_title(title: str | None) -> str:
    t = normalize_text(title)
    t = re.sub(r"\([^)]*\)", " ", t)
    t = re.sub(r"\[[^\]]*\]", " ", t)
    t = _WS_RE.sub(" ", t).strip()
    return t

def normalize_company(company: str | None) -> str:
    c = normalize_text(company)
    c = c.replace("inc.", "inc").replace("ltd.", "ltd").replace("llc.", "llc")
    c = _WS_RE.sub(" ", c).strip()
    return c

def role_key(title: str | None) -> str:
    t = normalize_title(title)
    t = re.sub(r"\b(senior|sr|jr|junior|lead|staff|principal|intern|contract)\b", " ", t)
    t = re.sub(r"\b(remote|hybrid|onsite|on-site)\b", " ", t)
    t = _WS_RE.sub(" ", t).strip()
    return t

def _tokens(text: str) -> set[str]:
    return set(_TOKEN_RE.findall(text))

def jaccard_similarity(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0

def _description_tokens(job: Job) -> set[str]:
    text = " ".join([normalize_title(job.title), normalize_text(job.description), " ".join(job.tags or [])])
    return _tokens(text)

def description_similarity(a: Job, b: Job) -> float:
    return jaccard_similarity(_description_tokens(a), _description_tokens(b))

_LINKEDIN_JOBID_PATH_RE = re.compile(r"/jobs/view/(\d+)")

def canonical_linkedin_url(url: str) -> str:
    raw = (url or "").strip()
    if not raw:
        return ""
    try:
        parsed = urlparse(raw)
    except Exception:
        return raw
    path = parsed.path or ""
    job_id = None
    m = _LINKEDIN_JOBID_PATH_RE.search(path)
    if m:
        job_id = m.group(1)
    else:
        qs = parse_qs(parsed.query or "")
        for key in ("currentJobId", "jobId", "currentjobid", "jobid"):
            vals = qs.get(key)
            if vals and vals[0].isdigit():
                job_id = vals[0]
                break
    if job_id:
        return f"https://www.linkedin.com/jobs/view/{job_id}/"
    return raw.rstrip("/") + "/"

def canonical_url_for_job(job: Job) -> str:
    if not job.url:
        return ""
    url = job.url.strip()
    if (job.source or "").lower() == "linkedin" or "linkedin.com" in url.lower():
        return canonical_linkedin_url(url)
    try:
        p = urlparse(url)
        scheme = p.scheme or "https"
        host = (p.netloc or "").lower()
        path = p.path or ""
        return f"{scheme}://{host}{path}".rstrip("/") + "/"
    except Exception:
        return url

def _title_similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(a=a, b=b).ratio()

def is_duplicate(a: Job, b: Job) -> bool:
    a_url = canonical_url_for_job(a)
    b_url = canonical_url_for_job(b)
    if a_url and b_url and a_url == b_url:
        return True
    if normalize_title(a.title) and normalize_title(a.title) == normalize_title(b.title):
        if normalize_company(a.company) and normalize_company(a.company) == normalize_company(b.company):
            return True
    if description_similarity(a, b) >= 0.90:
        return True
    return False

def job_quality(job: Job) -> int:
    desc_len = len(job.description or "")
    tags_bonus = 50 if (job.tags and len(job.tags) >= 3) else (20 if job.tags else 0)
    company_bonus = 10 if job.company else 0
    recency_bonus = 0
    if job.published_at:
        age_s = max(0, int((datetime.now(tz=job.published_at.tzinfo) - job.published_at).total_seconds()))
        recency_bonus = max(0, 7 * 24 * 3600 - age_s) // 3600
    return min(2000, desc_len) + tags_bonus + company_bonus + int(recency_bonus)

def filter_recent_jobs(jobs: list[Job], *, days: int = 7, drop_undated: bool = True) -> list[Job]:
    if not jobs or days <= 0:
        return jobs
    now = datetime.now().astimezone()
    cutoff = now.timestamp() - (days * 24 * 3600)
    out: list[Job] = []
    for job in jobs:
        if job.published_at is None:
            if not drop_undated:
                out.append(job)
            continue
        published = job.published_at
        if published.tzinfo is None:
            published = published.replace(tzinfo=now.tzinfo)
        if published.timestamp() >= cutoff:
            out.append(job)
    return out

def job_fingerprints(job: Job) -> list[str]:
    keys: list[str] = []
    url = canonical_url_for_job(job)
    if url:
        keys.append(f"url:{url}")
    title = normalize_title(job.title)
    company = normalize_company(job.company)
    if title and company:
        raw = f"{title}|{company}".encode("utf-8", errors="ignore")
        keys.append(f"tc:{hashlib.sha1(raw).hexdigest()}")
    desc = normalize_text(job.description)
    if desc:
        raw = desc[:5000].encode("utf-8", errors="ignore")
        keys.append(f"desc:{hashlib.sha1(raw).hexdigest()}")
    return list(dict.fromkeys(keys))

def dedupe_jobs(jobs: list[Job]) -> list[Job]:
    if not jobs:
        return []
    by_url: dict[str, Job] = {}
    no_url: list[Job] = []
    for job in jobs:
        url = canonical_url_for_job(job)
        if url:
            cur = by_url.get(url)
            if not cur or job_quality(job) > job_quality(cur):
                by_url[url] = job
        else:
            no_url.append(job)
    candidates = list(by_url.values()) + no_url
    kept: list[Job] = []
    for job in sorted(candidates, key=job_quality, reverse=True):
        duplicate = False
        for existing in kept:
            if is_duplicate(job, existing):
                duplicate = True
                break
        if not duplicate:
            kept.append(job)
    return kept

def diversify_scored_jobs(scored: list[ScoredJob]) -> list[ScoredJob]:
    if not scored:
        return []
    picked: list[ScoredJob] = []
    by_company: dict[str, list[ScoredJob]] = {}
    for sj in sorted(scored, key=lambda x: (x.score, job_quality(x.job)), reverse=True):
        comp = normalize_company(sj.job.company) or ""
        title_bucket = role_key(sj.job.title)
        if comp and comp in by_company:
            existing = by_company[comp]
            too_similar = False
            for ex in existing:
                if role_key(ex.job.title) == title_bucket or description_similarity(ex.job, sj.job) >= 0.65:
                    too_similar = True
                    break
            if too_similar:
                continue
        picked.append(sj)
        if comp:
            by_company.setdefault(comp, []).append(sj)
    return picked
