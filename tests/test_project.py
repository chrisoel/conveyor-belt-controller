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


@pytest.mark.parametrize("name", ["main.py", "boot.py", "motoren.py"])
def test_nothing_starts_by_itself_or_replaces_older_programs(name):
    assert not list(ROOT.glob(f"conveyor/**/{name}"))
    assert not (ROOT / name).exists()
