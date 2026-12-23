# Project: Conveyor Belt Controller
# File: tests/micropython_smoke.py
# Purpose: Runs the package on real MicroPython (Unix port) with simulated pins.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Runs the package on real MicroPython (Unix port) with simulated pins.

    micropython tests/micropython_smoke.py

pytest checks the behaviour in detail; this only proves that the code also
runs on MicroPython, which lacks parts of the Python language and library.
"""

import sys

sys.path[:0] = [".", "tests"]

import fake_hardware

fake_hardware.install()
board = fake_hardware.board
board.record = lambda time_us: None  # the history would fill the small heap

from conveyor import BACKWARD, FAST, FORWARD, SLOW, Component, Conveyor
from conveyor.drivers import PioDriver, SoftwareDriver


class StopAfter(Component):
    def update(self, belt):
        if belt.motors.position >= 500:
            belt.stop()


def press_ctrl_c():
    raise KeyboardInterrupt


for driver_class in (PioDriver, SoftwareDriver):
    board.reset()
    belt = Conveyor(driver_class=driver_class)
    belt.run_forward(seconds=1, speed=FAST)
    belt.run(BACKWARD, minutes=0.01, speed=SLOW)
    assert abs(board.elapsed - 1_600_000) < 10_000, board.elapsed
    assert board.levels == 0

    board.reset()
    belt = Conveyor(driver_class=driver_class)
    belt.add(StopAfter())
    belt.run(FORWARD)
    assert belt.motors.position == 500
    assert board.levels == 0

    board.reset()
    belt = Conveyor(driver_class=driver_class)
    board.at(500_000, press_ctrl_c)
    try:
        belt.run_forward()
    except KeyboardInterrupt:
        pass
    else:
        raise AssertionError("Ctrl+C was swallowed")
    assert board.levels == 0

    try:
        Conveyor(step_ms=0.85, driver_class=driver_class)
    except ValueError:
        pass
    else:
        raise AssertionError("untested speed was accepted")
    print(driver_class.__name__, "ok")
