# Root Dockerfile — builds backend as a single deployable container
# Use this for platforms that expect a Dockerfile at the repo root (Railway, Fly.io, etc.)

FROM python:3.11-slim

WORKDIR /app

# Install backend dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend source
COPY backend/ .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
