FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PYTHON_DOWNLOADS=0 \
    PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./

RUN uv sync --locked --no-dev --no-install-project

COPY genescope ./genescope
COPY app.py .
COPY .streamlit ./.streamlit

RUN useradd --create-home analyst \
    && mkdir -p /app/data \
    && chown -R analyst:analyst /app

USER analyst

EXPOSE 8501

CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0"]