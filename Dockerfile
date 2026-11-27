FROM node:22-bookworm-slim AS frontend
WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libgl1 libglu1-mesa libxrender1 libxext6 libsm6 libgeos-c1v5 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY backend/requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-ml.txt
COPY backend/ ./
COPY --from=frontend /frontend/dist /frontend/dist
RUN python scripts/download_assets.py --models --dfine --dfine-nano --footage
ENV SIGNALIQ_DATA_DIR=/app/data PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=30s --start-period=60s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/docs',timeout=5)" || exit 1
CMD ["python","-m","uvicorn","app.main:app","--host","0.0.0.0","--port","8000","--workers","1"]
