# Project: Conveyor Belt Controller
# File: conveyor/motors.py
# Purpose: Stepper motors 28BYJ-48 on ULN2003 driver boards.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# Hardware: Raspberry Pi Pico 2 W, two 28BYJ-48 motors with ULN2003 drivers
# MicroPython: checked with 1.29.0 (Unix port, simulated pins)
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Stepper motors 28BYJ-48 on ULN2003 driver boards.

A `StepperMotor` knows its pins and which way round it is mounted. A
`MotorGroup` runs any number of them in lockstep: every step is one bit
pattern for all pins together, so the motors cannot drift apart.
"""

from conveyor.drivers import Driver

FORWARD = 1
BACKWARD = -1

HALF_STEPS_PER_REV = 4096  # output shaft of the 28BYJ-48, half-step mode

FASTEST_TESTED_STEP_MS = 1.0  # 15 rpm: works both ways with load on the real belt
SLOWEST_STEP_MS = 100.0

# Fixed speeds, to be used like FORWARD and BACKWARD.
SLOW = 1
NORMAL = 2
FAST = 3

SPEED_STEP_MS = {
    SLOW: 2.4,  # 6 rpm, not yet tried on the real belt
    NORMAL: 1.2,  # 12 rpm
    FAST: FASTEST_TESTED_STEP_MS,  # 15 rpm
}

# Coil patterns of one motor; bit 0 is IN1, bit 3 is IN4.
HALF_STEPS = (0b0001, 0b0011, 0b0010, 0b0110, 0b0100, 0b1100, 0b1000, 0b1001)

# Soft start: begin with twice the step time (at most 4 ms), get 10 us faster per step.
_RAMP_FACTOR = 2
_RAMP_LIMIT_US = 4000
_RAMP_DECREMENT_US = 10


def step_time_us(step_ms: float, allow_untested: bool = False) -> int:
    """Check a step time and convert it.

    Args:
        step_ms: Time per half step in milliseconds, above 0 and at most 100.
        allow_untested: Only print a warning for times below the tested 1.0 ms.

    Returns:
        Time per half step in microseconds.

    Raises:
        ValueError: The time is out of range or faster than tested.
    """
    if not 0 < step_ms <= SLOWEST_STEP_MS:
        raise ValueError("step_ms must be above 0 and at most %g" % SLOWEST_STEP_MS)
    step_us = max(1, round(step_ms * 1000))
    if step_us < round(FASTEST_TESTED_STEP_MS * 1000):
        message = "step_ms=%g is faster than the tested limit of %g ms (15 rpm)" % (
            step_ms,
            FASTEST_TESTED_STEP_MS,
        )
        if not allow_untested:
            raise ValueError(message)
        print("WARNING: " + message + ", the belt may stall")
    return step_us


def choose_step_us(speed: int | None, step_ms: float | None, allow_untested: bool = False) -> int:
    """Get the step time from either a fixed speed or a free step time.

    Args:
        speed: SLOW, NORMAL or FAST, or None if `step_ms` is given.
        step_ms: Time per half step in milliseconds, or None if `speed` is given.
        allow_untested: Only print a warning if `step_ms` is below the tested 1.0 ms.

    Returns:
        Time per half step in microseconds.

    Raises:
        ValueError: Both or an unknown speed given, or `step_ms` not allowed.
    """
    if step_ms is not None:
        if speed is not None:
            raise ValueError("give either speed or step_ms, not both")
        return step_time_us(step_ms, allow_untested)
    if speed not in SPEED_STEP_MS:
        raise ValueError("speed must be SLOW, NORMAL or FAST")
    return step_time_us(SPEED_STEP_MS[speed])


class StepPlan:
    """Timing of one run: soft start, then constant speed for a number of steps.

    Only integers are used, so a run of many hours is as exact as a short one
    (the Pico has 32-bit floats).

    Attributes:
        step_us: Time per half step in microseconds after the soft start.
        steps: Number of half steps, or None for a continuous run.
    """

    def __init__(self, step_us: int, duration_ms: int | None = None) -> None:
        """Calculate the number of steps for a run.

        Args:
            step_us: Time per half step in microseconds after the soft start.
            duration_ms: Run time in milliseconds, or None for a continuous run.
        """
        self.step_us = step_us
        self._ramp_start_us = max(step_us, min(step_us * _RAMP_FACTOR, _RAMP_LIMIT_US))
        self._delay_us = self._ramp_start_us
        self.steps = None if duration_ms is None else self._steps_within(duration_ms * 1000)

    def _steps_within(self, duration_us: int) -> int:
        """Number of steps that fit into the duration, soft start included (at least one)."""
        steps = 0
        remaining = duration_us
        while self._delay_us > self.step_us and remaining >= self._delay_us:
            remaining -= self.next_delay_us()
            steps += 1
        ramp_finished = self._delay_us == self.step_us
        self.restart_ramp()
        if ramp_finished:
            steps += remaining // self.step_us
        return max(1, steps)

    def next_delay_us(self) -> int:
        """Get the time for the next step and advance the soft start.

        Returns:
            Time in microseconds.
        """
        delay = self._delay_us
        if delay > self.step_us:
            self._delay_us = max(self.step_us, delay - _RAMP_DECREMENT_US)
        return delay

    def restart_ramp(self) -> None:
        """Start softly again, e.g. after the motors had to pause."""
        self._delay_us = self._ramp_start_us


class StepperMotor:
    """One 28BYJ-48 motor on a ULN2003 driver board."""

    def __init__(self, pins: tuple[int, int, int, int], inverted: bool = False) -> None:
        """Describe the motor; no pin is touched yet.

        Args:
            pins: GPIO numbers wired to IN1, IN2, IN3, IN4.
            inverted: True if the motor is mounted the other way round.

        Raises:
            ValueError: Not exactly four pins.
        """
        if len(pins) != 4:
            raise ValueError("a motor needs four pins (IN1 to IN4)")
        self.pins = tuple(pins)
        self.inverted = inverted

    def pattern(self, phase: int) -> int:
        """Get the coil pattern of this motor.

        Args:
            phase: Phase of the group, 0 to 7.

        Returns:
            Four bits, bit 0 is IN1.
        """
        return HALF_STEPS[(-phase if self.inverted else phase) % 8]


class MotorGroup:
    """Motors that always move together, step by step.

    Attributes:
        motors: The motors.
        driver: The driver that switches the pins.
        running: True during a run.
    """

    def __init__(self, motors: tuple[StepperMotor, ...], driver_class: type[Driver]) -> None:
        """Take over the pins of all motors; all coils are off afterwards.

        Args:
            motors: The motors.
            driver_class: `PioDriver` or `SoftwareDriver`.

        Raises:
            ValueError: A pin is used twice, or the driver cannot use these pins.
        """
        self.motors = tuple(motors)
        pins = tuple(pin for motor in self.motors for pin in motor.pins)
        if len(set(pins)) != len(pins):
            raise ValueError("a pin is used twice")
        self.driver = driver_class(pins)
        self._patterns = tuple(self._pattern(phase) for phase in range(8))
        self._position = 0
        self._direction = FORWARD
        self.running = False

    def _pattern(self, phase: int) -> int:
        bits = 0
        for index, motor in enumerate(self.motors):
            bits |= motor.pattern(phase) << (4 * index)
        return bits

    @property
    def position(self) -> int:
        """Half steps since the object was created; forward counts up, backward down."""
        if self.running:
            return self._position + self._direction * self.driver.steps_done
        return self._position

    def start(self, direction: int, plan: StepPlan) -> None:
        """Start moving; `service()` must then be called regularly.

        Args:
            direction: FORWARD or BACKWARD.
            plan: Speed and number of steps.

        Raises:
            ValueError: Invalid direction.
        """
        if direction not in (FORWARD, BACKWARD):
            raise ValueError("direction must be FORWARD (1) or BACKWARD (-1)")
        self.stop()
        self._direction = direction
        # The coil phase continues where the last run ended, so nothing jumps.
        self.driver.start(self._patterns, self._position % 8, direction, plan)
        self.running = True

    def service(self) -> bool:
        """Keep the motors supplied with steps, without waiting.

        Returns:
            True while the motors are running, False when the run is over.
        """
        if self.running and not self.driver.service():
            self.stop()
        return self.running

    def stop(self) -> None:
        """Stop at once and switch all coils off. May be called at any time."""
        self.driver.release()
        self._position = self.position
        self.running = False
