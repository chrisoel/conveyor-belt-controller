# Project: Conveyor Belt Controller
# File: conveyor/pio_program.py
# Purpose: PIO program that shows one coil pattern per step on eight pins.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# Hardware: Raspberry Pi Pico 2 W, two 28BYJ-48 motors with ULN2003 drivers
# MicroPython: checked with 1.29.0 (Unix port, simulated pins)
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""PIO program that shows one coil pattern per step on eight pins.

Each 32-bit word holds the pattern (bits 0 to 7) and a delay (bits 8 to 31).
The state machine runs at 1 MHz, so one loop of `jmp` is one microsecond.

`pull(noblock)` takes the next word or, if there is none, the content of X,
which was set to 0 just before: pattern 0, no delay. That is the safety
feature: without new words all coils go off by themselves.
"""

import rp2

# Fixed microseconds per step: set, pull, out, out and the last pass of jmp.
OVERHEAD_US = 5


@rp2.asm_pio(
    out_init=(rp2.PIO.OUT_LOW,) * 8,
    out_shiftdir=rp2.PIO.SHIFT_RIGHT,
    fifo_join=rp2.PIO.JOIN_TX,
)
def coil_steps():
    """Show one coil pattern per word and wait for its delay."""
    wrap_target()
    set(x, 0)
    pull(noblock)
    out(pins, 8)
    out(x, 24)
    label("delay")
    jmp(x_dec, "delay")
    wrap()
