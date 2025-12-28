FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency files
COPY pyproject.toml ./

# Install dependencies directly (not as editable)
RUN pip install --no-cache-dir -U pip && \
    pip install --no-cache-dir "fastapi>=0.110" "uvicorn[standard]>=0.27" \
    "httpx>=0.27" "sqlalchemy>=2.0" "asyncpg>=0.29" \
    "pydantic>=2.6" "pydantic-settings>=2.2" "greenlet>=3.0"

# Copy application code
COPY app/ ./app/

# Expose port
EXPOSE 8005

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8005"]

