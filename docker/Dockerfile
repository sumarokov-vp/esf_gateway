# syntax=docker/dockerfile:1

# ---------------------------------------------------------------------------
# base — общий слой: python 3.12-slim + менеджер пакетов uv.
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1

RUN pip install --no-cache-dir uv

WORKDIR /app

# ---------------------------------------------------------------------------
# build — стадия сборки: ставим зависимости (вкл. dev-группу с grpcio-tools)
# и выполняем кодоген _pb2 из .proto. Сгенерированный код попадает в src/.
# ---------------------------------------------------------------------------
FROM base AS build

# Сначала только манифесты — кэшируется слой с зависимостями.
COPY pyproject.toml uv.lock ./

# Полное окружение (с dev-группой) для кодогена.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project

# Исходники, proto-схемы и скрипт кодогена.
COPY proto/ ./proto/
COPY scripts/ ./scripts/
COPY src/ ./src/

# Кодоген: создаёт src/esf_gateway/v1/*_pb2*.py (в репозитории их нет — в .gitignore).
RUN --mount=type=cache,target=/root/.cache/uv \
    uv run --no-sync python scripts/gen_proto.py

# ---------------------------------------------------------------------------
# runtime — финальный образ: только рантайм-зависимости, без dev-группы.
# Исходники с уже сгенерированным _pb2-кодом переносятся из стадии build.
# ---------------------------------------------------------------------------
FROM base AS runtime

# grpc_health_probe — для healthcheck gRPC-сервера (grpc.health.v1.Health).
ARG GRPC_HEALTH_PROBE_VERSION=v0.4.34
ARG TARGETARCH=amd64
ADD https://github.com/grpc-ecosystem/grpc-health-probe/releases/download/${GRPC_HEALTH_PROBE_VERSION}/grpc_health_probe-linux-${TARGETARCH} /usr/local/bin/grpc_health_probe
RUN chmod +x /usr/local/bin/grpc_health_probe

# Манифесты + установка ТОЛЬКО рантайм-зависимостей (без dev-группы).
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

# Исходники (включая сгенерированный код) из стадии сборки.
COPY --from=build /app/src/ ./src/

# Доустановить сам проект (esf-gateway) в окружение, без dev-группы.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

# Непривилегированный пользователь.
RUN useradd --system --create-home appuser \
    && chown -R appuser:appuser /app
USER appuser

ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 50051

ENTRYPOINT ["python", "-m", "esf_gateway"]
