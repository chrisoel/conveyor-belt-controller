"""First run of a newly built belt: forward and backward, 10 seconds each.

Copy the package to the Pico first, then:  mpremote run examples/commissioning.py
"""

import time

from conveyor import Conveyor

with Conveyor() as belt:
    print("Forward for 10 s")
    belt.run_forward(seconds=10)
    time.sleep(1)
    print("Backward for 10 s")
    belt.run_backward(seconds=10)
    print("Done, coils are off")
