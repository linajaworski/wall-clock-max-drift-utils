# wall-clock-max-drift-utils

Measures the maximum observed drift between a monotonic clock and the wall clock.

```python
from wall_clock_max_drift_utils import DriftMonitor

monitor = DriftMonitor()

# Some time later...
monitor.sample()
print(monitor.max_drift)  # e.g. 0.000123
print(monitor.get_sample())
```

## Why this exists

Wall clocks are adjusted by NTP, leap seconds, and manual changes. Monotonic
clocks are not. When you need to know how far the wall clock has wandered from a
steady reference, you need to compare the two. This library keeps the largest
difference it has seen, because that is usually the number that matters for
timeouts, deadlines, and log correlation.

The trade-off is that the monitor only knows about drift at the moments you call
`sample()`. It does not run a background thread or use OS-specific interfaces.
That keeps it dependency-free and deterministic under test, at the cost of
missing drift that occurs between samples.

## API

- `DriftMonitor(monotonic_clock=None, wall_clock=None)`
  - `sample() -> float`: take a reading and return the maximum absolute drift seen
    so far, in seconds. Positive means the wall clock ran ahead of monotonic time.
  - `get_sample() -> DriftSample`: return a snapshot without taking a new reading.
  - `max_drift: float`: property, maximum absolute drift seen so far.
  - `samples: int`: property, number of samples taken.
- `DriftSample` is a frozen dataclass with fields `max_drift`,
  `monotonic_elapsed`, `wall_elapsed`, and `samples`.

## Awkward edge

The monitor stores the signed drift that has the largest absolute value. If the
wall clock first runs 5 seconds ahead and later 3 seconds behind, `max_drift`
remains `5.0`, not `-3.0`. This is deliberate: the reported number is the worst
absolute deviation, and its sign tells you which direction it went.

## Design notes

The window stores values eagerly rather than keeping running aggregates. Running
sums drift with floating point over long streams, and recomputing from a small
buffer is cheap enough that the drift is not worth the speed.

## Performance

The window keeps a bounded buffer, so `push` is constant time and memory does not
grow with the length of the stream. `peak` and `trough` are linear in the window
size, which is the trade that keeps `push` cheap.

