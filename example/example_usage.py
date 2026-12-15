"""Example showing how an async application uses timing_lib.

Run from the repository root:
    python example/example_usage.py          # module at INFO  -> DEBUG blocks skipped
    python example/example_usage.py DEBUG    # module at DEBUG -> INFO + DEBUG blocks recorded
"""
import asyncio
import json
import logging
import os
import random
import sys

# Allow running this file directly without installing the package.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from timing_lib.calculate_timing import get_and_reset, record_timing
from timing_lib.logger import get_logger

# The module's log level decides which timed blocks are recorded.
LOG_LEVEL = (sys.argv[1] if len(sys.argv) > 1 else "DEBUG").upper()
logger = get_logger(__name__, getattr(logging, LOG_LEVEL))


async def fetch_user():
    """Component that always succeeds -> metric_ok."""
    with record_timing("fetch_user"):
        await asyncio.sleep(random.uniform(0.05, 0.15))


async def fetch_orders():
    """Component that always succeeds -> metric_ok."""
    with record_timing("fetch_orders"):
        await asyncio.sleep(random.uniform(0.1, 0.3))


async def fetch_orders_detail():
    """DEBUG-level block -> recorded only when this module is at DEBUG."""
    with record_timing("fetch_orders_detail", level="DEBUG"):
        await asyncio.sleep(random.uniform(0.01, 0.05))


async def call_payment_api(fail: bool):
    """Component that sometimes raises -> metric_ok and metric_exp."""
    with record_timing("call_payment_api"):
        await asyncio.sleep(random.uniform(0.02, 0.1))
        if fail:
            raise ConnectionError("payment service unavailable")


async def call_payment_api_safe(fail: bool):
    try:
        await call_payment_api(fail)
    except ConnectionError as exc:
        # The timing library re-raises, so the app still handles errors itself.
        logger.warning("handled error: %s", exc)


async def main():
    logger.info("starting workload (module log level: %s)", LOG_LEVEL)

    # Simulate a batch of requests running concurrently.
    tasks = []
    for i in range(10):
        tasks.append(fetch_user())
        tasks.append(fetch_orders())
        tasks.append(fetch_orders_detail())
        # Every 3rd payment call fails.
        tasks.append(call_payment_api_safe(fail=(i % 3 == 0)))
    await asyncio.gather(*tasks)

    # In a real app this would run at the end of each 1-minute window.
    metrics = get_and_reset()

    logger.info("metric_ok:\n%s", json.dumps(metrics["metric_ok"], indent=2))
    logger.info("metric_exp:\n%s", json.dumps(metrics["metric_exp"], indent=2))


if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(main())
    finally:
        loop.close()
