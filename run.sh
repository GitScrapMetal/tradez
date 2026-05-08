#!/bin/bash
# Run SwingScanner React app: backend (API) + frontend (browser UI)
# Usage: ./run.sh

set -e
cd "$(dirname "$0")"

echo "=== Starting Backend (API on http://localhost:8000) ==="
cd backend
PYTHONPATH=. .venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!
cd ..

# Wait for backend to be ready
sleep 3

echo ""
echo "=== Starting Frontend (opens browser at http://localhost:5173) ==="
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "Backend PID: $BACKEND_PID | Frontend PID: $FRONTEND_PID"
echo "Press Ctrl+C to stop both."
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
