# Project: Conveyor Belt Controller
# File: tests/helpers.py
# Purpose: Helpers that translate recorded pin levels into motor steps.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Helpers that translate recorded pin levels into motor steps."""

SEQUENCE = [0b0001, 0b0011, 0b0010, 0b0110, 0b0100, 0b1100, 0b1000, 0b1001]


def press_ctrl_c():
    raise KeyboardInterrupt


def steps(board):
    """All coil patterns with their start time, without the phases with all coils off.

    The software driver switches the pins one after the other; the states in
    between have the same time stamp and are dropped.
    """
    last_per_time = {}
    for time_us, levels in board.history:
        last_per_time[time_us] = levels
    return [(time_us, levels) for time_us, levels in last_per_time.items() if levels]


def phases(board, motor):
    """Index in the half-step sequence of one motor (1 or 2) for each step."""
    return [SEQUENCE.index(levels >> 4 * (motor - 1) & 0b1111) for _, levels in steps(board)]
