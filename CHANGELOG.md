# Changelog

All notable changes. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
from 1.0 on, versions are `MAJOR.MINOR`: major for incompatible changes, minor for new
features and fixes.

## [Unreleased]

### Added

- MicroPython version used (1.29.0) in the READMEs, the file headers and the SBOM.
- New address of the 3D model on Printables.
- Video of the belt in both READMEs.

### Changed

- Version 1.0 tried on the real belt, 6 s forward and backward each: `SLOW`,
  `NORMAL` and `FAST` with the PIO driver, `NORMAL` with the software driver;
  also stopping with `mpremote soft-reset` and `NORMAL` for 5 min in each
  direction.
- Continuous run on the real belt: `NORMAL` with the PIO driver for 1 hour forward
  and 1 hour backward. 2,999,939 half steps each way (12.2 rpm), no jam, motors only
  slightly warm.

## [1.0] – 2026-12-23

First published version. The code does the same as 0.2.0; the READMEs now contain a
donation link with a QR code and link to the 3D model on Printables. The code belongs
to version V1.0 of the model, not to V0.7.

Tried on the real belt: PIO driver at 12 rpm, 10 s forward and 10 s backward
(with 0.1.0). Not yet tried there: `SLOW` and `FAST`, the software driver,
continuous runs and stopping with `mpremote soft-reset`.

## [0.2.0] – 2026-12-23

### Added

- Fixed speeds `SLOW` (6 rpm), `NORMAL` (12 rpm, default) and `FAST` (15 rpm),
  for the belt (`Conveyor(speed=SLOW)`) or for one run
  (`belt.run_forward(speed=FAST, seconds=30)`). `SLOW` has not been tried on the
  real belt yet.
- A run can also have its own `step_ms`. Giving `speed` and `step_ms` together
  is refused.
- Example `examples/speeds.py`.
- Header with purpose, authors, version, date and licence in every Python file,
  written by `scripts/update_headers.py`; complete docstrings.

## [0.1.0] – 2026-12-23

First version. Tried on the real belt with the PIO driver at 12 rpm, 10 s forward
and 10 s backward; everything else with simulated hardware only.

### Added

- `Conveyor`: run forward or backward continuously or for seconds, minutes or
  hours; stop at any time; all coils off after every run, stop, Ctrl+C or error.
- `conveyor.motors`: motor module, both motors in lockstep with a soft start.
- `PioDriver` (default) and `SoftwareDriver` behind the same interface.
- Speeds above the tested limit of 15 rpm are refused.
- `Component` as the base class for later sensors, lights and grippers.
