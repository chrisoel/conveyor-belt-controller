# Project: Conveyor Belt Controller
# File: tests/conftest.py
# Purpose: Installs the simulated hardware before the package is imported; common fixtures.
# Author: chrisoel
# Co-author: Claude Code (Anthropic)
# Version: 0.2.0
# Date: 2026-12-23
# Repository: https://github.com/chrisoel/conveyor-belt-controller
# SPDX-FileCopyrightText: 2026 chrisoel
# SPDX-License-Identifier: MIT

"""Installs the simulated hardware before the package is imported; common fixtures."""

import sys

# `mpremote cp -r conveyor :` would otherwise copy __pycache__ to the Pico as well.
sys.dont_write_bytecode = True

import fake_hardware

fake_hardware.install()

import pytest

from conveyor.drivers import PioDriver, SoftwareDriver


@pytest.fixture(autouse=True)
def board():
    fake_hardware.board.reset()
    return fake_hardware.board


@pytest.fixture(params=[PioDriver, SoftwareDriver])
def driver_class(request):
    """Both drivers must behave the same."""
    return request.param
