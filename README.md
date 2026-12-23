# Conveyor Belt Controller

**English** · [Deutsch](README.de.md)

[![CI](https://github.com/chrisoel/conveyor-belt-controller/actions/workflows/ci.yml/badge.svg)](https://github.com/chrisoel/conveyor-belt-controller/actions/workflows/ci.yml)
[![Coverage](https://img.shields.io/badge/Coverage-100%25-brightgreen)](pyproject.toml)
[![Licence](https://img.shields.io/badge/Licence-MIT-blue)](LICENSE)

MicroPython code for the 3D-printed **Conveyor Belt V1.0**, a training model for
technicians. A Raspberry Pi Pico 2 W drives two 28BYJ-48 stepper motors in lockstep.

**🖨️ Print files and assembly guide: [Conveyor Belt on Printables](https://www.printables.com/model/1953231-conveyor-belt-v10-screwless-3d-printed-training-mo)**

[![Video: the conveyor belt in action](docs/video.jpg)](https://youtu.be/ZipeTHm-qhY)

**[▶️ Watch the conveyor belt on YouTube](https://youtu.be/ZipeTHm-qhY)**

The code belongs to version **V1.0** of the model, not to the earlier V0.7.

- Run forward or backward, continuously or for seconds, minutes or hours
- Three fixed speeds: slow, normal, fast
- Both motors switched in the same clock cycle by the Pico's PIO
- All coils off after the end, a stop, Ctrl+C or an error
- Object-oriented, so that sensors, lights or a gripper can be added later

## ⚠️ What has been tested

| | Real belt | Simulation |
| --- | --- | --- |
| `SLOW`, `NORMAL` and `FAST` with the PIO driver, 6 s forward and 6 s backward each | yes, version 1.0 | yes |
| `NORMAL` with the software driver, 6 s forward and 6 s backward | yes, version 1.0 | yes |
| Stopping with `mpremote soft-reset` | yes, version 1.0 | no |
| 15 rpm with load | only with the **earlier program** this code is based on | no |
| `NORMAL` with the PIO driver, 5 min forward and 5 min backward | yes, version 1.0 | yes |
| `NORMAL` with the PIO driver, 1 hour forward and 1 hour backward | yes, version 1.0; motors only slightly warm | one hour per driver |

MicroPython version used: **1.29.0**, on the Pico 2 W and for the tests on the computer.

Please stay with the belt during the first runs. This is a training model;
stopping in software is **not an emergency stop**. To stop reliably, switch off
the 5 V supply.

## Wiring

| Pico 2 W | ULN2003 board | Motor |
| --- | --- | --- |
| GP0, GP1, GP2, GP3 | IN1, IN2, IN3, IN4 | Motor 1 |
| GP4, GP5, GP6, GP7 | IN1, IN2, IN3, IN4 | Motor 2 |
| GND | − of both boards and of the 5 V supply | |

- The motors get their 5 V from a **separate supply** (5 V, 2 A), not from the Pico.
- The Pico is powered through USB. All GND must be connected.
- Use the **5 V version** of the 28BYJ-48.
- The motors sit diagonally opposite each other, so motor 2 has to turn the other
  way round. The code does that; do not swap any wires.

## Installation

1. Install [MicroPython for the Pico 2 W](https://micropython.org/download/RPI_PICO2_W/).
   Tested with version **1.29.0**; other versions have not been tried.
2. Install the transfer tool on your computer: `pip install mpremote`
3. Download this repository, open a terminal in its folder and copy the package:

   ```bash
   mpremote cp -r conveyor :
   ```

There is no `main.py`: nothing moves until you start it.

## First run

Forward and backward, 10 seconds each:

```bash
mpremote run examples/commissioning.py
```

One command per run:

```bash
mpremote exec "from conveyor import Conveyor; Conveyor().run_forward(seconds=30)"
mpremote exec "from conveyor import Conveyor; Conveyor().run_backward(minutes=5)"
```

> **Ctrl+C during `mpremote exec` or `mpremote run` only ends the program on your
> computer. The belt keeps running.** Stop it with `mpremote soft-reset`.

For continuous runs use the prompt of the Pico, there Ctrl+C stops the belt.
Start `mpremote` and enter:

```python
from conveyor import BACKWARD, FORWARD, Conveyor

belt = Conveyor()
belt.run_forward()  # until Ctrl+C
belt.run_backward()  # until Ctrl+C
belt.run(FORWARD, seconds=30)
belt.run(BACKWARD, minutes=5)
belt.run(FORWARD, hours=1, minutes=30)  # parts are added up
```

Leave the prompt with Ctrl+X.

## Speed

| `speed` | `step_ms` | Speed | Result on the real belt |
| --- | --- | --- | --- |
| `SLOW` | 2.4 | 6 rpm, about 6 mm/s | works both ways |
| `NORMAL` (default) | 1.2 | 12 rpm, about 12 mm/s | works both ways |
| `FAST` | 1.0 | 15 rpm, about 15 mm/s | works both ways, with load in the earlier program: **the limit** |
| – | 0.85 | 17 rpm | forward only (earlier program) |
| – | 0.77 | 19 rpm | belt stalls with load (earlier program) |

```python
from conveyor import FAST, SLOW, Conveyor

belt = Conveyor(speed=SLOW)  # for all runs
belt.run_forward(speed=FAST, seconds=30)  # only for this run
belt.run_backward(seconds=30)  # slow again
```

All three one after the other: `mpremote run examples/speeds.py`

Other speeds are possible with `step_ms` (milliseconds per half step) in the same
places, for example `Conveyor(step_ms=2.0)`. Use either `speed` or `step_ms`, not
both. Values below 1.0 are refused; `Conveyor(step_ms=0.9, allow_untested_speed=True)`
only prints a warning instead.

## Using it in your own program

`run…()` waits until the run is over. `start()` returns at once; then call
`update()` at least every 5 ms:

```python
with Conveyor() as belt:  # coils off at the end, even after an error
    belt.start(FORWARD, minutes=2)
    while belt.update():
        pass  # your own short tasks
```

Later parts such as light barriers, traffic lights, RFID readers, motion sensors
or grippers are derived from `Component`. None of them is included yet. As an example,
a light barrier that stops the belt:

```python
from machine import Pin
from conveyor import Component, Conveyor


class LightBarrier(Component):
    def __init__(self, pin):
        self.input = Pin(pin, Pin.IN, Pin.PULL_UP)

    def update(self, belt):
        if self.input.value() == 0:
            belt.stop()


belt = Conveyor()
belt.add(LightBarrier(15))
belt.run_forward()
```

`belt.motors.position` counts the half steps (4096 per revolution). They are
commanded steps; the motors do not report whether they really followed.

## PIO or software?

By default a PIO state machine produces the steps. If the program hangs, it switches the
coils off by itself. The same in plain Python, for comparison or other pins:

```python
from conveyor.drivers import SoftwareDriver

belt = Conveyor(driver_class=SoftwareDriver)
```

The reasons are in [docs/pio-decision.md](docs/pio-decision.md).

## Development

The tests need no hardware; clock, pins and PIO are simulated.

```bash
pip install -r requirements-dev.txt
pytest
```

More in [CONTRIBUTING.md](CONTRIBUTING.md), changes in [CHANGELOG.md](CHANGELOG.md),
security in [SECURITY.md](SECURITY.md). [`sbom/`](sbom/conveyor-belt-controller.cdx.json)
contains a software bill of materials in CycloneDX 1.7 with a checksum of every file
for the Pico.

## Authors

chrisoel, with Claude Code (Anthropic) as co-author.

## ☕ Support

The code is free and will stay free. If it helped you and you would like to support my
work: **[buymeacoffee.com/choebs](https://buymeacoffee.com/choebs)**

<a href="https://buymeacoffee.com/choebs"><img src="docs/qr-buymeacoffee.png"
alt="QR code for buymeacoffee.com/choebs" width="160"></a>

## Licence

The code is under the [MIT licence](LICENSE). The 3D model is published separately
on [Printables](https://www.printables.com/model/1953231-conveyor-belt-v10-screwless-3d-printed-training-mo)
under CC BY-NC-SA 4.0.
