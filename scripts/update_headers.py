# Project: Conveyor Belt Controller
# File: scripts/update_headers.py
# Purpose: Writes the header of every Python file, and `__version__`.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Writes the header of every Python file, and `__version__`.

Version, authors, licence and address come from pyproject.toml, the copyright
line from LICENSE, the date from
the section of that version in CHANGELOG.md, the purpose from the first line
of the module docstring. So nothing has to be maintained twice.

Usage:  python scripts/update_headers.py
"""

import ast
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDERS = ("conveyor", "examples", "scripts", "tests", "typings")
ON_THE_PICO = ("conveyor", "examples")
END = "# SPDX-License-Identifier: "


def python_files() -> list[Path]:
    """List all files that need a header.

    Returns:
        The paths in alphabetical order.
    """
    return sorted(path for folder in FOLDERS for path in (ROOT / folder).glob("*.py*"))


def header(path: Path, source: str) -> str:
    """Build the header of one file.

    Args:
        path: The file.
        source: Its content; the module docstring is needed.

    Returns:
        The comment lines, ending with a line break.

    Raises:
        ValueError: The file has no docstring, the version is not in the changelog
            or LICENSE has no copyright line.
    """
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    author, co_author = (person["name"] for person in project["authors"])
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    released = re.search(rf"^## \[{re.escape(project['version'])}\] \S (\S+)$", changelog, re.M)
    licence = (ROOT / "LICENSE").read_text(encoding="utf-8")
    owner = re.search(r"^Copyright \(c\) (.+)$", licence, re.M)
    purpose = (ast.get_docstring(ast.parse(source)) or "").split("\n")[0]
    if not (purpose and released and owner):
        raise ValueError(f"{path}: docstring, changelog section or copyright line is missing")
    lines = [
        "Project: Conveyor Belt Controller",
        f"File: {path.relative_to(ROOT).as_posix()}",
        f"Purpose: {purpose}",
        f"Author: {author}",
        f"Co-author: {co_author}",
        f"Version: {project['version']}",
        f"Date: {released.group(1)}",
        f"Repository: {project['urls']['Repository']}",
    ]
    if path.parent.name in ON_THE_PICO:
        lines += [
            "Hardware: Raspberry Pi Pico 2 W, two 28BYJ-48 motors with ULN2003 drivers",
            "MicroPython: checked with 1.29.0 (Unix port, simulated pins)",
        ]
    lines += [
        f"SPDX-FileCopyrightText: {owner.group(1)}",
        f"SPDX-License-Identifier: {project['license']}",
    ]
    return "".join(f"# {line}\n" for line in lines)


def with_header(path: Path) -> str:
    """Get the content a file should have.

    Args:
        path: The file.

    Returns:
        The content with the current header and, in the package, the current version.
    """
    source = path.read_text(encoding="utf-8")
    body = source
    if source.startswith("# Project: "):
        body = source[source.index("\n", source.index(END)) + 1 :].lstrip("\n")
    if path == ROOT / "conveyor" / "__init__.py":
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        body = re.sub(r'__version__ = ".*"', f'__version__ = "{project["version"]}"', body)
    return header(path, body) + "\n" + body


def main() -> None:
    """Update all files that differ."""
    for path in python_files():
        wanted = with_header(path)
        if path.read_text(encoding="utf-8") != wanted:
            path.write_text(wanted, encoding="utf-8")
            print(f"Updated: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
