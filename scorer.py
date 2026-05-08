from __future__ import annotations
import json
from typing import List
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from models import Job, ScoredJob

def score_jobs(jobs: list[Job], settings) -> list[ScoredJob]:
    if not jobs: return []
    
    # Prioritize Gemini
    llm = None
    if settings.gemini_api_key:
        llm = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.gemini_api_key,
            temperature=0
        )
    elif settings.openai_api_key:
        llm = ChatOpenAI(
            model=settings.openai_model,
            openai_api_key=settings.openai_api_key,
            temperature=0
        )

    if not llm:
        print("[scorer] No LLM keys found. Falling back to keyword scoring.")
        return _keyword_fallback(jobs, settings)

    payload = []
    for i, job in enumerate(jobs):
        payload.append(f"ID: j{i}\nTitle: {job.title}\nCompany: {job.company}\nDesc: {(job.description or '')[:1000]}")

    prompt_text = (
        "You are a technical recruiter. Rate these jobs from 0-100 for a Software/AI Engineer (0-3 yrs exp).\n"
        "Return a JSON object with a list 'jobs' containing objects with: id, score, reason, summary, skills.\n"
        f"Jobs to rank:\n{chr(10).join(payload)}"
    )

    try:
        # Standard invoke (more compatible than with_structured_output)
        raw_res = llm.invoke(prompt_text)
        content = str(raw_res.content)
        # Cleanup markdown
        content = content.replace("```json", "").replace("```", "").strip()
        data = json.loads(content)
        
        out = []
        id_to_job = {f"j{i}": j for i, j in enumerate(jobs)}
        for item in data.get("jobs", []):
            jid = item.get("id")
            if jid in id_to_job:
                out.append(ScoredJob(
                    job=id_to_job[jid],
                    score=int(item.get("score", 0)),
                    reason=item.get("reason", ""),
                    summary=item.get("summary", ""),
                    skills=item.get("skills", [])
                ))
        return out
    except Exception as e:
        print(f"[scorer] LLM failed for model '{settings.gemini_model}': {e}")
        return _keyword_fallback(jobs, settings)

def _keyword_fallback(jobs: list[Job], settings) -> list[ScoredJob]:
    print("[scorer] Using keyword scoring fallback.")
    out = []
    for j in jobs:
        score = 50
        text = f"{j.title} {j.company} {j.description} {' '.join(j.tags or [])}".lower()
        if any(q.lower() in text for q in settings.job_query):
            score = 85
        out.append(ScoredJob(j, score, "Fallback: Keyword match", f"Role at {j.company}", j.tags or []))
    return out
