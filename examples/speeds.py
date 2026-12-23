# Project: Conveyor Belt Controller
# File: examples/speeds.py
# Purpose: The three fixed speeds one after the other, forward, 10 seconds each.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# Hardware: Raspberry Pi Pico 2 W, two 28BYJ-48 motors with ULN2003 drivers
# MicroPython: checked with 1.29.0 (Unix port, simulated pins)
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""The three fixed speeds one after the other, forward, 10 seconds each.

Copy the package to the Pico first, then:  mpremote run examples/speeds.py
"""

import time

from conveyor import FAST, NORMAL, SLOW, Conveyor

with Conveyor() as belt:
    for name, speed in (("slow", SLOW), ("normal", NORMAL), ("fast", FAST)):
        print("Speed:", name)
        belt.run_forward(seconds=10, speed=speed)
        time.sleep(1)
    print("Done, coils are off")
