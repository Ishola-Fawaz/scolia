FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY pyproject.toml ./
COPY app ./app
RUN pip install --no-cache-dir .
COPY alembic.ini ./
COPY migrations ./migrations
COPY start.sh ./
RUN useradd --system --no-create-home scolia \
    && mkdir -p /srv/storage && chown scolia /srv/storage
USER scolia
EXPOSE 8000
CMD ["sh", "/srv/start.sh"]
