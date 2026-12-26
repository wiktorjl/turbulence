#!/usr/bin/env bash
# Generate daily turbulence chart PNG
# Intended to run via cron on weekdays at 1:15 PM PST (21:15 UTC)

set -euo pipefail

VENV="/home/seed/code/turbulence/.venv/bin/activate"
OUTPUT_DIR="/home/seed/code/turbulence/charts"
DATE=$(date +%Y-%m-%d)
LOG_FILE="${OUTPUT_DIR}/generate_chart.log"

# Log unhandled errors before exiting
on_error() {
  local code=$?
  trap - ERR
  echo "[${DATE} $(date +%H:%M:%S)] ERROR: run failed at line $1 (exit ${code})" >> "$LOG_FILE" || true
}
trap 'on_error $LINENO' ERR

mkdir -p "$OUTPUT_DIR"

source "$VENV"

echo "[${DATE} $(date +%H:%M:%S)] Starting chart generation" >> "$LOG_FILE"

# Fetch latest data then generate YTD chart
turbulence fetch-data >> "$LOG_FILE" 2>&1
turbulence compute >> "$LOG_FILE" 2>&1
# Early in January there may be no rows for this year yet, so fall back to 3 months
if ! turbulence chart --ytd --output "${OUTPUT_DIR}/turbulence_${DATE}.png" >> "$LOG_FILE" 2>&1; then
  echo "[${DATE} $(date +%H:%M:%S)] YTD chart failed, falling back to last 3 months" >> "$LOG_FILE"
  turbulence chart --last-3m --output "${OUTPUT_DIR}/turbulence_${DATE}.png" >> "$LOG_FILE" 2>&1
fi

# Also maintain a "latest" symlink
ln -sf "turbulence_${DATE}.png" "${OUTPUT_DIR}/turbulence_latest.png"

echo "[${DATE} $(date +%H:%M:%S)] Chart saved to ${OUTPUT_DIR}/turbulence_${DATE}.png" >> "$LOG_FILE"
