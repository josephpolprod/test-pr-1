"""Pydantic models for webhook events."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class EventType(str, Enum):
    PAYMENT_SUCCEEDED = "payment.succeeded"
    PAYMENT_FAILED = "payment.failed"
    PAYMENT_REFUNDED = "payment.refunded"


class WebhookEvent(BaseModel):
    """Incoming webhook payload from payments provider."""

    id: str = Field(..., description="Provider event id, idempotent")
    type: EventType
    created_at: datetime
    data: dict[str, Any]
    livemode: bool = False


class ProcessedEvent(BaseModel):
    """Persisted event record."""

    event_id: str
    event_type: EventType
    received_at: datetime
    processed_at: datetime
    status: str
    raw: dict[str, Any]


class WebhookResponse(BaseModel):
    received: bool
    event_id: str
