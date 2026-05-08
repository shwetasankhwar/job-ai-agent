# 🚀 AI Job Agent Deployment Guide (DevOps)

Since you are a lead engineer, this guide focuses on **Production-Ready Scheduling** using standard DevOps patterns.

## 🛠️ 1. The Wrapper Strategy
We use a shell wrapper (`run_agent.sh`) instead of putting the complex python command directly into cron. This handles:
- **CWD Resolution**: Ensures relative paths in the code work.
- **Environment Isolation**: Activates the `.venv` correctly.
- **Centralized Logging**: Captures both `stdout` and `stderr`.

### The Script: `run_agent.sh`
I have already created this file in your root directory.
Location: `/Users/shwetasankhwar/ai-job-agent/run_agent.sh`

---

## ⏰ 2. Configuring Cron
To run the agent every day at **9:00 AM**, follow these steps:

1.  Open your crontab editor:
    ```bash
    crontab -e
    ```
2.  Add the following line at the bottom (using absolute paths):
    ```cron
    0 9 * * * /path/to/ai-job-agent/run_agent.sh
    ```
3.  Save and exit (`:wq` in vim).

---

## 📝 3. Logging & Debugging
Your logs are stored in:
`/path/to/ai-job-agent/logs/jobs.log`

### Example Log Output:
```text
--------------------------------------------------
[2026-04-13 09:00:01] Starting AI Job Agent Scan...
--- AI Job Agent Run ---
Scraping remoteok...
  Found 5 jobs.
Scoring 5 jobs...
  3 jobs matched criteria.
Sending notifications...
[2026-04-13 09:01:15] Scan Complete.
--------------------------------------------------
```

### Common Issues:
- **PATH Issues**: Cron has a minimal path. If your script uses a global tool (like `git` or `sqlite3`), use the absolute path (e.g., `/usr/bin/git`).
- **Permissions**: Ensure the script is executable: `chmod +x run_agent.sh`.
- **Mailing**: If cron itself tries to mail you errors, it might fail. Redirecting `2>&1` to a log file prevents this noise and keeps error logs accessible.

---

## 🧠 4. Robust Alternative: Systemd Timers
(For Linux/Ubuntu users)
If you move this to a Linux server, **Systemd Timers** are superior to Cron because:
- They log directly to `journalctl`.
- They have better dependency management (ensure network is up first).
- They handle "catch-up" if the machine was off during the scheduled time.

---

## ✅ 5. Manual Testing
Before leaving it to cron, verify the wrapper works perfectly:
```bash
./run_agent.sh
tail -f logs/jobs.log
```

**Lead**, your agent is now ready for autonomous operation.
