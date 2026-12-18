"""
SCRUM-13 / BUG-013: the login is limited to 10 attempts per minute per client IP, and the limit
cannot be bypassed by sending a forged X-Forwarded-For header.

Needs the backend started WITH the rate limiter on (do not set RATELIMIT_ENABLED=false) and with
TRUSTED_PROXY_COUNT unset (default 0). It uses up the login limit of this machine's IP for about a
minute, so it is skipped unless RATE_LIMIT_TESTS=1 and it should be run on its own, after the rest
of the suite:

    $env:RATE_LIMIT_TESTS='1'
    python -m pytest test_rate_limit_login.py -q
    Remove-Item Env:RATE_LIMIT_TESTS

Optional: BASE_URL (default http://127.0.0.1:5000)
No real account is needed: the attempts use an email that does not exist.
"""
import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:5000").rstrip("/")
TIMEOUT = 10
ATTEMPTS = 12
LIMIT = 10

pytestmark = pytest.mark.skipif(
    not os.environ.get("RATE_LIMIT_TESTS"),
    reason="RATE_LIMIT_TESTS not set (this test uses up the login limit for a minute)",
)


def attempt(extra_headers=None):
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={
            "email": f"ratelimit.{uuid.uuid4().hex[:8]}@example.com", "password": "x"},
        headers=extra_headers or {},
        timeout=TIMEOUT,
    )
    return response.status_code


def test_login_is_limited_after_ten_attempts():
    statuses = [attempt() for _ in range(ATTEMPTS)]
    assert 500 not in statuses, f"server error among {statuses}"
    assert 429 in statuses, f"no 429 in {ATTEMPTS} attempts: {statuses}"
    first_429 = statuses.index(429)
    assert first_429 <= LIMIT, f"limit looser than {LIMIT}: first 429 at attempt {first_429 + 1}"
    assert set(statuses[first_429:]) == {
        429}, f"limit lifted too early: {statuses}"


def test_forged_forwarded_for_does_not_bypass_the_limit():
    statuses = [attempt({"X-Forwarded-For": f"10.0.0.{i}"})
                for i in range(1, ATTEMPTS + 1)]
    assert 500 not in statuses, f"server error among {statuses}"
    assert 429 in statuses, (
        f"a different X-Forwarded-For on every attempt avoided the limit: {statuses}"
    )
