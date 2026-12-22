# Etapy: base (wspólny), dev (testy, lint, hot reload — `make dev`, `make test`), runtime (domyślny, produkcja).
FROM python:3.14-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DATABASE_URL=sqlite:////data/frog_home.db
WORKDIR /app

# Aplikacja działa jako użytkownik bez uprawnień roota (patrz docker-entrypoint.sh).
RUN useradd --system --uid 10001 --home-dir /app --no-create-home app \
 && mkdir /data && chown app:app /data

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY docker-entrypoint.sh /usr/local/bin/
COPY alembic.ini pyproject.toml ./
COPY app ./app

VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --start-interval=2s \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health')"]
ENTRYPOINT ["docker-entrypoint.sh"]


FROM base AS dev
COPY requirements-dev.txt ./
RUN pip install -r requirements-dev.txt
COPY tests ./tests
# Cache narzędzi poza /app (katalog należy do roota).
ENV RUFF_CACHE_DIR=/tmp/ruff-cache
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload", "--timeout-graceful-shutdown", "2"]


FROM base AS runtime
# --proxy-headers: schemat (https) i adres klienta z nagłówków nginx; backend nie jest wystawiony
# poza sieć Dockera, więc ufamy każdemu nadawcy.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--forwarded-allow-ips", "*", "--timeout-graceful-shutdown", "5"]
