FROM docker.io/library/python:3.11-slim-bookworm AS build

# Compiler for any dependency without a prebuilt wheel
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

RUN python -m venv /opt/venv

WORKDIR /src
COPY pyproject.toml README.md LICENSE ./
COPY src/ src/
RUN /opt/venv/bin/pip install --no-cache-dir ".[plot,web]"


FROM docker.io/library/python:3.11-slim-bookworm

COPY --from=build /opt/venv /opt/venv

# Caches go to /tmp so the container can run with a read-only root filesystem.
# One math thread: the matrices are tiny, and more threads make compute about
# 10x slower.
ENV PATH=/opt/venv/bin:$PATH \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    PYTHONUNBUFFERED=1 \
    TURBULENCE_DATA_DIR=/data \
    XDG_CACHE_HOME=/tmp/cache \
    MPLCONFIGDIR=/tmp/matplotlib

RUN useradd --uid 1000 --create-home turbulence \
    && install -d -o turbulence -g turbulence /data
USER turbulence
WORKDIR /data

VOLUME ["/data"]
EXPOSE 8000

ENTRYPOINT ["turbulence"]
CMD ["--help"]
