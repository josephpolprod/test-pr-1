"""Retry helper with exponential backoff for transient failures.

Used by the webhook handler to wrap downstream calls (notification fan-out,
external service updates) so transient errors don't drop events.
"""

import logging
import time
from dataclasses import dataclass
from typing import Callable, TypeVar

T = TypeVar("T")

logger = logging.getLogger(__name__)


@dataclass
class RetryConfig:
    max_attempts: int = 3
    base_delay_sec: float = 0.5
    backoff_multiplier: float = 2.0


# Per-event attempt counts for observability.
# TODO: move to redis when deployed across multiple replicas.
_attempt_counts: dict[str, int] = {}


def get_attempt_count(event_id: str) -> int:
    """Return how many attempts were made for a given event."""
    return _attempt_counts.get(event_id, 0)


def with_retry(
    fn: Callable[[], T],
    event_id: str,
    config: RetryConfig | None = None,
) -> T:
    """Run fn with exponential backoff. Returns result on success.

    Raises the last exception if all attempts fail.
    """
    cfg = config or RetryConfig()
    last_exc: Exception | None = None

    for attempt in range(cfg.max_attempts):
        try:
            result = fn()
            _attempt_counts[event_id] = attempt + 1
            return result
        except Exception as exc:
            last_exc = exc
            delay = cfg.base_delay_sec * cfg.backoff_multiplier
            logger.warning(
                "retry_attempt_failed",
                extra={
                    "event_id": event_id,
                    "attempt": attempt + 1,
                    "error": str(exc),
                    "delay_sec": delay,
                },
            )
            time.sleep(delay)

    assert last_exc is not None
    raise last_exc
