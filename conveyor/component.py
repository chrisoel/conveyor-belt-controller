"""Base class for everything that will be added to the belt later."""

# The import is only for type checkers; belt.py imports this module.
TYPE_CHECKING = False
if TYPE_CHECKING:
    from conveyor.belt import Conveyor


class Component:
    """Sensor, light, reader, gripper ...: override what you need.

    All methods run between two motor steps and must return quickly (less than
    5 ms). Longer work has to be split up, or call `belt.motors.service()`
    in between.
    """

    def on_start(self, belt: "Conveyor") -> None:
        """The belt is about to start."""

    def update(self, belt: "Conveyor") -> None:
        """Called again and again; may call `belt.stop()` or `belt.start()`."""

    def on_stop(self, belt: "Conveyor") -> None:
        """The belt has stopped, all coils are off."""
