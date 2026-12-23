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
