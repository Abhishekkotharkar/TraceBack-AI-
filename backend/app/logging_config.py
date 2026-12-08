import logging
import structlog
from .config import settings

def configure_logging():
    logging.basicConfig(format="%(message)s",level=settings.log_level.upper())
    structlog.configure(processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso",utc=True),
        structlog.processors.JSONRenderer(),
    ])
