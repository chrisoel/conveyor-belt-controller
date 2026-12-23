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
    """Add up the given parts; None if no part is given (continuous run)."""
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
        return self

    def __exit__(self, *_exc: object) -> None:
        self.stop()

    @property
    def running(self) -> bool:
        return self.motors.running

    def add(self, component: Component) -> None:
        """Add a component; it is then updated together with the motors."""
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
        """Run and wait until the time is up; without a time until Ctrl+C or `stop()`."""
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
        self.run(FORWARD, seconds, minutes, hours, speed, step_ms)

    def run_backward(
        self,
        seconds: float | None = None,
        minutes: float | None = None,
        hours: float | None = None,
        speed: int | None = None,
        step_ms: float | None = None,
    ) -> None:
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
        """Start and return at once; then call `update()` at least every 5 ms."""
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
        """Supply the motors and update the components. Returns False when stopped."""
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
