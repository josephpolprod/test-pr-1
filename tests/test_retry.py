"""Tests for retry helper."""

import pytest

from webhook_service.retry import RetryConfig, get_attempt_count, with_retry


def test_with_retry_returns_on_first_success() -> None:
    calls = {"n": 0}

    def fn() -> str:
        calls["n"] += 1
        return "ok"

    result = with_retry(fn, event_id="evt_succ_1")
    assert result == "ok"
    assert calls["n"] == 1
    assert get_attempt_count("evt_succ_1") == 1


def test_with_retry_recovers_after_failure() -> None:
    calls = {"n": 0}

    def fn() -> str:
        calls["n"] += 1
        if calls["n"] < 2:
            raise RuntimeError("transient")
        return "ok"

    result = with_retry(
        fn,
        event_id="evt_recover_1",
        config=RetryConfig(max_attempts=3, base_delay_sec=0.0),
    )
    assert result == "ok"
    assert calls["n"] == 2


def test_with_retry_raises_after_exhaustion() -> None:
    calls = {"n": 0}

    def fn() -> str:
        calls["n"] += 1
        raise ValueError("always fails")

    with pytest.raises(ValueError, match="always fails"):
        with_retry(
            fn,
            event_id="evt_fail_1",
            config=RetryConfig(max_attempts=2, base_delay_sec=0.0),
        )
    assert calls["n"] == 2
