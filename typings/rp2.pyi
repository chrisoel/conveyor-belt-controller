# Project: Conveyor Belt Controller
# File: typings/rp2.pyi
# Purpose: Type information for the part of MicroPython's `rp2` used here.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Type information for the part of MicroPython's `rp2` used here."""

from collections.abc import Callable
from typing import Any

from machine import Pin

class PIO:
    OUT_LOW: int
    SHIFT_RIGHT: int
    JOIN_TX: int

class StateMachine:
    def __init__(self, id: int) -> None: ...
    def init(self, program: Any, freq: int = ..., *, out_base: Pin = ...) -> None: ...
    def active(self, value: int) -> bool: ...
    def put(self, value: int) -> None: ...
    def tx_fifo(self) -> int: ...

def asm_pio(**kw: Any) -> Callable[[Callable[[], None]], Any]: ...
