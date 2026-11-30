"""
Logging setup. All our loggers are named "lessons.<something>" so we configure just
the "lessons" logger and leave uvicorn's own logging alone.
"""
import logging

LOGGER_NAME = "lessons"
FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"


def setup_logging(level: str = "INFO", log_file: str = "") -> None:
    """Configure logging. Safe to call more than once (no duplicate handlers)."""
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level.upper())
    logger.propagate = False

    # Remove handlers added by an earlier call, so calling twice does not duplicate lines.
    for handler in list(logger.handlers):
        if getattr(handler, "_lessons_handler", False):
            logger.removeHandler(handler)
            handler.close()

    formatter = logging.Formatter(FORMAT)
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if log_file:
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))
    for handler in handlers:
        handler.setFormatter(formatter)
        handler._lessons_handler = True  # type: ignore[attr-defined]
        logger.addHandler(handler)
