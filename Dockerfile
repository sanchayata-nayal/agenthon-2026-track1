# Build with: docker build --platform linux/amd64 -t agenthon-track1:dev .
# Exact base resolved by the verified Linux/amd64 builds on 2026-10-08.
FROM python:3.13.7-slim-bookworm@sha256:adafcc17694d715c905b4c7bebd96907a1fd5cf183395f0ebc4d3428bd22d92d

LABEL qfbench2.interface_version="2.0" \
    org.opencontainers.image.licenses="MIT"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/opt/agent/src \
    AGENTHON_CONTAINER=1 \
    OPENBLAS_NUM_THREADS=1 \
    OMP_NUM_THREADS=1 \
    MPLBACKEND=Agg

RUN apt-get update \
    && apt-get install -y --no-install-recommends libseccomp2 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-runtime.lock /opt/agent/requirements-runtime.lock
COPY LICENSE /opt/agent/LICENSE
RUN pip install --no-cache-dir --only-binary=:all: --require-hashes -r /opt/agent/requirements-runtime.lock \
    && mkdir -p /app/output /opt/agent/src \
    && chown 65534:65534 /app/output

COPY src/ /opt/agent/src/

WORKDIR /app
USER 65534:65534

ENTRYPOINT ["python", "-m", "agenthon_agent.cli"]
CMD ["--help"]
