#!/usr/bin/env bash
set -euo pipefail
cd /workspace/src/hikyuu
xmake f -m debug -k static --feedback=n -y
xmake project -k compile_commands --lsp=clangd
xmake -b -j2 core

# 只为编译模块生成声明，保留纯 Python 层的源码跳转。
core=$(python -c 'import sys; print(f"core{sys.version_info.major}{sys.version_info.minor}")')
stub="hikyuu/cpp/$core.pyi"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if ! pybind11-stubgen -o "$tmp" "hikyuu.cpp.$core" >"$tmp/stubgen.log" 2>&1; then
    cat "$tmp/stubgen.log" >&2
    exit 1
fi
# Hikyuu 3.0.3 的 TradeSuggestion.from 使用了 Python 保留字。
sed '/^    from: SystemPart$/d' "$tmp/$stub" >"$tmp/checked.pyi"
python -m py_compile "$tmp/checked.pyi"
grep -q 'def set_krecord_list(' "$tmp/checked.pyi"
mv "$tmp/checked.pyi" "$stub"
echo "Generated $stub"
