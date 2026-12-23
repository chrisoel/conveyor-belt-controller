# Project: Conveyor Belt Controller
# File: tests/test_project.py
# Purpose: The project files must fit together: version, pinned tools, SBOM.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""The project files must fit together: version, pinned tools, SBOM."""

import json
import re
import sys
import tomllib
from pathlib import Path

import pytest

import conveyor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from generate_sbom import TARGET, build_sbom
from update_headers import python_files, with_header

PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def package_names(lines):
    return sorted(re.match(r"[A-Za-z0-9_.-]+", line).group().lower() for line in lines)


def test_version_is_the_same_everywhere():
    version = PYPROJECT["project"]["version"]
    assert conveyor.__version__ == version
    assert f"## [{version}]" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")


def test_all_development_tools_are_pinned():
    text = (ROOT / "requirements-dev.txt").read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if line and not line.startswith("#")]
    assert all("==" in line for line in lines)
    assert package_names(lines) == package_names(PYPROJECT["dependency-groups"]["dev"])


def test_pre_commit_uses_the_same_ruff_version():
    pinned = re.search(r"^ruff==(\S+)", (ROOT / "requirements-dev.txt").read_text(), re.MULTILINE)
    assert f"rev: v{pinned.group(1)} " in (ROOT / ".pre-commit-config.yaml").read_text()


def test_sbom_is_up_to_date():
    stored = json.loads(TARGET.read_text(encoding="utf-8"))
    assert stored == build_sbom(), "run: python scripts/generate_sbom.py"


HEADER_FIELDS = [
    "Project: Conveyor Belt Controller",
    "File: ",
    "Purpose: ",
    "Author: chrisoel",
    "Co-author: Claude Code (Anthropic)",
    f"Version: {PYPROJECT['project']['version']}",
    "Date: 20",
    "Repository: https://github.com/chrisoel/",
    "SPDX-FileCopyrightText: 2026 chrisoel",
    "SPDX-License-Identifier: MIT",
]


@pytest.mark.parametrize("path", python_files(), ids=lambda path: path.relative_to(ROOT).as_posix())
def test_every_file_has_a_complete_and_current_header(path):
    source = path.read_text(encoding="utf-8")
    head = source.split("\n\n")[0].splitlines()
    for field in HEADER_FIELDS:
        assert any(line.startswith(f"# {field}") for line in head), f"{field!r} is missing"
    assert source == with_header(path), "run: python scripts/update_headers.py"


def test_headers_cover_every_python_file():
    folders = [path for path in ROOT.rglob("*.py*") if path.suffix in {".py", ".pyi"}]
    tracked = [
        path for path in folders if not path.relative_to(ROOT).parts[0].startswith((".", "v"))
    ]
    assert sorted(tracked) == python_files()


@pytest.mark.parametrize("name", ["main.py", "boot.py", "motoren.py"])
def test_nothing_starts_by_itself_or_replaces_older_programs(name):
    assert not list(ROOT.glob(f"conveyor/**/{name}"))
    assert not (ROOT / name).exists()
