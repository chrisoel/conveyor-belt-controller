# Project: Conveyor Belt Controller
# File: conveyor/belt.py
# Purpose: The conveyor belt: two motors, run times and components.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# Hardware: Raspberry Pi Pico 2 W, two 28BYJ-48 motors with ULN2003 drivers
# MicroPython: checked with 1.29.0 (Unix port, simulated pins)
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""The conveyor belt: two motors, run times and components."""

from conveyor.component import Component
from conveyor.drivers import Driver, PioDriver
from conveyor.motors import (
    BACKWARD,
    FORWARD,
    NORMAL,
    MotorGroup,
    StepperMotor,
    StepPlan,
    choose_step_us,
)


def duration_ms(seconds: float | None, minutes: float | None, hours: float | None) -> int | None:
    """Add up the parts of a run time.

    Args:
        seconds: Run time in seconds, or None.
        minutes: Run time in minutes, or None.
        hours: Run time in hours, or None.

    Returns:
        The sum in milliseconds, or None for a continuous run if no part is given.

    Raises:
        ValueError: A part is negative or not finite, or the sum is 0.
    """
    total = None
    for value, factor in ((seconds, 1000), (minutes, 60_000), (hours, 3_600_000)):
        if value is None:
            continue
        if not 0 <= value < float("inf"):
            raise ValueError("a duration must be a positive number")
        total = (total or 0) + round(value * factor)
    if total is not None and total <= 0:
        raise ValueError("the duration must be longer than 0")
    return total


class Conveyor:
    """Conveyor Belt V1.0 with motor 1 on GP0 to GP3 and motor 2 on GP4 to GP7.

    The motors sit diagonally opposite each other, therefore motor 2 turns the
    other way round. Leaving a `with` block always switches the coils off.

    The speed is SLOW, NORMAL (default) or FAST, or a free `step_ms`. Every run
    can choose its own; without one it uses the speed given here.
    """

    def __init__(
        self,
        step_ms: float | None = None,
        driver_class: type[Driver] = PioDriver,
        allow_untested_speed: bool = False,
        speed: int | None = None,
    ) -> None:
        """Prepare the pins; all coils are off afterwards.

        Args:
            step_ms: Free step time in milliseconds per half step, instead of `speed`.
            driver_class: `PioDriver` or `SoftwareDriver`.
            allow_untested_speed: Only warn if `step_ms` is below the tested 1.0 ms.
            speed: SLOW, NORMAL (default) or FAST.

        Raises:
            ValueError: Unknown or untested speed, or both `speed` and `step_ms` given.
        """
        if speed is None and step_ms is None:
            speed = NORMAL
        self._allow_untested = allow_untested_speed
        self._step_us = choose_step_us(speed, step_ms, allow_untested_speed)
        self.motors = MotorGroup(
            (StepperMotor((0, 1, 2, 3)), StepperMotor((4, 5, 6, 7), inverted=True)),
            driver_class,
        )
        self._components: list[Component] = []
        self._started = False

    def __enter__(self) -> "Conveyor":
        """Return the belt itself for `with Conveyor() as belt`."""
        return self

    def __exit__(self, *_exc: object) -> None:
        """Stop the belt, also after an error."""
        self.stop()

    @property
    def running(self) -> bool:
        """True while the motors are running."""
        return self.motors.running

    def add(self, component: Component) -> None:
        """Add a component; it is then updated together with the motors.

        Args:
            component: Object derived from `Component`.
        """
        self._components.append(component)

    # --- run and wait -----------------------------------------------------

    def run(
        self,
        direction: int,
        seconds: float | None = None,
        minutes: float | None = None,
        hours: float | None = None,
        speed: int | None = None,
        step_ms: float | None = None,
    ) -> None:
        """Run and wait until the time is up; without a time until Ctrl+C or `stop()`.

        Args:
            direction: FORWARD or BACKWARD.
            seconds: Run time in seconds.
            minutes: Run time in minutes, added to the other parts.
            hours: Run time in hours, added to the other parts.
            speed: SLOW, NORMAL or FAST; default is the speed of the belt.
            step_ms: Free step time in milliseconds per half step, instead of `speed`.

        Raises:
            ValueError: Invalid direction, duration or speed. The belt is stopped then.
        """
        try:
            self.start(direction, seconds, minutes, hours, speed, step_ms)
            while self.update():
                self.motors.driver.idle()
        finally:
            self.stop()

    def run_forward(
        self,
        seconds: float | None = None,
        minutes: float | None = None,
        hours: float | None = None,
        speed: int | None = None,
        step_ms: float | None = None,
    ) -> None:
        """Run forward and wait; without a time until Ctrl+C or `stop()`.

        Args:
            seconds: Run time in seconds.
            minutes: Run time in minutes, added to the other parts.
            hours: Run time in hours, added to the other parts.
            speed: SLOW, NORMAL or FAST; default is the speed of the belt.
            step_ms: Free step time in milliseconds per half step, instead of `speed`.

        Raises:
            ValueError: Invalid duration or speed. The belt is stopped then.
        """
        self.run(FORWARD, seconds, minutes, hours, speed, step_ms)

    def run_backward(
        self,
        seconds: float | None = None,
        minutes: float | None = None,
        hours: float | None = None,
        speed: int | None = None,
        step_ms: float | None = None,
    ) -> None:
        """Run backward and wait; without a time until Ctrl+C or `stop()`.

        Args:
            seconds: Run time in seconds.
            minutes: Run time in minutes, added to the other parts.
            hours: Run time in hours, added to the other parts.
            speed: SLOW, NORMAL or FAST; default is the speed of the belt.
            step_ms: Free step time in milliseconds per half step, instead of `speed`.

        Raises:
            ValueError: Invalid duration or speed. The belt is stopped then.
        """
        self.run(BACKWARD, seconds, minutes, hours, speed, step_ms)

    # --- run alongside your own loop ----------------------------------------

    def start(
        self,
        direction: int,
        seconds: float | None = None,
        minutes: float | None = None,
        hours: float | None = None,
        speed: int | None = None,
        step_ms: float | None = None,
    ) -> None:
        """Start and return at once; then call `update()` at least every 5 ms.

        A belt that is already running is stopped first.

        Args:
            direction: FORWARD or BACKWARD.
            seconds: Run time in seconds.
            minutes: Run time in minutes, added to the other parts.
            hours: Run time in hours, added to the other parts.
            speed: SLOW, NORMAL or FAST; default is the speed of the belt.
            step_ms: Free step time in milliseconds per half step, instead of `speed`.

        Raises:
            ValueError: Invalid direction, duration or speed. The belt is stopped then.
        """
        try:
            step_us = self._step_us
            if speed is not None or step_ms is not None:
                step_us = choose_step_us(speed, step_ms, self._allow_untested)
            plan = StepPlan(step_us, duration_ms(seconds, minutes, hours))
            self.stop()
            self._started = True
            for component in self._components:
                component.on_start(self)
            self.motors.start(direction, plan)
        except BaseException:
            self.stop()
            raise

    def update(self) -> bool:
        """Supply the motors with steps and update the components.

        If a component raises an exception, the belt is stopped and the exception passed on.

        Returns:
            True while the belt is running, False when it has stopped.
        """
        try:
            self.motors.service()
            for component in self._components:
                component.update(self)
        except BaseException:
            self.stop()
            raise
        if not self.running:
            self.stop()
        return self.running

    def stop(self) -> None:
        """Stop at once, all coils off. Allowed at any time, also when stopped."""
        self.motors.stop()
        if self._started:
            self._started = False
            try:
                for component in self._components:
                    component.on_stop(self)
            finally:
                self.motors.stop()  # whatever a component did: stopped means stopped
