FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PYTHON_DOWNLOADS=0 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml .python-version uv.lock* ./
RUN if [ -f uv.lock ]; then \
        uv sync --locked --no-dev --no-install-project; \
    else \
        uv sync --no-dev --no-install-project; \
    fi

COPY genomivelle ./genomivelle
COPY tests ./tests
RUN useradd --create-home analyst \
    && mkdir -p /app/data \
    && chown analyst:analyst /app/data

USER analyst
EXPOSE 8000
CMD ["uvicorn", "genomivelle.api:app", "--host", "0.0.0.0", "--port", "8000"]
