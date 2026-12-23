# Project: Conveyor Belt Controller
# File: tests/test_belt.py
# Purpose: Behaviour of the whole belt on the simulated pins, with both drivers.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Behaviour of the whole belt on the simulated pins, with both drivers."""

import runpy
from itertools import pairwise
from pathlib import Path

import pytest
from fake_hardware import TICKS_PERIOD
from helpers import phases, press_ctrl_c, steps

from conveyor import BACKWARD, FAST, FORWARD, NORMAL, SLOW, Component, Conveyor
from conveyor.drivers import Driver, PioDriver, SoftwareDriver

SECOND = 1_000_000


def differences(values):
    return {(after - before) % 8 for before, after in pairwise(values)}


def test_coils_are_off_after_power_up(board, driver_class):
    Conveyor(driver_class=driver_class)
    assert sorted(board.gpio) == list(range(8))
    assert board.levels == 0


@pytest.mark.parametrize(("direction", "motor_1", "motor_2"), [(FORWARD, 1, 7), (BACKWARD, 7, 1)])
def test_motors_turn_in_opposite_directions(board, driver_class, direction, motor_1, motor_2):
    Conveyor(driver_class=driver_class).run(direction, seconds=1)
    assert differences(phases(board, 1)) == {motor_1}
    assert differences(phases(board, 2)) == {motor_2}


def test_both_drivers_produce_the_same_patterns(board):
    recorded = []
    for driver_class in (PioDriver, SoftwareDriver):
        board.reset()
        Conveyor(driver_class=driver_class).run_forward(seconds=2)
        recorded.append([levels for _, levels in steps(board)])
    assert recorded[0] == recorded[1]


def test_first_steps_match_the_original_program(board, driver_class):
    Conveyor(driver_class=driver_class).run_forward(seconds=1)
    expected = [0b1001_0011, 0b1000_0010, 0b1100_0110, 0b0100_0100, 0b0110_1100]
    assert [levels for _, levels in steps(board)][:5] == expected


@pytest.mark.parametrize(
    ("duration", "expected_s"),
    [({"seconds": 3}, 3), ({"minutes": 0.1}, 6), ({"hours": 0.002}, 7.2)],
)
def test_run_lasts_as_long_as_requested(board, driver_class, duration, expected_s):
    Conveyor(driver_class=driver_class).run_backward(**duration)
    assert board.elapsed == pytest.approx(expected_s * SECOND, abs=5000)
    assert board.levels == 0


def test_pio_times_every_step_to_the_microsecond(board):
    Conveyor(step_ms=1.0).run_forward(seconds=2)
    times = [time_us for time_us, _ in steps(board)]
    delays = [after - before for before, after in pairwise(times)]
    assert delays[:3] == [2000, 1990, 1980]
    assert set(delays[100:]) == {1000}


def test_software_driver_does_not_drift(board):
    belt = Conveyor(driver_class=SoftwareDriver)
    belt.run_forward(seconds=8)
    times = [time_us for time_us, _ in steps(board)]
    assert times[-1] - times[200] == pytest.approx((len(times) - 201) * 1200, abs=50)
    assert belt.motors.driver.interruptions == 0


@pytest.mark.parametrize("run", ["run_forward", "run_backward"])
def test_continuous_run_ends_with_ctrl_c(board, driver_class, run):
    belt = Conveyor(driver_class=driver_class)
    board.at(10 * SECOND, press_ctrl_c)
    with pytest.raises(KeyboardInterrupt):
        getattr(belt, run)()
    assert board.elapsed == pytest.approx(10 * SECOND, abs=2000)
    assert board.levels == 0
    assert not belt.running


