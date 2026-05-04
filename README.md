# Webhook Service

Small Python service that receives payment webhooks, validates signatures, and processes events.

This repo exists as a sandbox for the Numeo PR Review Agent trial task. Candidate agents will be run against PRs opened in this repo.

## What it does

- Receives webhook POSTs at `/webhooks/payment`
- Verifies HMAC signature against shared secret
- Persists event to in-memory store (mock DB)
- Returns 200 on success, 4xx on bad input, 5xx on processing failure

## Stack

- Python 3.11+
- FastAPI
- Pydantic v2
- pytest

## Run

```bash
pip install -e .
uvicorn webhook_service.main:app --reload --port 8080
```

## Test

```bash
pytest
```

## Layout

```
src/webhook_service/
  main.py            FastAPI app entry
  webhook_handler.py core webhook processing
  models.py          request/response shapes
  db.py              in-memory event store
tests/
  test_webhook.py    handler tests
```
