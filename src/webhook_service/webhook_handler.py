"""Core webhook processing logic.

Handles signature verification, idempotency, event persistence, and
downstream notification with retry.
"""

import hashlib
import hmac
import logging
from datetime import datetime, timezone

from webhook_service.db import EventStore
from webhook_service.models import ProcessedEvent, WebhookEvent
from webhook_service.retry import RetryConfig, with_retry

logger = logging.getLogger(__name__)


class SignatureError(Exception):
    """Raised when webhook signature verification fails."""


class DuplicateEventError(Exception):
    """Raised when an event with the same id has already been processed."""


class DownstreamNotifyError(Exception):
    """Raised when downstream notification fails after all retries."""


def verify_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify HMAC-SHA256 signature using constant-time comparison."""
    expected = hmac.new(
        secret.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def _notify_downstream(event_id: str, event_type: str) -> None:
    """Notify downstream consumers about a processed event.

    Currently a stub. In production this would POST to an internal queue
    or fan-out service. Wrapped by `with_retry` to handle transient errors.
    """
    logger.info(
        "downstream_notified",
        extra={"event_id": event_id, "event_type": event_type},
    )


def process_event(
    event: WebhookEvent,
    store: EventStore,
) -> ProcessedEvent:
    """Persist event after idempotency check, then notify downstream.

    Raises:
        DuplicateEventError: if event_id already processed.
        DownstreamNotifyError: if notification fails after all retries.
    """
    if store.exists(event.id):
        logger.info("event_already_processed", extra={"event_id": event.id})
        raise DuplicateEventError(f"Event {event.id} already processed")

    now = datetime.now(timezone.utc)
    record = ProcessedEvent(
        event_id=event.id,
        event_type=event.type,
        received_at=event.created_at,
        processed_at=now,
        status="processed",
        raw=event.model_dump(mode="json"),
    )
    store.save(record)
    logger.info(
        "event_processed",
        extra={"event_id": event.id, "event_type": event.type.value},
    )

    try:
        with_retry(
            lambda: _notify_downstream(event.id, event.type.value),
            event_id=event.id,
            config=RetryConfig(max_attempts=3, base_delay_sec=0.5),
        )
    except Exception as exc:
        logger.error(
            "downstream_notify_failed",
            extra={"event_id": event.id, "error": str(exc)},
        )
        raise DownstreamNotifyError(
            f"Failed to notify downstream for event {event.id}"
        ) from exc

    return record
