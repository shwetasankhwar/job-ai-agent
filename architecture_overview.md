# AI Job Agent Architecture (v2)

As a Backend Engineer moving into AI, here is the architectural breakdown of how this system functions.

## 🔄 Core Loop (The Workflow)
The agent follows a linear pipeline architecture:

1. **Extraction (Scraping)**:
   - Module: `scrapers.py`
   - Action: Hits public APIs or web pages (RemoteOK, Remotive).
   - Result: A list of raw `Job` objects (Title, Company, URL).

2. **Deduplication (Persistence)**:
   - Module: `agent.py` + `data/seen_jobs.db`
   - Action: Hashes and checks each job against a local SQLite database.
   - Result: Only "fresh" jobs that you haven't seen in previous runs stay in the list.

3. **Filtering**:
   - Module: `utils.py`
   - Action: Performs date math to drop anything older than `RECENT_DAYS` (30 days).

4. **Intelligence (Scoring)**:
   - Module: `scorer.py`
   - Action: 
     - **Primary**: Connects to an LLM (Gemini or OpenAI). It "talks" to the AI by sending job details and asking for a 0-100 score + summary.
     - **Fallback**: If the LLM connection fails (like the 404 error we saw), it switches to **Keyword Regex**. It looks for words like "Software Engineer" or "Backend" in the title.
   - Result: `ScoredJob` objects with AI-generated context.

5. **Notification**:
   - Module: `notifier.py`
   - Action: Formats the results into an email and connects to `smtp.gmail.com` using your **App Password**.
   - Result: You get an alert on your phone.

## 🛠️ Technology Stack
- **LangChain**: Orchestrates the "conversation" with the LLM.
- **Pydantic**: Used for data validation and ensuring the JSON structure is correct.
- **SQLite**: A lightweight, file-based database.
- **SMTP**: The standard protocol for sending emails.

## 🧩 Why the "404 Error"?
In AI engineering, API versioning is tricky. Most libraries default to a "Beta" endpoint (v1beta). If your specific API key or region isn't invited to that beta "door," the server returns a 404. Our **Fallback Pattern** ensures that your backend loop remains unbroken even if the AI service goes down.
