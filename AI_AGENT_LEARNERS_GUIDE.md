# 🎓 AI Job Agent: Learner's Guide (For Backend Engineers)

Welcome to the bridge between Backend and AI! This document explains how we built this agent and the design patterns used.

## 🏗️ 1. The Architecture (Pipeline Pattern)
In Backend Engineering, we love pipelines. This agent is a **linear pipeline**:
`Scrape ➡️ Deduplicate ➡️ Filter ➡️ Score ➡️ Notify`

- **Stateless Modules**: `scrapers.py`, `scorer.py`, and `notifier.py` are mostly stateless. They take input and return output.
- **Stateful Heart**: `agent.py` holds the state (the job list) and the connection to the Database (`seen_jobs.db`).

---

## 🤖 2. The AI Part (LangChain)
We use `LangChain` to talk to models like Gemini.
- **The Prompt**: Look at `scorer.py`. We don't just "search"—we give the AI a **System Persona** ("You are a technical recruiter") and specialized instructions.
- **Non-Deterministic Nature**: Unlike a SQL query, AI can return different answers for the same input. This is why we have a **Fallback System**.

---

## 🛠️ 3. The "AI Reliability" Pattern (Fallbacks)
You noticed the `404 NOT_FOUND` error. In traditional Backend, a 404 is a bug. In AI Engineering, it's often a **Service Disruption**.
- **Design Decision**: In `scorer.py`, we wrapped the AI call in a `try...except` block.
- **Keyword Fallback**: If the AI is down or the model name is wrong, we use **Keyword Matching**. This is a "Graceful Degradation" pattern—the user still gets their value (the jobs) even if the premium feature (AI Summaries) is offline.

---

## 📂 4. File-by-File Technical Breakdown

| File | Responsibility | Backend equivalent |
| :--- | :--- | :--- |
| `app.py` | CLI Entry Point | `main.go` or `index.ts` |
| `agent.py` | Orchestration | Controller / Service Layer |
| `scrapers.py` | Data Fetching | API Clients / Repository |
| `scorer.py` | AI / Logic | Rules Engine |
| `notifier.py` | External IO | Dispatcher / Mailer |
| `models.py` | Data Contracts | DTOs / Schemas |

---

## 💡 5. Pro-Tips for your AI Switch
1. **Environment Variables**: Use `.env` for everything. AI keys are expensive and should never be hardcoded.
2. **Context Windows**: Look at how I sliced the description in `scorer.py` (`[:1000]`). LLMs have limits on how much text they can read at once.
3. **Structured Data**: We use `JSON` for transitions between the AI and our Python code.

**Lead**, this is the foundation. You now have a working AI system that sends emails. Happy hacking!
