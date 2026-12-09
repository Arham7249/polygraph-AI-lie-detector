FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY polygraph_mcp ./polygraph_mcp
COPY demo_suite ./demo_suite

RUN pip install . \
    && useradd --create-home --uid 10001 polygraph \
    && chown -R polygraph:polygraph /app
USER polygraph

EXPOSE 8000 8001

# Public hosts inject $PORT; default to 8000 for local/compose runs.
CMD ["sh", "-c", "exec uvicorn polygraph_mcp.api:app --host 0.0.0.0 --port ${PORT:-8000}"]
