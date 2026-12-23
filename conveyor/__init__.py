# Project: Conveyor Belt Controller
# File: conveyor/__init__.py
# Purpose: Controller for the Conveyor Belt V1.0: two 28BYJ-48 motors on a Raspberry Pi Pico 2 W.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# Hardware: Raspberry Pi Pico 2 W, two 28BYJ-48 motors with ULN2003 drivers
# MicroPython: checked with 1.29.0 (Unix port, simulated pins)
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Controller for the Conveyor Belt V1.0: two 28BYJ-48 motors on a Raspberry Pi Pico 2 W.

Example:
    from conveyor import BACKWARD, SLOW, Conveyor

    belt = Conveyor()
    belt.run_forward(seconds=30)
    belt.run(BACKWARD, minutes=5, speed=SLOW)
"""

from conveyor.belt import Conveyor
from conveyor.component import Component
from conveyor.motors import BACKWARD, FAST, FORWARD, NORMAL, SLOW

__version__ = "0.2.0"
__all__ = (
    "BACKWARD",
    "FAST",
    "FORWARD",
    "NORMAL",
    "SLOW",
    "Component",
    "Conveyor",
    "__version__",
)
