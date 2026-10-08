# Build with: docker build --platform linux/amd64 -t agenthon-track1:dev .
# Resolve/pin the base digest after the first verified Linux build.
FROM python:3.13.7-slim-bookworm

LABEL qfbench2.interface_version="2.0"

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
RUN pip install --no-cache-dir --only-binary=:all: --require-hashes -r /opt/agent/requirements-runtime.lock \
    && mkdir -p /app/output /opt/agent/src \
    && chown 65534:65534 /app/output

COPY src/ /opt/agent/src/

WORKDIR /app
USER 65534:65534

ENTRYPOINT ["python", "-m", "agenthon_agent.cli"]
CMD ["--help"]
