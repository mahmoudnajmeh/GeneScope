FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/
WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PYTHON_DOWNLOADS=0 \
    UV_LINK_MODE=copy \
    MLFLOW_DISABLE_AGENT_HINT=1 \
    MLFLOW_DISABLE_TELEMETRY=true \
    MLFLOW_DISABLE_DATABRICKS_SDK_FOR_RUN_ARTIFACTS=true \
    PATH="/app/.venv/bin:$PATH"

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml .python-version uv.lock ./
RUN uv sync --locked --no-dev --group ml --no-install-project

COPY genomivelle ./genomivelle
CMD ["python", "-m", "genomivelle.ml.train"]
