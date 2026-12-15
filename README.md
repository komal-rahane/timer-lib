# timing-lib

A small Python library that records the execution time of any code block
using a context manager. It has no third-party dependencies and works in
both sync and `asyncio` code.

Timings are collected per component name and split into two metric sets:

| Metric       | Recorded when                                |
|--------------|----------------------------------------------|
| `metric_ok`  | the block finished without an exception      |
| `metric_exp` | the block raised an exception (re-raised)    |

For each component, both sets track `count`, `total_time`, `min_time` and
`max_time` (times are in **milliseconds**).

The library only **collects**. The application that uses it decides when to
read and clear the metrics (for example once per minute) and where to log them.

## Project structure

```
timing_lib/
    __init__.py
    calculate_timing.py   # TimingCollector + record_timing context manager
    logger.py             # get_logger(module_name)
example/
    example_usage.py      # runnable asyncio example
tests/
Dockerfile
```

## Usage

```python
from timing_lib.calculate_timing import record_timing, get_and_reset

async def fetch_user():
    with record_timing("fetch_user"):      # unique name per code block
        await do_work()

# At the end of your own time window (e.g. every 1 minute):
metrics = get_and_reset()                  # returns the metrics and clears them
logger.info("timing metrics: %s", metrics)
```

The `with` block can wrap `await` calls. The measured time is wall-clock time
and includes time spent waiting.

### Log-level gating

Each timed block has a level (default `INFO`). The block is timed only if the
**calling module's logger** has that level enabled:

```python
logger = get_logger(__name__)               # module at INFO

with record_timing("fetch_user"):                    # INFO block  -> recorded
    ...
with record_timing("fetch_detail", level="DEBUG"):   # DEBUG block -> skipped
    ...
```

| Module level | INFO blocks | DEBUG blocks |
|--------------|-------------|--------------|
| `INFO`       | recorded    | skipped      |
| `DEBUG`      | recorded    | recorded     |

This applies to both `metric_ok` and `metric_exp`. A skipped block costs almost
nothing and never changes your code's behaviour or exceptions. `level` accepts
`logging.DEBUG` or `"DEBUG"`. To check a different logger, pass
`logger=some_logger`. Note the logger is looked up by the calling module's
`__name__`, so make sure that module's logger level is set (`get_logger` does
this).

### Metrics format

```python
{
    "metric_ok": {
        "fetch_user": {"count": 42, "total_time": 310.45, "min_time": 1.2, "max_time": 15.8}
    },
    "metric_exp": {
        "fetch_user": {"count": 2, "total_time": 3.0, "min_time": 0.9, "max_time": 2.1}
    },
}
```

### API

| Function                | Description                                                  |
|-------------------------|--------------------------------------------------------------|
| `record_timing(name)`   | Context manager that times the block under `name`.           |
| `get_metrics()`         | Snapshot of current metrics; nothing is cleared.             |
| `reset()`               | Clear all collected metrics.                                 |
| `get_and_reset()`       | Snapshot and clear in one atomic step (no timings are lost). |

These use a shared default collector, so importing the module from many files
uses the same metrics. For a separate, independent collector, create your own
`TimingCollector()` and use its `record()`, `get_metrics()`, `reset()` and
`get_and_reset()` methods. Create it once and reuse it.

### Logging

```python
from timing_lib.logger import get_logger

logger = get_logger(__name__)
logger.info("started")
```

Log line format:

```
2026-12-15 10:30:45 | INFO | my_module | my_function | message
```

(time | level | module | function | message)

## Notes

- Each process has its own collector. With multiple worker processes, each
  process must read and log its own metrics.
- The collector is thread-safe.
- Exceptions raised inside a timed block are recorded in `metric_exp` and then
  re-raised, so your own error handling is unaffected.

## Run the example

```
python example/example_usage.py
```

## Docker

```
docker build -t timing-lib .
docker run --rm timing-lib
```