def test_second_ctrl_c_while_switching_off(board, driver_class, monkeypatch):
    belt = Conveyor(driver_class=driver_class)
    pin = belt.motors.driver._pins[3]
    original, calls = pin.init, []

    def interrupted_once(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            raise KeyboardInterrupt
        original(*args, **kwargs)

    def first_ctrl_c():
        monkeypatch.setattr(pin, "init", interrupted_once)
        raise KeyboardInterrupt

    board.at(SECOND, first_ctrl_c)
    with pytest.raises(KeyboardInterrupt):
        belt.run_forward()
    assert len(calls) >= 2
    assert board.levels == 0


def test_software_driver_survives_the_wrap_around_of_ticks_us(board):
    board.reset(start_us=TICKS_PERIOD - 2 * SECOND)
    belt = Conveyor(driver_class=SoftwareDriver)
    belt.run_forward(seconds=4)
    assert board.elapsed == pytest.approx(4 * SECOND, abs=5000)
    assert belt.motors.driver.interruptions == 0
    assert differences(phases(board, 1)) == {1}


def test_stop_ends_a_run_started_in_the_background(board, driver_class):
    belt = Conveyor(driver_class=driver_class)
    belt.start(FORWARD)
    while board.elapsed < SECOND:
        assert belt.update()
    assert board.levels != 0
    belt.stop()
    assert board.levels == 0
    assert not belt.update()
    counted = belt.motors.position
    assert counted == len(steps(board))
    board.advance(SECOND)
    assert board.levels == 0


def test_next_run_continues_with_the_neighbouring_phase(board, driver_class):
    belt = Conveyor(driver_class=driver_class)
    belt.run_forward(seconds=0.05)
    count = len(steps(board))
    assert count % 8  # otherwise the test would prove nothing
    belt.run_forward(seconds=0.05)
    assert differences(phases(board, 1)) == {1}


def test_reversing_while_running(board, driver_class):
    belt = Conveyor(driver_class=driver_class)
    belt.start(FORWARD)
    while board.elapsed < SECOND:
        belt.update()
    belt.start(BACKWARD, seconds=1)
    while belt.update():
        pass
    assert differences(phases(board, 1)) == {1, 7}
    assert board.levels == 0


def test_invalid_start_stops_a_running_belt(board, driver_class):
    belt = Conveyor(driver_class=driver_class)
    belt.start(FORWARD)
    with pytest.raises(ValueError, match="duration"):
        belt.start(FORWARD, seconds=-1)
    assert board.levels == 0
    assert not belt.running


def test_with_block_switches_off_after_an_error(board, driver_class):
    with pytest.raises(RuntimeError), Conveyor(driver_class=driver_class) as belt:
        belt.start(FORWARD)
        raise RuntimeError
    assert board.levels == 0


def test_pio_switches_the_coils_off_when_the_program_hangs(board):
    belt = Conveyor()
    belt.start(FORWARD)
    for _ in range(1000):
        belt.update()
    board.advance(9 * 2400)  # nobody calls update(): the queue runs empty
    assert board.levels == 0


def test_late_program_is_noticed_and_followed_by_a_soft_start(board, driver_class):
    belt = Conveyor(driver_class=driver_class)
    belt.start(FORWARD)
    while board.elapsed < SECOND:
        belt.update()
    board.advance(SECOND // 10)
    resumed = board.now
    for _ in range(2000):
        belt.update()
    assert belt.motors.driver.interruptions == 1
    times = [time_us for time_us, _ in steps(board) if time_us >= resumed]
    assert times[1] - times[0] == pytest.approx(2400, abs=20)
    assert differences(phases(board, 1)) == {1}
    belt.stop()


def test_garbage_collection_pause_does_not_disturb_the_pio(board):
    belt = Conveyor(step_ms=1.0)
    belt.start(FORWARD, seconds=3)
    while belt.update():
        board.advance(6000)
    assert belt.motors.driver.interruptions == 0


def test_untested_speed_is_refused_and_nothing_moves(board):
    with pytest.raises(ValueError, match="tested limit"):
        Conveyor(step_ms=0.85)
    assert board.history == []


def step_time(board):
    """Time between the last two steps in microseconds."""
    times = [time_us for time_us, _ in steps(board)]
    return times[-1] - times[-2]


SPEEDS = [
    ({}, 1200),
    ({"speed": SLOW}, 2400),
    ({"speed": NORMAL}, 1200),
    ({"speed": FAST}, 1000),
    ({"step_ms": 2.0}, 2000),
]


@pytest.mark.parametrize(("choice", "expected_us"), SPEEDS)
def test_speed_of_the_belt(board, choice, expected_us):
    Conveyor(**choice).run_forward(seconds=1)
    assert step_time(board) == expected_us


@pytest.mark.parametrize("run", ["run_forward", "run_backward"])
@pytest.mark.parametrize(("choice", "expected_us"), SPEEDS)
def test_speed_of_a_single_run(board, driver_class, run, choice, expected_us):
    belt = Conveyor(driver_class=driver_class)
    getattr(belt, run)(seconds=1, **choice)
    assert step_time(board) == pytest.approx(expected_us, abs=100)
    assert board.levels == 0


def test_speed_of_a_run_does_not_change_the_next_one(board):
    belt = Conveyor(speed=SLOW)
    belt.run_forward(seconds=1, speed=FAST)
    assert step_time(board) == 1000
    belt.run_forward(seconds=1)
    assert step_time(board) == 2400


@pytest.mark.parametrize(
    ("choice", "message"),
    [
        ({"speed": FAST, "step_ms": 1.0}, "not both"),
        ({"speed": 4}, "SLOW, NORMAL or FAST"),
        ({"speed": 1.2}, "SLOW, NORMAL or FAST"),
        ({"step_ms": 0.85}, "tested limit"),
    ],
)
def test_wrong_speeds_are_refused_and_the_belt_stops(board, choice, message):
    with pytest.raises(ValueError, match=message):
        Conveyor(**choice)
    belt = Conveyor()
    belt.start(FORWARD)
    with pytest.raises(ValueError, match=message):
        belt.start(FORWARD, **choice)
    assert not belt.running
    assert board.levels == 0


def test_untested_speed_for_one_run_needs_the_permission_of_the_belt(board, capsys):
    Conveyor(allow_untested_speed=True).run_forward(seconds=1, step_ms=0.9)
    assert step_time(board) == 900
    assert "WARNING" in capsys.readouterr().out


class Recorder(Component):
    def __init__(self, stop_after=None, fail=False):
        self.calls = []
        self.stop_after = stop_after
        self.fail = fail

    def on_start(self, belt):
        self.calls.append("start")

    def update(self, belt):
        if self.calls[-1] != "update":
            self.calls.append("update")
        if self.fail:
            raise RuntimeError("sensor broken")
        if self.stop_after and belt.motors.position >= self.stop_after:
            belt.stop()

    def on_stop(self, belt):
        assert not belt.running
        self.calls.append("stop")


def test_component_can_stop_the_belt(board, driver_class):
    belt = Conveyor(driver_class=driver_class)
    sensor = Recorder(stop_after=500)
    belt.add(sensor)
    belt.run_forward()
    assert belt.motors.position == 500
    assert sensor.calls == ["start", "update", "stop"]
    assert board.levels == 0


def test_failing_component_stops_the_belt(board, driver_class):
    belt = Conveyor(driver_class=driver_class)
    sensor = Recorder(fail=True)
    belt.add(sensor)
    with pytest.raises(RuntimeError, match="sensor broken"):
        belt.run_forward()
    assert sensor.calls == ["start", "update", "stop"]
    assert board.levels == 0


def test_component_cannot_keep_the_belt_running_after_a_stop(board, driver_class):
    class Stubborn(Component):
        def on_stop(self, belt):
            belt.start(FORWARD)

    belt = Conveyor(driver_class=driver_class)
    belt.add(Stubborn())
    belt.run_forward(seconds=1)
    assert not belt.running
    assert board.levels == 0


def test_component_base_class_does_nothing(board, driver_class):
    belt = Conveyor(driver_class=driver_class)
    belt.add(Component())
    belt.run_forward(seconds=1)
    assert board.levels == 0


def test_driver_base_class_is_only_an_interface():
    driver = Driver((0, 1, 2, 3))
    driver.idle()
    assert not driver.service()
    with pytest.raises(NotImplementedError):
        driver._begin(None)
    with pytest.raises(NotImplementedError):
        driver._continue(None)


@pytest.mark.parametrize(("name", "duration"), [("commissioning.py", 21), ("speeds.py", 33)])
def test_example_runs(board, monkeypatch, capsys, name, duration):
    monkeypatch.setattr("time.sleep", lambda seconds: board.advance(seconds * SECOND))
    example = Path(__file__).parent.parent / "examples" / name
    runpy.run_path(str(example))
    assert board.elapsed == pytest.approx(duration * SECOND, abs=20_000)
    assert board.levels == 0
    assert "Done" in capsys.readouterr().out


@pytest.mark.endurance
def test_one_hour_without_drift(board, driver_class):
    board.call_us = 300
    belt = Conveyor(driver_class=driver_class)
    count = 0

    def forget_history():
        nonlocal count
        count += len(steps(board))
        board.history.clear()
        board.at(board.elapsed + SECOND, forget_history)

    board.at(SECOND, forget_history)
    belt.run_forward(hours=1)
    assert board.elapsed == pytest.approx(3600 * SECOND, abs=5000)
    assert belt.motors.driver.interruptions == 0
    # Soft start: 120 steps in 216,600 us; the rest of the hour at 1200 us per step.
    assert belt.motors.position == 120 + (3_600_000_000 - 216_600) // 1200
    assert board.levels == 0
