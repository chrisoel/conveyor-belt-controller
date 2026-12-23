"""Controller for the Conveyor Belt V1.0: two 28BYJ-48 motors on a Raspberry Pi Pico 2 W.

from conveyor import BACKWARD, SLOW, Conveyor

belt = Conveyor()
belt.run_forward(seconds=30)
belt.run(BACKWARD, minutes=5, speed=SLOW)
"""

from conveyor.belt import Conveyor
from conveyor.component import Component
from conveyor.motors import BACKWARD, FAST, FORWARD, NORMAL, SLOW

__version__ = "0.2.0"
__all__ = (
    "BACKWARD",
    "FAST",
    "FORWARD",
    "NORMAL",
    "SLOW",
    "Component",
    "Conveyor",
    "__version__",
)
