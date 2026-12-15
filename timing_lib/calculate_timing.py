import time
import threading
from dataclasses import dataclass


@dataclass
class _Stat:
    """Aggregated timing for one component (times in milliseconds)."""

    count: int = 0
    total_time: float = 0.0
    min_time: float = None
    max_time: float = None

    def add(self, elapsed_ms: float) -> None:
        self.count += 1
        self.total_time += elapsed_ms
        if self.min_time is None or elapsed_ms < self.min_time:
            self.min_time = elapsed_ms
        if self.max_time is None or elapsed_ms > self.max_time:
            self.max_time = elapsed_ms

    def to_dict(self) -> dict:
        return {
            "count": self.count,
            "total_time": self.total_time,
            "min_time": self.min_time,
            "max_time": self.max_time,
        }


class TimingCollector:
    """Collects execution timings per component.

    For every component (identified by a unique name) two sets of metrics
    are kept:

        * metric_ok  -> timings of blocks that completed without an exception
        * metric_exp -> timings of blocks that raised an exception

    Each set records count, total_time, min and max for that component.

    The collector only accumulates. The application that imports this library
    decides when to read the metrics (get_metrics / get_and_reset) and when to
    clear them (reset) -- e.g. once per minute before logging them.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._metric_ok = {}   # name -> _Stat
        self._metric_exp = {}  # name -> _Stat

    # ------------------------------------------------------------------ #
    # Recording
    # ------------------------------------------------------------------ #
    def record(self, name: str) -> "_TimingContext":
        """Return a context manager that times the wrapped code block.

        Usage:
            with collector.record("db_fetch"):
                do_work()

        On success the timing is added to metric_ok, on exception it is
        added to metric_exp and the exception is re-raised.
        """
        return _TimingContext(self, name)

    def _add(self, bucket: dict, name: str, elapsed_ms: float) -> None:
        with self._lock:
            stat = bucket.get(name)
            if stat is None:
                stat = _Stat()
                bucket[name] = stat
            stat.add(elapsed_ms)

    # ------------------------------------------------------------------ #
    # Reading / clearing  (driven by the importing application)
    # ------------------------------------------------------------------ #
    def get_metrics(self) -> dict:
        """Return a snapshot of the current metrics as plain dicts.

        Shape:
            {
                "metric_ok":  {name: {count, total_time, min_time, max_time}},
                "metric_exp": {name: {count, total_time, min_time, max_time}},
            }
        """
        with self._lock:
            return {
                "metric_ok": {n: s.to_dict() for n, s in self._metric_ok.items()},
                "metric_exp": {n: s.to_dict() for n, s in self._metric_exp.items()},
            }

    def reset(self) -> None:
        """Clear all collected metrics."""
        with self._lock:
            self._metric_ok = {}
            self._metric_exp = {}

    def get_and_reset(self) -> dict:
        """Atomically return the current metrics and clear the counters.

        Use this at the end of each window so no timings are lost between
        reading and clearing.
        """
        with self._lock:
            snapshot = {
                "metric_ok": {n: s.to_dict() for n, s in self._metric_ok.items()},
                "metric_exp": {n: s.to_dict() for n, s in self._metric_exp.items()},
            }
            self._metric_ok = {}
            self._metric_exp = {}
        return snapshot


class _TimingContext:
    """Context manager that times a code block using __enter__ / __exit__."""

    def __init__(self, collector: TimingCollector, name: str):
        self._collector = collector
        self._name = name
        self._start = None

    def __enter__(self):
        self._start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed_ms = (time.perf_counter() - self._start) * 1000
        if exc_type is None:
            bucket = self._collector._metric_ok
        else:
            bucket = self._collector._metric_exp
        self._collector._add(bucket, self._name, elapsed_ms)
        # Returning False means the exception (if any) is NOT suppressed.
        return False


# A ready-to-use default collector for the common single-instance case.
_default_collector = TimingCollector()


def record_timing(name: str):
    """Context manager using the default collector.

    Usage:
        from timing_lib.calculate_timing import record_timing

        with record_timing("db_fetch"):
            do_work()
    """
    return _default_collector.record(name)


def get_metrics() -> dict:
    return _default_collector.get_metrics()


def reset() -> None:
    _default_collector.reset()


def get_and_reset() -> dict:
    return _default_collector.get_and_reset()
