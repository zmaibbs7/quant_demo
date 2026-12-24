ARG QLIB_PLATFORM=linux/amd64
FROM --platform=${QLIB_PLATFORM} python:3.11-slim

ARG USERNAME=develop
ARG USER_UID=1000
ARG USER_GID=${USER_UID}

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:${PATH}"

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libgomp1 sudo fonts-wqy-zenhei \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --gid "${USER_GID}" "${USERNAME}" \
    && useradd --uid "${USER_UID}" --gid "${USER_GID}" -m -s /bin/bash "${USERNAME}" \
    && echo "${USERNAME} ALL=(root) NOPASSWD:ALL" > "/etc/sudoers.d/${USERNAME}" \
    && chmod 0440 "/etc/sudoers.d/${USERNAME}" \
    && /usr/local/bin/python -m venv /opt/venv \
    && printf 'export VIRTUAL_ENV=/opt/venv\nexport PATH="/opt/venv/bin:${PATH}"\n' > /etc/profile.d/venv.sh \
    && chmod 0644 /etc/profile.d/venv.sh \
    && mkdir -p /workspace/src /workspace/data /workspace/outputs /workspace/notes /workspace/.vscode \
        /home/${USERNAME}/.vscode-server/extensions \
        /opt/qlib-tools \
    && chown -R "${USERNAME}:${USERNAME}" /opt/venv /workspace /home/${USERNAME}/.vscode-server /opt/qlib-tools

COPY constraints.txt /tmp/constraints.txt
COPY --chown=${USERNAME}:${USERNAME} scripts/setup_source.sh /opt/qlib-tools/setup_source.sh
RUN chmod +x /opt/qlib-tools/setup_source.sh
COPY --chown=${USERNAME}:${USERNAME} src/qlib /opt/qlib-source

USER ${USERNAME}
WORKDIR /workspace

RUN printf '\nexport VIRTUAL_ENV=/opt/venv\nexport PATH="/opt/venv/bin:${PATH}"\n' >> ~/.bashrc \
    && python -m pip install --no-cache-dir 'cython' 'numpy>=1.24' setuptools-scm \
    && export SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PYQLIB="$(python -c 'import json; print(json.load(open("/opt/qlib-source/.qlib-release.json"))["version"])')" \
    && python -m pip install --no-cache-dir --no-build-isolation -c /tmp/constraints.txt -e /opt/qlib-source \
    && python -m pip check

CMD ["bash"]
