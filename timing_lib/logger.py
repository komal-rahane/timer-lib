import logging
import sys

LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(funcName)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def get_logger(module_name: str, level: int = logging.INFO) -> logging.Logger:
    """Return a logger for the given module name.

    Each log line has the format:
        <current time> | <log level> | <module name> | <function name> | <message>

    Usage:
        logger = get_logger(__name__)
        logger.info("started")
    """
    logger = logging.getLogger(module_name)
    logger.setLevel(level)

    # Avoid adding duplicate handlers if get_logger is called repeatedly.
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT))
        logger.addHandler(handler)
        logger.propagate = False

    return logger
