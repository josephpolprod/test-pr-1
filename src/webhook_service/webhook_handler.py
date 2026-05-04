"""Core webhook processing logic.

Handles signature verification, idempotency, and event persistence.
"""

import hashlib
import hmac
import logging
from datetime import datetime, timezone

from webhook_service.db import EventStore
from webhook_service.models import ProcessedEvent, WebhookEvent

logger = logging.getLogger(__name__)


class SignatureError(Exception):
    """Raised when webhook signature verification fails."""


class DuplicateEventError(Exception):
    """Raised when an event with the same id has already been processed."""


def verify_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify HMAC-SHA256 signature using constant-time comparison."""
    expected = hmac.new(
        secret.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def process_event(
    event: WebhookEvent,
    store: EventStore,
) -> ProcessedEvent:
    """Persist event after idempotency check.

    Raises:
        DuplicateEventError: if event_id already processed.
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
    return record
