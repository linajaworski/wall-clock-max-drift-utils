"""Utilities for measuring the maximum observed drift of a monotonic clock.

Exports:
    DriftMonitor: Tracks the maximum difference between elapsed monotonic time
        and elapsed wall-clock time.
    DriftSample: A dataclass holding the result of a drift query.
"""

from .core import DriftMonitor, DriftSample

__all__ = ["DriftMonitor", "DriftSample"]
