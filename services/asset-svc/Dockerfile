FROM python:3.15-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
      ffmpeg libmagic1 \
    && rm -rf /var/lib/apt/lists/*

# Dependencies come from uv.lock, installed by a pinned uv (ADR-0022).
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Install from a copy of the repository layout, so the shared package's
# path in pyproject.toml (../../libs/techlearn-common, ADR-0028) resolves.
# It comes from the build context named "common", and --no-editable installs
# it into the venv like any other package, so /build can go.
COPY --from=common . /build/libs/techlearn-common
WORKDIR /build/services/app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-cache --no-editable && rm -rf /build

# uvicorn's own lines in the services' log format (techlearn_common.logs), also
# those of its parent process, which never imports the service.
COPY --from=common src/techlearn_common/log_config.json /etc/techlearn/log_config.json
ENV UVICORN_LOG_CONFIG=/etc/techlearn/log_config.json

WORKDIR /app

COPY . .

RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin app
# Starts as root only to hand the upload volumes to the app user, then drops
# to it (docker-entrypoint.sh, TAD RISK-21). Celery worker and beat use this
# image too.
RUN chmod 0755 /app/docker-entrypoint.sh
ENTRYPOINT ["/app/docker-entrypoint.sh"]


# Container health = the service's own /api/v1/health (503 when Mongo/Redis are down).
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=5 \
  CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/api/v1/health' % os.environ.get('SERVICE_PORT', '8004'), timeout=4)"]

# An idle connection stays open longer than Kong keeps it for reuse (60 s). With
# uvicorn's 5 s, Kong could send a request on one that was just being closed, and
# answer 502.
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${SERVICE_PORT:-8004} --timeout-keep-alive 75 --workers ${UVICORN_WORKERS:-2}"]
