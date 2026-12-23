# Contributing

Questions and suggestions are welcome as an
[issue](https://github.com/chrisoel/conveyor-belt-controller/issues/new/choose).

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pre-commit install
```

## Before every commit

```bash
pre-commit run --all-files         # formatting, ruff, mypy, YAML/TOML
pytest                             # 100 % line and branch coverage required
python scripts/update_headers.py   # new file, new version or changed first docstring line
python scripts/generate_sbom.py    # after changes in conveyor/ or of the version
```

`pytest -m endurance --no-cov` simulates one hour per driver (about 1 to 2 minutes).
With MicroPython installed, `micropython tests/micropython_smoke.py` runs the
package on the real interpreter.

## Project layout

| File | Purpose |
| --- | --- |
| `conveyor/belt.py` | `Conveyor`: run times, stop, components |
| `conveyor/motors.py` | motor module: step sequence, soft start, speed limit, lockstep |
| `conveyor/drivers.py` | `PioDriver` and `SoftwareDriver` |
| `conveyor/pio_program.py` | the PIO program |
| `conveyor/component.py` | base class for extensions |
| `tests/fake_hardware.py` | simulated clock, pins and PIO state machine |
| `typings/` | type information for the MicroPython functions used |

## Rules for the code

- It must run on MicroPython: no `typing`, no `dataclasses`, no packages.
- After every way out (end, stop, Ctrl+C, error) all coils are off. New code
  that moves something needs a test for that.
- Say in the README and changelog what was tried on a real belt and what was not.

## Publishing a release

1. Change the version in `pyproject.toml` (the only place) and add a section with
   the date to `CHANGELOG.md`. Then run `python scripts/update_headers.py` and
   `python scripts/generate_sbom.py`; tests check that everything matches.
2. Push the tag `v<version>`. The workflow `release.yml` packs the files and
   creates the GitHub release.
