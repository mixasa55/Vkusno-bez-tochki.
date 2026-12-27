FROM python:3.14-alpine AS builder
COPY --from=ghcr.io/astral-sh/uv:python3.14-bookworm-slim /usr/local/bin/uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-install-project

FROM python:3.14-alpine AS runtime
RUN apk upgrade --no-cache
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH="/app/src" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY --from=builder /app/.venv /app/.venv
COPY alembic.ini .
COPY migrations ./migrations
COPY seeds ./seeds
COPY scripts ./scripts
COPY src ./src
ARG APP_VERSION=0.0.0-dev
ENV APP_VERSION=$APP_VERSION
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 CMD ["python","-c","from urllib.request import urlopen; urlopen('http://127.0.0.1:8080/health',timeout=2)"]
CMD ["python", "-m", "recipes"]
