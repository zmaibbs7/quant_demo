FROM python:3.12-slim-trixie AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:/opt/cargo/bin:${PATH}"

FROM base AS python-deps
COPY requirements.txt src/nautilus_trader/pyproject.toml /tmp/
RUN python -m venv /opt/venv \
    && version="$(python -c 'import tomllib; print(tomllib.load(open("/tmp/pyproject.toml","rb"))["project"]["version"])')" \
    && python -m pip install --no-cache-dir --only-binary=:all: "nautilus_trader==$version" -r /tmp/requirements.txt \
    && python -m pip check

FROM node:24-slim AS navigation
WORKDIR /navigation
RUN npm install -g @vscode/vsce@4.1.1
COPY docker/cython-navigation/ ./
RUN vsce package --no-dependencies --allow-missing-repository --skip-license -o /tmp/nautilus-cython.vsix

FROM base
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl clang lld make pkg-config libssl-dev capnproto libcapnp-dev cmake fonts-wqy-zenhei \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --gid 1000 develop \
    && useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash develop \
    && mkdir -p /workspace /home/develop/.vscode-server/extensions /opt/cargo /opt/rustup \
    && chown -R develop:develop /workspace /home/develop/.vscode-server /opt/cargo /opt/rustup

USER develop
ENV CARGO_HOME=/opt/cargo RUSTUP_HOME=/opt/rustup CARGO_TARGET_DIR=/home/develop/target
COPY src/nautilus_trader/rust-toolchain.toml /tmp/
RUN channel="$(python -c 'import tomllib; print(tomllib.load(open("/tmp/rust-toolchain.toml","rb"))["toolchain"]["channel"])')" \
    && curl -fsSL https://sh.rustup.rs -o /tmp/rustup.sh \
    && sh /tmp/rustup.sh -y --no-modify-path --profile minimal --default-toolchain "$channel" --component rust-src,rust-analyzer

COPY --from=python-deps --chown=develop:develop /opt/venv /opt/venv
COPY --from=navigation /tmp/nautilus-cython.vsix /opt/nautilus-cython.vsix
WORKDIR /workspace
CMD ["bash"]
