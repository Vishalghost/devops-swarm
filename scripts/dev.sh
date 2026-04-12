#!/usr/bin/env bash
# Local dev without docker — runs each component in a separate terminal.
set -e
(cd executor-go && go run ./cmd) &
(cd agents-py && pip install -r requirements.txt && uvicorn main:app --reload --port 8000) &
(cd control-ts && npm install && npm run dev) &
wait
