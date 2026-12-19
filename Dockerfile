FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

# uv settings: install into the system environment, copy instead of hardlink
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Dependencies go first, before the source code: the layer is reused
# as long as pyproject.toml and uv.lock stay unchanged.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# The source code changes most often, so it is copied last.
COPY README.md ./
COPY src/ ./src/
RUN uv sync --frozen --no-dev

# The process must not run as root.
RUN useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app
USER appuser

ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8080

# The version is injected at build time: --build-arg APP_VERSION=$(git describe --tags)
ARG APP_VERSION=0.0.0-dev
ENV APP_VERSION=$APP_VERSION

CMD ["python", "-m", "recipes"]
