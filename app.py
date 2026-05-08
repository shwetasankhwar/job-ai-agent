from __future__ import annotations
import argparse
import os
import json
from dotenv import load_dotenv
from agent import JobAgent, Settings

def main():
    load_dotenv()
    p = argparse.ArgumentParser(description="AI Job Search Agent (v2)")
    p.add_argument("--once", action="store_true", help="Run once and exit")
    p.add_argument("--json", action="store_true", help="Output results as JSON")
    p.add_argument("--reset-seen", action="store_true", help="Reset the seen jobs database")
    args = p.parse_args()

    if args.reset_seen:
        path = os.getenv("SEEN_JOBS_DB", "data/seen_jobs.db")
        if os.path.exists(path):
            os.remove(path)
            print(f"Reset database: {path}")

    settings = Settings.from_env()
    agent = JobAgent(settings, enable_notifications=not args.json)
    matched = agent.run_once()

    if args.json:
        out = []
        for sj in matched:
            out.append({
                "title": sj.job.title,
                "company": sj.job.company,
                "location": sj.job.location,
                "posted_date": sj.job.published_at.isoformat() if sj.job.published_at else "N/A",
                "job_link": sj.job.url,
                "score": sj.score,
                "summary": sj.summary,
                "skills": sj.skills
            })
        print(json.dumps(out, indent=2))

if __name__ == "__main__":
    main()
