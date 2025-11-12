FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Installer uv (optionnel mais confortable) :contentReference[oaicite:8]{index=8}
RUN pip install --upgrade pip && pip install "mcp>=1.2.1" "httpx>=0.27.0" "uvicorn>=0.30.0" "starlette>=0.37.0"

COPY src ./src

# Exposé pour Coolify / OpenWebUI
EXPOSE 8000

CMD ["python", "-m", "uvicorn", "src.server:app", "--host", "0.0.0.0", "--port", "8000"]
