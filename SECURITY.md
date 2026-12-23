# Security

## Supported versions

Fixes are provided for the latest version only.

## Reporting a vulnerability

Please **do not open a public issue**. Report it privately via
**Security → Report a vulnerability** in this repository. You will usually get
a first response within a week.

## Security model

- The code uses **no network**: the Wi-Fi of the Pico 2 W stays off. Nothing is
  sent anywhere and no credentials are needed.
- There is no `main.py`; nothing moves until you start it.
- The code on the Pico has no dependencies except the MicroPython firmware. The
  development tools are pinned and checked with pip-audit.

## Not a safety function

This is a **training model**. Stopping in software (`stop()`, Ctrl+C, time over,
empty PIO queue) is **not an emergency stop** in the sense of machine safety. To
stop the belt reliably, switch off the 5 V supply of the motors.
