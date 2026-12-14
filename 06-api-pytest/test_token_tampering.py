"""
SCRUM-12: the API must reject forged, altered or malformed tokens.

A protected endpoint (GET /api/settings) is called with several bad tokens.
Every one must be rejected with a clear 4xx (401 or 422), never 200 and never 500,
and the response must not leak internal details.

Requires a verified ADMIN test account. Credentials come from environment
variables and are never stored in this file:

    $env:SETTINGS_QA_USER='admin@pruebasettings'
    $env:SETTINGS_QA_PASSWORD='...'      (single quotes in PowerShell)

Optional: BASE_URL (default http://127.0.0.1:5000)
"""
import base64
import json
import os

import pytest
import requests

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:5000").rstrip("/")
QA_USER = os.environ.get("SETTINGS_QA_USER")
QA_PASSWORD = os.environ.get("SETTINGS_QA_PASSWORD")
TIMEOUT = 10
PROTECTED_URL = f"{BASE_URL}/api/settings"
REJECTED = (401, 422)
LEAK_HINTS = ["traceback", "sqlalchemy",
              "psycopg", "werkzeug", "secret", "select "]

pytestmark = pytest.mark.skipif(
    not (QA_USER and QA_PASSWORD),
    reason="SETTINGS_QA_USER / SETTINGS_QA_PASSWORD not set",
)


def b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def b64url_decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def split_token(token):
    header, payload, signature = token.split(".")
    return json.loads(b64url_decode(header)), json.loads(b64url_decode(payload)), signature


def encode_json(obj) -> str:
    return b64url_encode(json.dumps(obj, separators=(",", ":")).encode())


@pytest.fixture(scope="module")
def valid_token():
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": QA_USER, "password": QA_PASSWORD},
        timeout=TIMEOUT,
    )
    assert response.status_code == 200, (
        f"login failed with {response.status_code}: check the environment variables"
    )
    return response.json()["access_token"]


def call_with(authorization_header):
    headers = {} if authorization_header is None else {
        "Authorization": authorization_header}
    return requests.get(PROTECTED_URL, headers=headers, timeout=TIMEOUT)


def assert_rejected(response):
    assert response.status_code in REJECTED, f"expected 401/422, got {response.status_code}"
    body = response.text.lower()
    for hint in LEAK_HINTS:
        assert hint not in body, f"response leaks internal detail: {hint}"


def test_valid_token_is_accepted(valid_token):
    """Control: without this, the rejections below could be a broken environment."""
    assert call_with(f"Bearer {valid_token}").status_code == 200


def test_no_authorization_header_is_rejected():
    assert_rejected(call_with(None))


@pytest.mark.parametrize("header", [
    "Bearer ",
    "Bearer garbage",
    "Bearer a.b.c",
    "Bearer ....",
    "Token abc.def.ghi",
    "Basic YWRtaW46YWRtaW4=",
])
def test_malformed_authorization_is_rejected(header):
    assert_rejected(call_with(header))


def test_token_with_tampered_signature_is_rejected(valid_token):
    header, payload, signature = valid_token.split(".")
    flipped = ("A" if signature[0] != "A" else "B") + signature[1:]
    assert_rejected(call_with(f"Bearer {header}.{payload}.{flipped}"))


def test_token_with_elevated_role_and_original_signature_is_rejected(valid_token):
    header, payload, signature = valid_token.split(".")
    claims = json.loads(b64url_decode(payload))
    claims["role"] = "SUPER_ADMIN"
    assert_rejected(
        call_with(f"Bearer {header}.{encode_json(claims)}.{signature}"))


def test_token_with_other_company_and_original_signature_is_rejected(valid_token):
    header, payload, signature = valid_token.split(".")
    claims = json.loads(b64url_decode(payload))
    claims["company_id"] = claims["company_id"] + 1
    assert_rejected(
        call_with(f"Bearer {header}.{encode_json(claims)}.{signature}"))


@pytest.mark.parametrize("alg", ["none", "None", "NONE"])
def test_unsigned_token_with_alg_none_is_rejected(valid_token, alg):
    _, payload, _ = valid_token.split(".")
    claims = json.loads(b64url_decode(payload))
    claims["role"] = "SUPER_ADMIN"
    header = encode_json({"alg": alg, "typ": "JWT"})
    assert_rejected(call_with(f"Bearer {header}.{encode_json(claims)}."))
