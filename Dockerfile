# ── Stage 1: Build React frontend ─────────────────────────────────────────────
FROM node:20-slim AS frontend-builder
WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci --prefer-offline

COPY frontend/ ./
# In production, API calls use relative /api path (same origin as FastAPI)
RUN npm run build

# ── Stage 2: Python backend + static frontend ─────────────────────────────────
FROM python:3.11-slim AS backend
WORKDIR /app/backend

# System deps for pandas/numpy
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./

# Embed the built React app so FastAPI can serve it
COPY --from=frontend-builder /app/frontend/dist /app/backend/static

# Ensure cache directory exists (yfinance universe cache)
RUN mkdir -p scanner/cache

ENV PYTHONPATH=/app/backend
ENV PORT=8000

EXPOSE 8000

# Railway injects $PORT at runtime
CMD uvicorn main:app --host 0.0.0.0 --port ${PORT}
