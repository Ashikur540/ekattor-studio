#!/bin/bash
# Start the server.
#   ./run.sh                    -> demo engine (fast, no AI)
#   VIDEO_ENGINE=local ./run.sh -> real AI on this Mac
cd "$(dirname "$0")"
.venv/bin/uvicorn app.main:app --port 8000
