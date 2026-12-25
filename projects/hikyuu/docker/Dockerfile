FROM node:24-slim AS navigation
WORKDIR /navigation
RUN npm install -g @vscode/vsce@4.1.1
COPY docker/cpp-navigation/ ./
RUN vsce package --no-dependencies --allow-missing-repository --skip-license -o /tmp/hikyuu-cpp.vsix

# Adapted from fasiondog/hikyuu 3.0.3 docker/Dockerfile_dev.
# Keep its Ubuntu toolchain, use the upstream Ubuntu CI pip flow with mounted sources.
FROM ubuntu:24.04
ENV TZ=Asia/Shanghai XMAKE_ROOT=y PATH=/opt/venv/bin:/root/.local/bin:/root/.xmake/bin:$PATH
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    tzdata wget unzip ca-certificates build-essential libssl-dev libffi-dev libgomp1 \
    binutils libreadline-dev git libmysqlclient-dev libthrift-dev \
    python3-dev python3-venv python3-tk gdb clangd cmake ninja-build pkg-config curl zip autoconf automake libtool \
    && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL --retry 2 https://github.com/xmake-io/xmake/releases/download/v3.0.8/xmake-v3.0.8.gz.run -o /tmp/xmake.run \
    && sh /tmp/xmake.run --quiet --noexec --target /tmp/xmake \
    && cd /tmp/xmake && ./configure --prefix=/usr/local && make -j4 && make install \
    && xmake --version && rm -rf /tmp/xmake /tmp/xmake.run
COPY src/hikyuu/requirements.txt /tmp/requirements.txt
RUN python3 -m venv /opt/venv && python -m pip install --no-cache-dir -r /tmp/requirements.txt debugpy
RUN python -m pip install --no-cache-dir pybind11-stubgen==3.0.0
WORKDIR /workspace
ENV PYTHONPATH=/workspace/src/hikyuu
COPY --from=navigation /tmp/hikyuu-cpp.vsix /opt/hikyuu-cpp.vsix
