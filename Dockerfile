# Multi-stage image: base → test → runtime (non-root).
FROM python:3.12-slim AS base

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt


FROM base AS test

COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY app ./app
COPY tests ./tests
COPY pyproject.toml ./pyproject.toml
COPY docker-compose.yml ./docker-compose.yml
COPY docker-compose.dev.yml ./docker-compose.dev.yml
COPY deploy ./deploy
COPY scripts ./scripts
COPY .gitignore ./.gitignore
# deploy/ + scripts/ + .gitignore exercised by unit tests

# Secrets are injected at run time (not baked into the image layers).
CMD ["sh", "-c", "export SECRET_KEY=test-only-not-for-production API_BASE_URL=http://127.0.0.1:9 SESSION_FILE_DIR=/tmp/rt0705-flask-sessions-test && ruff check app tests && pytest -q"]


FROM base AS runtime

ARG GIT_SHA=dev
ENV GIT_SHA=${GIT_SHA}

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin appuser \
    && mkdir -p /var/lib/rt0705/flask-sessions \
    && chown -R appuser:appuser /app /var/lib/rt0705

COPY --chown=appuser:appuser app ./app

USER appuser

EXPOSE 8080

CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "--threads", "2", "app.wsgi:app"]
