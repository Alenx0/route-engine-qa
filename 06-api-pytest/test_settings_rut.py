"""
BUG-009 / SCRUM-22: PUT /api/settings must answer 400 (not 500) when a text
field is longer than its column allows.

Requires a verified ADMIN test account. Credentials come from environment
variables and are never stored in this file:

    $env:SETTINGS_QA_USER='admin@pruebasettings'
    $env:SETTINGS_QA_PASSWORD='...'      (single quotes in PowerShell)

Optional: BASE_URL (default http://127.0.0.1:5000)
"""
import os
import random

import pytest
import requests

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:5000").rstrip("/")
QA_USER = os.environ.get("SETTINGS_QA_USER")
QA_PASSWORD = os.environ.get("SETTINGS_QA_PASSWORD")
TIMEOUT = 10

RUT_TOO_LONG_MESSAGE = "El RUT no puede tener más de 20 caracteres"
LEAK_HINTS = [
    "traceback", "sqlalchemy", "psycopg", "werkzeug", "update companies",
    "stringdatarighttruncation", "character varying",
]

pytestmark = pytest.mark.skipif(
    not (QA_USER and QA_PASSWORD),
    reason="SETTINGS_QA_USER / SETTINGS_QA_PASSWORD not set",
)


def random_digits(length):
    return "".join(random.choice("0123456789") for _ in range(length))


@pytest.fixture(scope="module")
def auth_headers():
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": QA_USER, "password": QA_PASSWORD},
        timeout=TIMEOUT,
    )
    assert response.status_code == 200, (
        f"login failed with {response.status_code}: check the environment variables"
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def get_company(headers):
    response = requests.get(f"{BASE_URL}/api/settings",
                            headers=headers, timeout=TIMEOUT)
    assert response.status_code == 200
    return response.json()["company"]


def put_settings(headers, payload):
    return requests.put(
        f"{BASE_URL}/api/settings", headers=headers, json=payload, timeout=TIMEOUT
    )


def assert_no_internal_leak(response):
    body = response.text.lower()
    for hint in LEAK_HINTS:
        assert hint not in body, f"response leaks internal detail: {hint}"


@pytest.fixture(autouse=True)
def restore_company(auth_headers):
    """Put name and rut back after every test so runs do not depend on each other."""
    original = get_company(auth_headers)
    yield
    put_settings(
        auth_headers,
        {"name": original["name"], "rut": original["rut"] or ""},
    )


def test_rut_of_exactly_20_chars_is_accepted(auth_headers):
    rut = random_digits(20)
    response = put_settings(auth_headers, {"rut": rut})
    assert response.status_code == 200
    assert get_company(auth_headers)["rut"] == rut


@pytest.mark.parametrize("length", [21, 25, 100, 1000])
def test_rut_longer_than_20_returns_400(auth_headers, length):
    before = get_company(auth_headers)["rut"]
    response = put_settings(auth_headers, {"rut": random_digits(length)})
    assert response.status_code == 400
    assert response.json() == {"error": RUT_TOO_LONG_MESSAGE}
    assert_no_internal_leak(response)
    assert get_company(auth_headers)["rut"] == before


def test_name_longer_than_150_returns_400(auth_headers):
    before = get_company(auth_headers)["name"]
    response = put_settings(auth_headers, {"name": "A" * 151})
    assert response.status_code == 400
    assert_no_internal_leak(response)
    assert get_company(auth_headers)["name"] == before


def test_name_of_exactly_150_chars_is_accepted(auth_headers):
    response = put_settings(auth_headers, {"name": "A" * 150})
    assert response.status_code == 200
    assert get_company(auth_headers)["name"] == "A" * 150


def test_rejected_request_changes_nothing(auth_headers):
    before = get_company(auth_headers)
    response = put_settings(
        auth_headers,
        {"name": "Name That Must Not Be Saved", "rut": random_digits(25)},
    )
    assert response.status_code == 400
    after = get_company(auth_headers)
    assert after["name"] == before["name"]
    assert after["rut"] == before["rut"]
