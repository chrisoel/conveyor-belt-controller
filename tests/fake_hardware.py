# Project: Conveyor Belt Controller
# File: tests/fake_hardware.py
# Purpose: Simulated Pico: clock, pins and a PIO state machine, without any hardware.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Simulated Pico: clock, pins and a PIO state machine, without any hardware.

The PIO program itself is executed instruction by instruction, so the tests see
the levels the real pins should have at every microsecond. Runs on CPython
and on MicroPython (see micropython_smoke.py).
"""

import sys

TICKS_PERIOD = 1 << 30  # ticks_us() wraps around here, as on the Pico


class Board:
    """Everything that would be on the desk."""

    def __init__(self):
        self.reset()

    def reset(self, start_us=0, call_us=20):
        self.start_us = start_us
        self.now = start_us
        self.call_us = call_us  # simulated run time of one call from Python
        self.gpio = {}  # number -> level set by Pin
        self.on_pio = set()  # pins currently connected to the PIO
        self.pio_levels = 0
        self.pio_base = 0
        self.state_machine = None
        self.history = []  # (time in us, all levels as a bit mask), changes only
        self.events = []  # (time in us, function), in order

    @property
    def elapsed(self):
        return self.now - self.start_us

    @property
    def levels(self):
        mask = 0
        for number, value in self.gpio.items():
            on_pio = number in self.on_pio
            level = self.pio_levels >> (number - self.pio_base) & 1 if on_pio else value
            mask |= level << number
        return mask

    def record(self, time_us):
        levels = self.levels
        if not self.history or self.history[-1][1] != levels:
            self.history.append((time_us, levels))

    def at(self, elapsed_us, function):
        """Call a function at a point in time, e.g. to press Ctrl+C."""
        self.events.append((self.start_us + elapsed_us, function))

    def advance(self, duration_us):
        self.now += duration_us
        if self.state_machine:
            self.state_machine.run_until(self.now)
        while self.events and self.events[0][0] <= self.now:
            self.events.pop(0)[1]()


board = Board()


class Pin:
    OUT = 1

    def __init__(self, number, mode=None, value=None):
        self.number = number
        self.init(mode, value)

    def init(self, mode, value):
        assert mode == Pin.OUT
        board.on_pio.discard(self.number)  # as on the Pico: Pin.OUT takes the pin back
        self.value(value)

    def value(self, level):
        board.gpio[self.number] = level
        board.record(board.now)


class PIO:
    OUT_LOW = 2
    SHIFT_RIGHT = 1
    JOIN_TX = 1


def asm_pio(out_init, out_shiftdir, fifo_join):
    """Collect the instructions of a PIO program, like the real decorator does."""
    assert set(out_init) == {PIO.OUT_LOW}
    assert (out_shiftdir, fifo_join) == (PIO.SHIFT_RIGHT, PIO.JOIN_TX)

    def assemble(function):
        code = []
        labels = {}

        def instruction(name):
            return lambda *args: code.append((name,) + args)

        words = {name: instruction(name) for name in ("set", "pull", "out", "jmp")}
        words.update({name: name for name in ("x", "pins", "noblock", "x_dec")})
        words["wrap_target"] = words["wrap"] = lambda: None
        words["label"] = lambda name: labels.update({name: len(code)})
        namespace = function.__globals__
        namespace.update(words)
        function()
        for name in words:
            del namespace[name]
        return {"code": code, "labels": labels, "pins": len(out_init)}

    return assemble


class StateMachine:
    """Executes `set`, `pull`, `out` and `jmp x_dec` at one microsecond each."""

    def __init__(self, number):
        self.number = number
        self.enabled = False
        self.fifo = []

    def init(self, program, freq, out_base):
        assert freq == 1_000_000
        self.program = program
        self.enabled = False
        self.fifo = []
        self.pc = self.x = self.shift = 0
        board.pio_base = out_base.number
        board.pio_levels = 0
        board.on_pio = set(range(out_base.number, out_base.number + program["pins"]))
        board.state_machine = self

    def active(self, on):
        self.enabled = bool(on)
        self.time = board.now

    def tx_fifo(self):
        board.advance(board.call_us)
        return len(self.fifo)

    def put(self, word):
        assert len(self.fifo) < 8, "put() would block"
        assert 0 <= word < 1 << 30, "would need heap memory on the Pico"
        self.fifo.append(word)

    def run_until(self, end):
        code = self.program["code"]
        while self.enabled and self.time < end:
            step = code[self.pc]
            following = (self.pc + 1) % len(code)
            self.time += 1
            if step[0] == "set":
                self.x = step[2]
            elif step[0] == "pull":
                self.shift = self.fifo.pop(0) if self.fifo else self.x
            elif step[0] == "out":
                bits = self.shift & (1 << step[2]) - 1
                self.shift >>= step[2]
                if step[1] == "pins":
                    board.pio_levels = bits
                    board.record(self.time)
                else:
                    self.x = bits
            elif self.x:  # jmp x_dec, taken: many loops at once
                assert self.program["labels"][step[2]] == self.pc
                loops = min(self.x, end - self.time + 1)
                self.x -= loops
                self.time += loops - 1
                following = self.pc
            self.pc = following


def ticks_us():
    board.advance(board.call_us)
    return board.now % TICKS_PERIOD


def ticks_add(ticks, delta):
    return (ticks + delta) % TICKS_PERIOD


def ticks_diff(end, start):
    half = TICKS_PERIOD // 2
    return (end - start + half) % TICKS_PERIOD - half


def sleep_ms(duration):
    board.advance(duration * 1000)


class _Module:
    def __init__(self, **content):
        for name, value in content.items():
            setattr(self, name, value)


def install():
    """Make `import machine`, `import rp2` and the MicroPython part of `time` work."""
    sys.modules["machine"] = _Module(Pin=Pin)
    sys.modules["rp2"] = _Module(PIO=PIO, StateMachine=StateMachine, asm_pio=asm_pio)
    clock = {
        "ticks_us": ticks_us,
        "ticks_add": ticks_add,
        "ticks_diff": ticks_diff,
        "sleep_ms": sleep_ms,
    }
    if sys.implementation.name == "micropython":
        sys.modules["time"] = _Module(**clock)
    else:
        import time  # noqa: PLC0415

        for name, function in clock.items():
            setattr(time, name, function)
