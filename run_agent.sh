#!/bin/bash

# ==============================================================================
# AI Job Agent - Cron Wrapper Script
# ==============================================================================
# This script is designed to be run by cron. It ensures that the absolute
# path is used, the virtual environment is activated, and output is captured.

# 1. Configuration
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG_DIR="${PROJECT_DIR}/logs"
LOG_FILE="${LOG_DIR}/jobs.log"
TIMESTAMP=$(date "+%Y-%m-%d %H:%M:%S")

# 2. Setup Environment
cd "${PROJECT_DIR}" || exit 1
mkdir -p "${LOG_DIR}"

# 3. Execution
echo "--------------------------------------------------" >> "${LOG_FILE}"
echo "[${TIMESTAMP}] Starting AI Job Agent Scan..." >> "${LOG_FILE}"

# Use absolute path to the virtual environment python interpreter
source "${PROJECT_DIR}/venv/bin/activate"

# Run the agent (use --once for a single pass)
python3 "${PROJECT_DIR}/app.py" --once >> "${LOG_FILE}" 2>&1

echo "[$(date "+%Y-%m-%d %H:%M:%S")] Scan Complete." >> "${LOG_FILE}"
echo "--------------------------------------------------" >> "${LOG_FILE}"
