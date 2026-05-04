"""FastAPI app exposing webhook endpoint."""

import logging
import os

from fastapi import Depends, FastAPI, Header, HTTPException, Request

from webhook_service.db import EventStore, get_store
from webhook_service.models import WebhookEvent, WebhookResponse
from webhook_service.webhook_handler import (
    DuplicateEventError,
    SignatureError,
    process_event,
    verify_signature,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Webhook Service", version="0.1.0")

WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "dev-secret-change-me")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/webhooks/payment", response_model=WebhookResponse)
async def receive_payment_webhook(
    request: Request,
    x_signature: str = Header(..., alias="X-Signature"),
    store: EventStore = Depends(get_store),
) -> WebhookResponse:
    body = await request.body()

    if not verify_signature(body, x_signature, WEBHOOK_SECRET):
        logger.warning("invalid_signature")
        raise HTTPException(status_code=401, detail="Invalid signature")

    try:
        event = WebhookEvent.model_validate_json(body)
    except ValueError as exc:
        logger.warning("invalid_payload", extra={"error": str(exc)})
        raise HTTPException(status_code=400, detail="Invalid payload") from exc

    try:
        record = process_event(event, store)
    except DuplicateEventError:
        return WebhookResponse(received=True, event_id=event.id)

    return WebhookResponse(received=True, event_id=record.event_id)
