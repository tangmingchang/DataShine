FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY services /app/services

RUN useradd -m -u 1000 mcpuser && chown -R mcpuser:mcpuser /app
USER mcpuser

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# MCP over stdio — keep interactive for client attachment
CMD ["python", "-m", "services.mcp_service.analyst_mcp.server"]
