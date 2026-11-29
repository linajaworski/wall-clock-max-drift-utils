"""Core implementation of wall-clock maximum drift tracking.

The design takes two clock functions as constructor arguments so that tests can
inject deterministic fakes.  This is why the module never calls time.monotonic()
or time.time() directly.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass(frozen=True)
class DriftSample:
    """A snapshot of the maximum observed drift.

    Attributes:
        max_drift: The largest absolute difference between monotonic elapsed time
            and wall-clock elapsed time seen so far, in seconds.  Positive means
            the wall clock ran ahead of the monotonic clock.
        monotonic_elapsed: Monotonic time elapsed since the monitor was created.
        wall_elapsed: Wall-clock time elapsed since the monitor was created.
        samples: Number of times :meth:`DriftMonitor.sample` has been called.
    """

    max_drift: float
    monotonic_elapsed: float
    wall_elapsed: float
    samples: int


class DriftMonitor:
    """Measures the maximum observed drift between a monotonic clock and the wall clock.

    The monitor records the monotonic and wall-clock readings at construction time
    and then, on each call to :meth:`sample`, computes how much the wall clock has
    advanced relative to the monotonic clock.  The maximum absolute difference
    across all samples is retained.

    Clock functions are injected so that tests can supply deterministic values.
    The default clocks are :func:`time.monotonic` and :func:`time.time`.

    Args:
        monotonic_clock: A callable returning a monotonic time in seconds.
        wall_clock: A callable returning a wall-clock time in seconds.
    """

    def __init__(
        self,
        monotonic_clock: Optional[Callable[[], float]] = None,
        wall_clock: Optional[Callable[[], float]] = None,
    ) -> None:
        if monotonic_clock is None:
            monotonic_clock = time.monotonic
        if wall_clock is None:
            wall_clock = time.time

        self._monotonic_clock = monotonic_clock
        self._wall_clock = wall_clock

        self._start_monotonic = monotonic_clock()
        self._start_wall = wall_clock()
        self._max_drift = 0.0
        self._samples = 0
        self._last_monotonic = self._start_monotonic
        self._last_wall = self._start_wall

    def sample(self) -> float:
        """Take a reading and return the current maximum absolute drift in seconds.

        The returned value is the maximum absolute drift observed so far, not just
        the drift of this sample.  Call :meth:`get_sample` to retrieve the full
        snapshot including elapsed times.
        """
        mono = self._monotonic_clock()
        wall = self._wall_clock()

        self._last_monotonic = mono
        self._last_wall = wall

        mono_elapsed = mono - self._start_monotonic
        wall_elapsed = wall - self._start_wall
        drift = wall_elapsed - mono_elapsed

        if abs(drift) > abs(self._max_drift):
            self._max_drift = drift

        self._samples += 1
        return self._max_drift

    def get_sample(self) -> DriftSample:
        """Return a :class:`DriftSample` with the current maximum drift and elapsed times.

        This does not take a new reading; it reports the state as of the last
        call to :meth:`sample` (or the initial state if no samples have been taken).
        """
        return DriftSample(
            max_drift=self._max_drift,
            monotonic_elapsed=self._last_monotonic - self._start_monotonic,
            wall_elapsed=self._last_wall - self._start_wall,
            samples=self._samples,
        )

    @property
    def max_drift(self) -> float:
        """The maximum absolute drift observed so far, in seconds."""
        return self._max_drift

    @property
    def samples(self) -> int:
        """Number of samples taken."""
        return self._samples
