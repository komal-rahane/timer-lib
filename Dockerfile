FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

# The library has no third-party dependencies, so just copy the sources.
COPY timing_lib ./timing_lib
COPY example ./example

# Default: run the example. Override the command to run your own code.
CMD ["python", "example/example_usage.py"]
