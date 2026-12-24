#!/usr/bin/env python3
"""下载 Qlib 最新正式发布版源码，并在校验后替换本地源码目录。"""

import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys
import tempfile
from urllib.request import Request, urlopen
import zipfile

PROJECT_DIR = Path(__file__).resolve().parent.parent
SOURCE_DIR = PROJECT_DIR / "src" / "qlib"
LATEST_RELEASE = "https://api.github.com/repos/microsoft/qlib/releases/latest"


def download(url: str, target: Path) -> None:
    request = Request(url, headers={"User-Agent": "quant-demo-qlib", "Accept": "application/vnd.github+json"})
    with urlopen(request, timeout=60) as response, target.open("wb") as output:
        shutil.copyfileobj(response, output)


def extract_source(archive: Path, destination: Path) -> Path:
    with zipfile.ZipFile(archive) as bundle:
        members = bundle.infolist()
        roots = set()
        for member in members:
            path = PurePosixPath(member.filename)
            if path.is_absolute() or ".." in path.parts or not path.parts or "\\" in member.filename:
                raise ValueError(f"压缩包包含不安全的路径: {member.filename}")
            mode = member.external_attr >> 16
            if stat.S_ISLNK(mode) or (stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR)):
                raise ValueError(f"压缩包包含不支持的文件类型: {member.filename}")
            roots.add(path.parts[0])
        if len(roots) != 1:
            raise ValueError("压缩包应包含唯一的源码根目录")
        bundle.extractall(destination)
        # zipfile 默认不保留可执行权限；恢复官方归档中的普通文件权限。
        for member in members:
            mode = member.external_attr >> 16
            if not member.is_dir() and mode & 0o111:
                (destination / member.filename).chmod(mode & 0o777)
    source = destination / roots.pop()
    if not (source / "pyproject.toml").is_file() or not (source / "qlib" / "__init__.py").is_file():
        raise ValueError("压缩包缺少 Qlib 源码必要文件")
    return source


def main() -> None:
    SOURCE_DIR.parent.mkdir(parents=True, exist_ok=True)
    if SOURCE_DIR.is_symlink():
        raise ValueError(f"源码目录不能是符号链接: {SOURCE_DIR}")
    with tempfile.TemporaryDirectory(prefix=".qlib-fetch-", dir=SOURCE_DIR.parent) as temporary:
        temp = Path(temporary)
        metadata_file = temp / "release.json"
        download(LATEST_RELEASE, metadata_file)
        release = json.loads(metadata_file.read_text(encoding="utf-8"))
        tag = release["tag_name"]
        if not re.fullmatch(r"v?\d+(?:\.\d+)+(?:[a-zA-Z0-9.+-]*)?", tag):
            raise ValueError(f"无法识别的 Release 版本: {tag}")
        version = tag.removeprefix("v")
        archive_url = release["zipball_url"]
        if not archive_url.startswith("https://api.github.com/repos/microsoft/qlib/zipball/"):
            raise ValueError("源码压缩包地址不是 Qlib 官方地址")
        print(f"正在下载 Qlib {tag} ...", flush=True)
        archive = temp / "source.zip"
        download(archive_url, archive)
        source = extract_source(archive, temp / "extracted")
        (source / ".qlib-release.json").write_text(
            json.dumps({"tag": tag, "version": version, "release_url": release["html_url"]}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        previous = temp / "previous-source"
        had_source = SOURCE_DIR.exists()
        if had_source:
            os.replace(SOURCE_DIR, previous)
        try:
            os.replace(source, SOURCE_DIR)
        except Exception:
            if had_source:
                os.replace(previous, SOURCE_DIR)
            raise
        print(f"已安装 Qlib {tag} 源码到 {SOURCE_DIR}")
        print("请运行 make build 更新镜像。")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print(f"获取 Qlib 源码失败: {exc}", file=sys.stderr)
        sys.exit(1)
