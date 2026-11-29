import math
import unittest

from wall_clock_max_drift_utils import DriftMonitor, DriftSample


class FakeClock:
    """A deterministic clock that returns a preset sequence of values."""

    def __init__(self, values):
        self._values = list(values)
        self._index = 0

    def __call__(self):
        if self._index >= len(self._values):
            raise IndexError("FakeClock exhausted")
        value = self._values[self._index]
        self._index += 1
        return value


class DriftMonitorTests(unittest.TestCase):
    def test_no_samples_returns_zero_drift(self):
        mono = FakeClock([100.0])
        wall = FakeClock([1000.0])
        monitor = DriftMonitor(monotonic_clock=mono, wall_clock=wall)
        self.assertAlmostEqual(monitor.max_drift, 0.0)
        self.assertEqual(monitor.samples, 0)

    def test_single_sample_with_no_drift(self):
        mono = FakeClock([100.0, 105.0])
        wall = FakeClock([1000.0, 1005.0])
        monitor = DriftMonitor(monotonic_clock=mono, wall_clock=wall)
        drift = monitor.sample()
        self.assertAlmostEqual(drift, 0.0)
        self.assertEqual(monitor.samples, 1)

    def test_wall_clock_runs_faster(self):
        mono = FakeClock([100.0, 105.0])
        wall = FakeClock([1000.0, 1010.0])
        monitor = DriftMonitor(monotonic_clock=mono, wall_clock=wall)
        drift = monitor.sample()
        self.assertAlmostEqual(drift, 5.0)

    def test_wall_clock_runs_slower(self):
        mono = FakeClock([100.0, 110.0])
        wall = FakeClock([1000.0, 1005.0])
        monitor = DriftMonitor(monotonic_clock=mono, wall_clock=wall)
        drift = monitor.sample()
        self.assertAlmostEqual(drift, -5.0)

    def test_maximum_absolute_drift_is_retained(self):
        mono = FakeClock([0.0, 1.0, 2.0, 3.0])
        wall = FakeClock([0.0, 1.5, 2.0, 4.0])
        monitor = DriftMonitor(monotonic_clock=mono, wall_clock=wall)

        self.assertAlmostEqual(monitor.sample(), 0.5)
        self.assertAlmostEqual(monitor.sample(), 0.5)
        self.assertAlmostEqual(monitor.sample(), 1.0)
        self.assertEqual(monitor.samples, 3)

    def test_get_sample_returns_dataclass(self):
        mono = FakeClock([10.0, 12.0])
        wall = FakeClock([100.0, 103.0])
        monitor = DriftMonitor(monotonic_clock=mono, wall_clock=wall)
        monitor.sample()
        sample = monitor.get_sample()
        self.assertIsInstance(sample, DriftSample)
        self.assertAlmostEqual(sample.max_drift, 1.0)
        self.assertAlmostEqual(sample.monotonic_elapsed, 2.0)
        self.assertAlmostEqual(sample.wall_elapsed, 3.0)
        self.assertEqual(sample.samples, 1)

    def test_get_sample_before_any_sample(self):
        mono = FakeClock([10.0, 10.0])
        wall = FakeClock([100.0, 100.0])
        monitor = DriftMonitor(monotonic_clock=mono, wall_clock=wall)
        sample = monitor.get_sample()
        self.assertAlmostEqual(sample.max_drift, 0.0)
        self.assertAlmostEqual(sample.monotonic_elapsed, 0.0)
        self.assertAlmostEqual(sample.wall_elapsed, 0.0)
        self.assertEqual(sample.samples, 0)

    def test_negative_drift_is_retained_as_max_absolute(self):
        mono = FakeClock([0.0, 5.0, 10.0])
        wall = FakeClock([0.0, 2.0, 8.0])
        monitor = DriftMonitor(monotonic_clock=mono, wall_clock=wall)
        self.assertAlmostEqual(monitor.sample(), -3.0)
        self.assertAlmostEqual(monitor.sample(), -3.0)
        self.assertEqual(monitor.samples, 2)

    def test_constructor_uses_provided_clocks(self):
        calls = []

        def mono():
            calls.append("mono")
            return 1.0

        def wall():
            calls.append("wall")
            return 2.0

        DriftMonitor(monotonic_clock=mono, wall_clock=wall)
        self.assertEqual(calls, ["mono", "wall"])

    def test_default_clocks_are_used_when_none_given(self):
        monitor = DriftMonitor()
        self.assertIsNotNone(monitor)
        # The default clocks are real; we only check that construction succeeds
        # and that a sample can be taken without raising.
        monitor.sample()
        self.assertGreaterEqual(monitor.samples, 1)


if __name__ == "__main__":
    unittest.main()
