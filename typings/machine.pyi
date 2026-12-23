# Project: Conveyor Belt Controller
# File: typings/machine.pyi
# Purpose: Type information for the part of MicroPython's `machine` used here.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Type information for the part of MicroPython's `machine` used here."""

class Pin:
    OUT: int
    def __init__(self, id: int, mode: int = ..., *, value: int = ...) -> None: ...
    def init(self, mode: int = ..., *, value: int = ...) -> None: ...
    def value(self, x: int) -> None: ...
