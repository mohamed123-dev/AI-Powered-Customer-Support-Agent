# Python base image
FROM python:3.11-slim

# System deps
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install deps
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy code
COPY app /app/app
COPY .env.docker /app/.env

# Expose port
EXPOSE 8000

# Start via gunicorn
CMD ["gunicorn", "app.main:create_app()", "-b", "0.0.0.0:8000", "-k", "gthread", "--threads", "4", "--timeout", "120"]
