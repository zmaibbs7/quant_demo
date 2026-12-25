#!/usr/bin/env bash
set -euo pipefail
cd /workspace/src/hikyuu
xmake f -m debug -k static --feedback=n -y
xmake project -k compile_commands --lsp=clangd
xmake -b -j2 core
