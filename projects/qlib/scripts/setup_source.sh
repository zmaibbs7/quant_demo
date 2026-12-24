#!/usr/bin/env bash
set -euo pipefail
source_dir=/workspace/qlib/src/qlib
if [ ! -f "$source_dir/.qlib-release.json" ] || [ ! -f "$source_dir/pyproject.toml" ]; then
  echo 'Qlib 源码未初始化，请先在项目目录运行 make fetch 和 make build' >&2
  exit 1
fi
version="$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$source_dir/.qlib-release.json")"
image_version="$(python -c 'import json; print(json.load(open("/opt/qlib-source/.qlib-release.json"))["version"])')"
if [ "$version" != "$image_version" ]; then
  echo "源码版本 $version 与镜像版本 $image_version 不一致，请重新运行 make build" >&2
  exit 1
fi
# 在挂载的源码目录中安装并编译 Cython 扩展，使导入路径和编辑器看到的源码一致。
export SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PYQLIB="$version"
python -m pip install --no-build-isolation --no-deps -e "$source_dir"
