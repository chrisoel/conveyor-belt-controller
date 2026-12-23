# Project: Conveyor Belt Controller
# File: scripts/generate_sbom.py
# Purpose: Writes the software bill of materials (CycloneDX 1.7, JSON).
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 1.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Writes the software bill of materials (CycloneDX 1.7, JSON).

The code on the Pico has no Python packages as dependencies. The SBOM therefore
lists what really ends up on the device: every file of the package with its
SHA-256 checksum, and the MicroPython firmware it needs (not included here).

Usage:  python scripts/generate_sbom.py
"""

import hashlib
import json
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "sbom" / "conveyor-belt-controller.cdx.json"


def build_sbom() -> dict:
    """Collect the data for the SBOM from the project files.

    Returns:
        The SBOM as a CycloneDX dictionary.
    """
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    name, version = project["name"], project["version"]
    reference = f"{name}@{version}"
    licence = [{"license": {"id": project["license"]}}]
    files = [
        {
            "type": "file",
            "bom-ref": str(path.relative_to(ROOT).as_posix()),
            "name": str(path.relative_to(ROOT).as_posix()),
            "hashes": [
                {"alg": "SHA-256", "content": hashlib.sha256(path.read_bytes()).hexdigest()}
            ],
            "licenses": licence,
        }
        for path in sorted((ROOT / "conveyor").glob("*.py"))
    ]
    firmware = {
        "type": "firmware",
        "bom-ref": "micropython",
        "name": "micropython",
        "version": "1.29.0",
        "description": "Required on the Pico 2 W, not part of this repository; tested version.",
        "scope": "excluded",
        "licenses": [{"license": {"id": "MIT"}}],
        "externalReferences": [
            {"type": "distribution", "url": "https://micropython.org/download/RPI_PICO2_W/"}
        ],
    }
    return {
        "$schema": "http://cyclonedx.org/schema/bom-1.7.schema.json",
        "bomFormat": "CycloneDX",
        "specVersion": "1.7",
        "version": 1,
        "metadata": {
            "component": {
                "type": "application",
                "bom-ref": reference,
                "name": name,
                "version": version,
                "description": project["description"],
                "licenses": licence,
                "externalReferences": [
                    {"type": "vcs", "url": project["urls"]["Repository"]},
                    {
                        "type": "website",
                        "url": project["urls"]["3D model"],
                        "comment": "3D model V1.0 that this code belongs to",
                    },
                ],
            }
        },
        "components": [*files, firmware],
        "dependencies": [
            {"ref": reference, "dependsOn": [c["bom-ref"] for c in [*files, firmware]]}
        ],
    }


def main() -> None:
    """Write the SBOM file after checking it against the CycloneDX schema."""
    # Imported here so that the tests can use build_sbom() without the library.
    from cyclonedx.schema import SchemaVersion  # noqa: PLC0415
    from cyclonedx.validation.json import JsonStrictValidator  # noqa: PLC0415

    text = json.dumps(build_sbom(), indent=2) + "\n"
    error = JsonStrictValidator(SchemaVersion.V1_7).validate_str(text)
    if error:
        sys.exit(f"SBOM is not valid: {error}")
    TARGET.parent.mkdir(exist_ok=True)
    TARGET.write_text(text, encoding="utf-8")
    print(f"Written and validated: {TARGET.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
