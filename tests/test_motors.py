# Project: Conveyor Belt Controller
# File: tests/test_motors.py
# Purpose: Step sequence, soft start and the arithmetic behind the run times.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Step sequence, soft start and the arithmetic behind the run times."""

import pytest

from conveyor.belt import duration_ms
from conveyor.drivers import PioDriver, SoftwareDriver
from conveyor.motors import (
    BACKWARD,
    FORWARD,
    HALF_STEPS_PER_REV,
    MotorGroup,
    StepperMotor,
    StepPlan,
    step_time_us,
)


def total_us(plan):
    return sum(plan.next_delay_us() for _ in range(plan.steps))


def test_motor_goes_through_the_half_step_sequence():
    motor = StepperMotor((0, 1, 2, 3))
    assert [motor.pattern(phase) for phase in range(8)] == [1, 3, 2, 6, 4, 12, 8, 9]


def test_inverted_motor_goes_through_it_backwards():
    motor = StepperMotor((0, 1, 2, 3), inverted=True)
    assert [motor.pattern(phase) for phase in range(8)] == [1, 9, 8, 12, 4, 6, 2, 3]


def test_motor_needs_four_pins():
    with pytest.raises(ValueError, match="four pins"):
        StepperMotor((0, 1, 2))


def test_no_pin_may_be_used_twice():
    with pytest.raises(ValueError, match="twice"):
        MotorGroup((StepperMotor((0, 1, 2, 3)), StepperMotor((3, 4, 5, 6))), SoftwareDriver)


@pytest.mark.parametrize("pins", [(4, 5, 6, 8), (7, 6, 5, 4)])
def test_pio_driver_rejects_pins_that_are_not_consecutive(pins):
    with pytest.raises(ValueError, match="consecutive"):
        MotorGroup((StepperMotor((0, 1, 2, 3)), StepperMotor(pins)), PioDriver)


def test_software_driver_runs_a_single_motor_on_any_pins(board):
    group = MotorGroup((StepperMotor((10, 3, 21, 7)),), SoftwareDriver)
    group.start(FORWARD, StepPlan(1200, duration_ms=100))
    while group.service():
        pass
    used = {number for _, levels in board.history for number in range(32) if levels >> number & 1}
    assert used == {10, 3, 21, 7}
    assert board.levels == 0


def test_direction_must_be_valid(driver_class):
    group = MotorGroup((StepperMotor((0, 1, 2, 3)), StepperMotor((4, 5, 6, 7))), driver_class)
    with pytest.raises(ValueError, match="direction"):
        group.start(0, StepPlan(1200))


def test_soft_start_begins_at_half_speed_and_never_gets_too_fast():
    plan = StepPlan(1200)
    delays = [plan.next_delay_us() for _ in range(200)]
    assert delays[0] == 2400
    assert delays == sorted(delays, reverse=True)
    assert delays[119:122] == [1210, 1200, 1200]


def test_soft_start_of_slow_runs_is_limited():
    assert StepPlan(3000).next_delay_us() == 4000
    assert StepPlan(5000).next_delay_us() == 5000


@pytest.mark.parametrize(
    "duration", [1_000, 30_000, 60_000, 3_600_000, 8 * 3_600_000], ids=lambda ms: f"{ms} ms"
)
@pytest.mark.parametrize("step_us", [1000, 1200, 2000, 7000])
def test_steps_fill_the_duration_exactly(step_us, duration):
    plan = StepPlan(step_us, duration)
    ramp_steps, ramp_us = 0, 0
    while (delay := plan.next_delay_us()) > step_us:
        ramp_steps += 1
        ramp_us += delay
    planned_us = ramp_us + (plan.steps - ramp_steps) * step_us
    assert 0 <= duration * 1000 - planned_us < step_us


def test_run_shorter_than_the_soft_start():
    plan = StepPlan(1200, duration_ms=100)
    assert 97_000 < total_us(plan) <= 100_000


def test_even_the_shortest_run_makes_one_step():
    assert StepPlan(1200, duration_ms=1).steps == 1


@pytest.mark.parametrize(
    ("parts", "expected"),
    [
        ((30, None, None), 30_000),
        ((0.5, None, None), 500),
        ((None, 5, None), 300_000),
        ((None, None, 2), 7_200_000),
        ((None, 30, 1), 5_400_000),
        ((None, None, None), None),
    ],
)
def test_durations(parts, expected):
    assert duration_ms(*parts) == expected


@pytest.mark.parametrize("value", [0, -1, float("inf"), float("nan"), 0.0001])
def test_invalid_durations(value):
    with pytest.raises(ValueError, match="duration"):
        duration_ms(value, None, None)


def test_step_time_is_converted_to_microseconds():
    assert step_time_us(1.2) == 1200
    assert step_time_us(1.0) == 1000


@pytest.mark.parametrize("step_ms", [0, -1, 100.1, float("nan")])
def test_impossible_step_times(step_ms):
    with pytest.raises(ValueError, match="step_ms must be"):
        step_time_us(step_ms, allow_untested=True)


@pytest.mark.parametrize("step_ms", [0.999, 0.85, 0.77])
def test_untested_speed_is_refused(step_ms):
    with pytest.raises(ValueError, match="tested limit"):
        step_time_us(step_ms)


def test_untested_speed_can_be_forced_with_a_warning(capsys):
    assert step_time_us(0.85, allow_untested=True) == 850
    assert "WARNING" in capsys.readouterr().out


def test_position_counts_half_steps(driver_class):
    group = MotorGroup((StepperMotor((0, 1, 2, 3)), StepperMotor((4, 5, 6, 7))), driver_class)
    plan = StepPlan(1200)
    plan.steps = HALF_STEPS_PER_REV
    group.start(FORWARD, plan)
    while group.service():
        pass
    assert group.position == HALF_STEPS_PER_REV
    plan = StepPlan(1200)
    plan.steps = 1000
    group.start(BACKWARD, plan)
    while group.service():
        pass
    assert group.position == HALF_STEPS_PER_REV - 1000
