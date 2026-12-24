"""Resolve explicit Python imports and package re-exports without importing the framework."""

import ast
import json
import re
import sys
from pathlib import Path


def find_import(text, word, line=None):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    for node in tree.body:
        if not isinstance(node, ast.ImportFrom) or not node.module:
            continue
        if not node.module.startswith("nautilus_trader."):
            continue
        for alias in node.names:
            if word == (alias.asname or alias.name) or (word == alias.name and line == alias.lineno):
                return node.module, alias.name
    return None


def resolve(root, text, word, line):
    target = find_import(text, word, line)
    visited = set()
    while target and target not in visited:
        visited.add(target)
        module, name = target
        base = root.joinpath(*module.split("."))
        # Prefer the implementation over the companion declaration file.
        for suffix in (".pyx", ".pxd"):
            source = base.with_suffix(suffix)
            if not source.is_file():
                continue
            # A return type such as "cdef inline Bar make_bar(...)" is not a Bar definition.
            pattern = re.compile(
                rf"^(?:[ ]*(?:cdef |cpdef |ctypedef )?(?:class|enum|struct) |"
                rf"(?:cdef |cpdef |def )(?:[\w.*]+ )*(?={name}\s*\())({name})\b"
            )
            for number, content in enumerate(source.read_text().splitlines()):
                match = pattern.match(content)
                if match:
                    return str(source), number, match.start(1)
        source = base / "__init__.py" if base.is_dir() else base.with_suffix(".py")
        if not source.is_file():
            break
        target = find_import(source.read_text(), name)


if __name__ == "__main__":
    result = resolve(Path(sys.argv[1]), sys.stdin.read(), sys.argv[2], int(sys.argv[3]))
    if result:
        print(json.dumps(result))
