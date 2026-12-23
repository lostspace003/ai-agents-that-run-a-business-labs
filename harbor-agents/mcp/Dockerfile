# Harbor MCP server for Azure Container Apps. Build context = repo root (common/ and data/ are copied in).
FROM python:3.13-slim
WORKDIR /app
COPY mcp/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY common/ common/
COPY data/ data/
COPY mcp/ mcp/
ENV HOST=0.0.0.0 PORT=8000 PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["python", "-m", "mcp.server"]
