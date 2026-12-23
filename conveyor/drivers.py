# Project: Conveyor Belt Controller
# File: conveyor/drivers.py
# Purpose: Two ways to get the coil patterns onto the pins, behind one interface.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# Hardware: Raspberry Pi Pico 2 W, two 28BYJ-48 motors with ULN2003 drivers
# MicroPython: checked with 1.29.0 (Unix port, simulated pins)
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Two ways to get the coil patterns onto the pins, behind one interface.

`PioDriver` (default) lets one PIO state machine switch all eight pins in the
same clock cycle and time the steps in hardware. `SoftwareDriver` does the
same in a plain Python loop: easier to follow, works on any pins, but every
delay in Python shows up in the motion.
"""

import time

import rp2
from machine import Pin

from conveyor.pio_program import OVERHEAD_US, coil_steps

# The import is only for type checkers; motors.py imports this module.
TYPE_CHECKING = False
if TYPE_CHECKING:
    from conveyor.motors import StepPlan


class Driver:
    """Common interface; a driver runs one `StepPlan` at a time.

    Attributes:
        steps_done: Half steps of the current or last run.
        interruptions: How often steps came too late and the soft start was repeated.
    """

    def __init__(self, pins: tuple[int, ...]) -> None:
        """Set all pins to output, coils off.

        Args:
            pins: GPIO numbers; bit i of a pattern belongs to pin i.
        """
        self._pins = [Pin(number, Pin.OUT, value=0) for number in pins]
        self._patterns: tuple[int, ...] = ()
        self._phase = 0
        self._direction = 1
        self._plan: StepPlan | None = None
        self.steps_done = 0
        self.interruptions = 0

    def start(
        self, patterns: tuple[int, ...], phase: int, direction: int, plan: "StepPlan"
    ) -> None:
        """Begin a run.

        Args:
            patterns: The eight coil patterns for all pins.
            phase: Index of the pattern shown last, 0 to 7.
            direction: 1 or -1, order in which the patterns are used.
            plan: Speed and number of steps.
        """
        self._patterns = patterns
        self._phase = phase
        self._direction = direction
        self._plan = plan
        self.steps_done = 0
        self.interruptions = 0
        self._begin(plan)

    def service(self) -> bool:
        """Do what is due now, without waiting.

        Returns:
            True while steps are left, False when all are done.
        """
        return self._plan is not None and self._continue(self._plan)

    def idle(self) -> None:
        """Wait a moment if the driver has time between two `service()` calls."""

    def release(self) -> None:
        """Switch all coils off, even if Ctrl+C is pressed again meanwhile.

        Raises:
            KeyboardInterrupt: Ctrl+C was pressed meanwhile; the coils are off.
        """
        interrupt = None
        while True:
            try:
                self._halt()
                for pin in self._pins:
                    pin.init(Pin.OUT, value=0)
                self._plan = None
                break
            except KeyboardInterrupt as error:
                interrupt = error
        if interrupt is not None:
            raise interrupt

    def _next_pattern(self) -> int:
        self._phase = (self._phase + self._direction) % 8
        return self._patterns[self._phase]

    def _begin(self, plan: "StepPlan") -> None:
        raise NotImplementedError

    def _continue(self, plan: "StepPlan") -> bool:
        raise NotImplementedError

    def _halt(self) -> None:
        """Stop whatever could still change the pins."""


class PioDriver(Driver):
    """All pins from one state machine; needs exactly eight consecutive GPIOs.

    The state machine takes one word per step from its queue. Eight words fit,
    so Python may be late by up to eight steps (8 ms at full speed). If the queue
    runs empty, because the run is over or because the program hangs, the
    state machine itself switches all coils off.
    """

    QUEUE_LENGTH = 8
    _SWITCH_OFF = 0  # pattern 0, shortest delay

    def __init__(self, pins: tuple[int, ...], state_machine: int = 0) -> None:
        """Set all pins to output, coils off.

        Args:
            pins: Eight consecutive GPIO numbers in ascending order.
            state_machine: Number of the PIO state machine to use.

        Raises:
            ValueError: The pins are not eight consecutive ones.
        """
        if len(pins) != 8 or tuple(pins) != tuple(range(pins[0], pins[0] + 8)):
            raise ValueError("PioDriver needs eight consecutive pins, use SoftwareDriver")
        super().__init__(pins)
        self._state_machine = rp2.StateMachine(state_machine)
        self._queued = 0
        self._all_queued = False
        self._active = False

    def _begin(self, plan: "StepPlan") -> None:
        self._queued = 0
        self._all_queued = False
        # init() also empties the queue and connects the pins to the PIO.
        self._state_machine.init(coil_steps, freq=1_000_000, out_base=self._pins[0])
        self._active = True
        self._fill_queue(plan)
        self._state_machine.active(1)

    def _fill_queue(self, plan: "StepPlan") -> None:
        put = self._state_machine.put
        level = self._state_machine.tx_fifo
        while not self._all_queued and level() < self.QUEUE_LENGTH:
            if plan.steps is not None and self._queued >= plan.steps:
                put(self._SWITCH_OFF)
                self._all_queued = True
            else:
                delay = max(plan.next_delay_us() - OVERHEAD_US, 0)
                put(self._next_pattern() | delay << 8)
                self._queued += 1

    def _continue(self, plan: "StepPlan") -> bool:
        if self._state_machine.tx_fifo() == 0:
            if self._all_queued:
                self.steps_done = self._queued
                return False
            self.interruptions += 1
            plan.restart_ramp()
        self._fill_queue(plan)
        self._count_steps()
        return True

    def _count_steps(self) -> None:
        waiting = self._state_machine.tx_fifo()
        if self._all_queued and waiting:
            waiting -= 1  # the final "switch off" is not a step
        self.steps_done = self._queued - waiting

    def idle(self) -> None:
        """Sleep for one millisecond; the queue lasts much longer."""
        time.sleep_ms(1)

    def _halt(self) -> None:
        if self._active:
            self._state_machine.active(0)
            self._count_steps()
            self._active = False


class SoftwareDriver(Driver):
    """Plain Python; `service()` must be called several times per step."""

    def __init__(self, pins: tuple[int, ...]) -> None:
        """Set all pins to output, coils off.

        Args:
            pins: GPIO numbers in any order.
        """
        super().__init__(pins)
        self._due = 0

    def _begin(self, plan: "StepPlan") -> None:
        self._due = time.ticks_us()

    def _continue(self, plan: "StepPlan") -> bool:
        # ticks_us() wraps around after about 18 minutes; ticks_add() and
        # ticks_diff() account for that, a normal comparison would not.
        now = time.ticks_us()
        late = time.ticks_diff(now, self._due)
        if late < 0:
            return True
        if plan.steps is not None and self.steps_done >= plan.steps:
            return False
        if late > plan.step_us:
            # Do not catch up with a burst of steps the motors cannot follow.
            self.interruptions += 1
            plan.restart_ramp()
            self._due = now
        pattern = self._next_pattern()
        for pin in self._pins:
            pin.value(pattern & 1)
            pattern >>= 1
        self.steps_done += 1
        self._due = time.ticks_add(self._due, plan.next_delay_us())
        return True
