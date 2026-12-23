# Project: Conveyor Belt Controller
# File: conveyor/component.py
# Purpose: Base class for everything that will be added to the belt later.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# Hardware: Raspberry Pi Pico 2 W, two 28BYJ-48 motors with ULN2003 drivers
# MicroPython: checked with 1.29.0 (Unix port, simulated pins)
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Base class for everything that will be added to the belt later."""

# The import is only for type checkers; belt.py imports this module.
TYPE_CHECKING = False
if TYPE_CHECKING:
    from conveyor.belt import Conveyor


class Component:
    """Sensor, light, reader, gripper ...: override what you need.

    All methods run between two motor steps and must return quickly (less than
    5 ms). Longer work has to be split up, or call `belt.motors.service()`
    in between.
    """

    def on_start(self, belt: "Conveyor") -> None:
        """React to the belt being about to start.

        Args:
            belt: The belt this component was added to.
        """

    def update(self, belt: "Conveyor") -> None:
        """Do a short piece of work; called again and again by `belt.update()`.

        Args:
            belt: The belt; `belt.stop()` and `belt.start()` are allowed here.
        """

    def on_stop(self, belt: "Conveyor") -> None:
        """React to the belt having stopped; all coils are off.

        Args:
            belt: The belt; it cannot be started again from here.
        """
