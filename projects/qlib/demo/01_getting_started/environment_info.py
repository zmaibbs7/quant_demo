"""提供环境检查所需的信息和断言。"""

import json
from pathlib import Path
import platform

import lightgbm
import qlib
from qlib.data._libs import rolling


def describe_environment() -> str:
    """确认 Qlib 版本、源码路径及 Cython 扩展与下载的源码一致。"""
    source_root = Path("/workspace/qlib/src/qlib").resolve()
    release = json.loads((source_root / ".qlib-release.json").read_text(encoding="utf-8"))
    qlib_path = Path(qlib.__file__).resolve()
    extension_path = Path(rolling.__file__).resolve()
    if not qlib_path.is_relative_to(source_root / "qlib"):
        raise RuntimeError(f"Qlib 并非从工作区源码导入：{qlib_path}")
    if not extension_path.is_relative_to(source_root / "qlib"):
        raise RuntimeError(f"Cython 扩展并非从工作区源码导入：{extension_path}")
    if qlib.__version__ != release["version"]:
        raise RuntimeError(f"Qlib 版本与下载版本不一致：{qlib.__version__} != {release['version']}")
    return (
        f"Python 版本：{platform.python_version()}\n"
        f"Qlib 版本：{qlib.__version__}\n"
        f"Qlib 源码：{qlib_path}\n"
        f"Qlib 编译扩展：{extension_path}\n"
        f"LightGBM 版本：{lightgbm.__version__}"
    )
