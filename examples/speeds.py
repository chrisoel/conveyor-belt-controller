"""The three fixed speeds one after the other, forward, 10 seconds each.

Copy the package to the Pico first, then:  mpremote run examples/speeds.py
"""

import time

from conveyor import FAST, NORMAL, SLOW, Conveyor

with Conveyor() as belt:
    for name, speed in (("slow", SLOW), ("normal", NORMAL), ("fast", FAST)):
        print("Speed:", name)
        belt.run_forward(seconds=10, speed=speed)
        time.sleep(1)
    print("Done, coils are off")
