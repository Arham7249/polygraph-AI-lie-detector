FROM python:3.13-slim

WORKDIR /app

COPY pyproject.toml ./
COPY polygraph_mcp ./polygraph_mcp
COPY demo_suite ./demo_suite

RUN pip install --no-cache-dir -e .

EXPOSE 8000 8001
