FROM docker.io/library/python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /bin/uv
WORKDIR /app

# Primero las dependencias: si solo cambia el código, este paso no se repite
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
RUN uv sync --frozen --no-dev

CMD [".venv/bin/python", "-m", "conciliador_importaciones.api"]
