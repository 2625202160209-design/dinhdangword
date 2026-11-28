# Stage 1: Build React + Tailwind SPA into /app/backend/static
FROM node:22-alpine AS frontend-build
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: Python FastAPI + LibreOffice Headless + Font Substitution
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MALLOC_ARENA_MAX=2 \
    SAL_USE_VCLPLUGIN=svp \
    OMP_NUM_THREADS=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    libreoffice-writer \
    libreoffice-common \
    python3-uno \
    fonts-liberation \
    fonts-liberation2 \
    fonts-dejavu-core \
    fontconfig \
    && rm -rf /var/lib/apt/lists/*

COPY fonts.conf /etc/fonts/local.conf
RUN fc-cache -fv

# Create non-root UID 1000 user required by Hugging Face Spaces Docker runtime
RUN useradd -m -u 1000 user
ENV HOME=/home/user

WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=user:user backend/ ./
COPY --chown=user:user --from=frontend-build /app/backend/static /app/backend/static

USER user
EXPOSE 7860
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860} --workers 1"]
