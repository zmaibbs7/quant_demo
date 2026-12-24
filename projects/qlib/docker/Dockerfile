ARG QLIB_PLATFORM=linux/amd64
FROM --platform=${QLIB_PLATFORM} python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace/qlib
COPY constraints.txt /tmp/constraints.txt
RUN python -m pip install --no-cache-dir 'cython' 'numpy>=1.24' setuptools-scm
COPY src/qlib /opt/qlib-source
RUN export SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PYQLIB="$(python -c 'import json; print(json.load(open("/opt/qlib-source/.qlib-release.json"))["version"])')" \
    && python -m pip install --no-cache-dir --no-build-isolation -c /tmp/constraints.txt -e /opt/qlib-source \
    && python -m pip check

CMD ["bash"]
