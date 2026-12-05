
# DocShield AI — Backend & Worker Dockerfile

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libgl1 \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY backend/requirements.txt /app/backend/requirements.txt

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r /app/backend/requirements.txt && \
    pip install --no-cache-dir "psycopg[binary]>=3.1.18"

# Verify PostgreSQL driver installation
RUN python -c "import psycopg; print('Psycopg installed:', psycopg.__version__)"

# Copy application code
COPY backend /app/backend
COPY ai /app/ai
COPY reports /app/reports
COPY .env.example /app/.env.example

# Create storage directories
RUN mkdir -p \
    /app/storage/uploads \
    /app/storage/reports \
    /app/storage/artifacts \
    /app/storage/temp

EXPOSE 8000

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
