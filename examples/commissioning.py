# Project: Conveyor Belt Controller
# File: examples/commissioning.py
# Purpose: First run of a newly built belt: forward and backward, 10 seconds each.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# Hardware: Raspberry Pi Pico 2 W, two 28BYJ-48 motors with ULN2003 drivers
# MicroPython: checked with 1.29.0 (Unix port, simulated pins)
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""First run of a newly built belt: forward and backward, 10 seconds each.

Copy the package to the Pico first, then:  mpremote run examples/commissioning.py
"""

import time

from conveyor import Conveyor

with Conveyor() as belt:
    print("Forward for 10 s")
    belt.run_forward(seconds=10)
    time.sleep(1)
    print("Backward for 10 s")
    belt.run_backward(seconds=10)
    print("Done, coils are off")
