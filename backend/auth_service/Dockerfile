FROM python:3.11-slim

WORKDIR /app
COPY pyproject.toml /app/pyproject.toml

RUN pip install --no-cache-dir -U pip && \
    pip install --no-cache-dir "fastapi>=0.110" "uvicorn[standard]>=0.27" \
    "httpx>=0.27" "sqlalchemy>=2.0" "asyncpg>=0.29" "python-dotenv>=1.0" \
    "cryptography>=42.0" "pydantic>=2.6" "pydantic-settings>=2.2"

COPY app /app/app

EXPOSE 8001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
