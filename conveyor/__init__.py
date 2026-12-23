"""Controller for the Conveyor Belt V1.0: two 28BYJ-48 motors on a Raspberry Pi Pico 2 W.

from conveyor import BACKWARD, Conveyor

belt = Conveyor()
belt.run_forward(seconds=30)
belt.run(BACKWARD, minutes=5)
"""

from conveyor.belt import Conveyor
from conveyor.component import Component
from conveyor.motors import BACKWARD, FORWARD

__version__ = "0.1.0"
__all__ = ("BACKWARD", "FORWARD", "Component", "Conveyor", "__version__")
