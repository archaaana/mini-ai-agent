#!/bin/sh
# Starts the whole app with ONE command:   ./start.sh
#   1. the FastAPI "waiter"   -> http://localhost:8000  (runs in the background)
#   2. the Angular screen     -> http://localhost:4200  (open this one in your browser)
# Press Ctrl+C to stop both.

cd "$(dirname "$0")"                       # always run from the project folder
export PATH="/usr/local/bin:$PATH"         # where the Node.js installer puts node and npm
export NG_CLI_ANALYTICS=false              # don't stop to ask about sending usage data to Google

if [ ! -d frontend/node_modules ]; then
  echo "Installing Angular's packages (first time only)..."
  (cd frontend && npm install)
fi

echo "Starting the API on http://localhost:8000 ..."
.venv/bin/uvicorn api:app --reload --port 8000 &
API_PID=$!
trap 'kill $API_PID 2>/dev/null' EXIT INT TERM   # stop the API when this script stops

echo "Starting Angular on http://localhost:4200 ..."
cd frontend && npx ng serve --port 4200
