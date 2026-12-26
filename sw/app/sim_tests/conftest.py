# SPDX-License-Identifier: Apache-2.0
"""Each test starts its own simulation, because the back-off and the lock of SW-007 are state."""

from collections.abc import Iterator

import pytest
from simulation import Simulation


@pytest.fixture
def sim() -> Iterator[Simulation]:
    simulation = Simulation()
    yield simulation
    simulation.stop()


@pytest.fixture
def fast_sim() -> Iterator[Simulation]:
    """Simulated time runs 30 times faster than real time."""
    simulation = Simulation("-rt-ratio=30")
    yield simulation
    simulation.stop()
