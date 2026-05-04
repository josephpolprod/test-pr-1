"""Tests for webhook handler core logic."""

import hashlib
import hmac
import json
from datetime import datetime, timezone

import pytest

from webhook_service.db import EventStore
from webhook_service.models import EventType, WebhookEvent
from webhook_service.webhook_handler import (
    DuplicateEventError,
    process_event,
    verify_signature,
)


SECRET = "test-secret"


def _sign(payload: bytes, secret: str = SECRET) -> str:
    return hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()


def _make_event(event_id: str = "evt_test_1") -> WebhookEvent:
    return WebhookEvent(
        id=event_id,
        type=EventType.PAYMENT_SUCCEEDED,
        created_at=datetime.now(timezone.utc),
        data={"amount": 1000, "currency": "USD"},
    )


def test_verify_signature_accepts_valid() -> None:
    payload = b'{"id":"evt_1"}'
    sig = _sign(payload)
    assert verify_signature(payload, sig, SECRET) is True


def test_verify_signature_rejects_invalid() -> None:
    payload = b'{"id":"evt_1"}'
    assert verify_signature(payload, "wrong", SECRET) is False


def test_verify_signature_rejects_tampered_payload() -> None:
    payload = b'{"id":"evt_1"}'
    sig = _sign(payload)
    tampered = b'{"id":"evt_2"}'
    assert verify_signature(tampered, sig, SECRET) is False


def test_process_event_persists() -> None:
    store = EventStore()
    event = _make_event("evt_persist")
    record = process_event(event, store)
    assert record.event_id == "evt_persist"
    assert record.status == "processed"
    assert store.count() == 1


def test_process_event_idempotent_raises() -> None:
    store = EventStore()
    event = _make_event("evt_dup")
    process_event(event, store)
    with pytest.raises(DuplicateEventError):
        process_event(event, store)
    assert store.count() == 1
