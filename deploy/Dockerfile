# One container with the API and the built web app, for Render.
# Build from the repository root: docker build -f deploy/Dockerfile .
FROM node:24-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 WEB_DIST=/srv/web
WORKDIR /srv
COPY backend/pyproject.toml ./
COPY backend/app ./app
RUN pip install --no-cache-dir .
COPY backend/alembic.ini backend/start.sh ./
COPY backend/migrations ./migrations
COPY --from=web /web/dist ./web
RUN useradd --system --no-create-home scolia \
    && mkdir -p /srv/storage && chown scolia /srv/storage
USER scolia
EXPOSE 8000
CMD ["sh", "/srv/start.sh"]
