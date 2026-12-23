# Project: Conveyor Belt Controller
# File: typings/time.pyi
# Purpose: Type information for the MicroPython functions of `time` used here.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Type information for the MicroPython functions of `time` used here."""

def ticks_us() -> int: ...
def ticks_add(ticks: int, delta: int) -> int: ...
def ticks_diff(ticks1: int, ticks2: int) -> int: ...
def sleep_ms(ms: int) -> None: ...
