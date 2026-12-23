# Why the motors run on PIO

The first program for the belt switched the pins in a Python loop and waited
for each step with `ticks_us()`. That works. The question was whether
the PIO (programmable input/output, small state machines in the Pico's chip) is
worth it. **Decision: yes, with one state machine for both motors.** The loop
remains available as `SoftwareDriver`.

| Question | Software loop | PIO, one state machine |
| --- | --- | --- |
| Lockstep of both motors | eight pin changes one after the other, a few microseconds apart | all eight pins in the same clock cycle |
| Timing of a step | delayed by anything else Python does (memory clean-up, sensors) | exact to the microsecond as long as the queue is not empty |
| Program is late | the motion stops at once | eight steps are queued, 8 ms at 15 rpm |
| Soft start | easy | just as easy: every queued word carries its own delay |
| Stop | immediately | immediately: stop the state machine, set the pins to 0; the queue is discarded |
| Counting steps | exact | exact: queued steps minus those still waiting |
| Runs of many hours | `ticks_us()` wraps around after about 18 minutes; safe only with `ticks_add()`/`ticks_diff()` | no time stamps at all, the state machine counts the crystal's clock |
| Program hangs | coils stay on and heat up | the queue runs empty and the state machine switches all coils off |
| Pins | any | eight consecutive GPIOs (GP0 to GP7 here) |
| Readability | easy | five PIO instructions to understand |

## How it works

Each step is one 32-bit word: 8 bits coil pattern, 24 bits delay. The state
machine runs at 1 MHz:

```text
set(x, 0)            X = 0
pull(noblock)        next word, or X (= 0) if there is none
out(pins, 8)         coils
out(x, 24)           delay
jmp(x_dec, "delay")  wait
```

`pull(noblock)` is the important part. Without a new word it delivers 0, which
means "all coils off".

Two alternatives were rejected:

- **One state machine per motor:** needs a synchronised start and gives nothing in return.
- **Filling the queue by DMA:** no work for Python during the run, but the belt
  would keep running if the program hangs.

## Limits

`update()` must be called at least every 8 ms at full speed. If it is late, the
coils are switched off, `belt.motors.driver.interruptions` counts up, and
the belt continues with a soft start. No step is lost in the count, but a
belt under load may slip back a little.
