"""
BUG-010 / SCRUM-23: a RUT already used by another company must answer 409
(not 500) in POST /api/auth/register and PUT /api/settings.

Requires a verified ADMIN test account. Credentials come from environment
variables and are never stored in this file:

    $env:SETTINGS_QA_USER='admin@pruebasettings'
    $env:SETTINGS_QA_PASSWORD='...'      (single quotes in PowerShell)

Optional: BASE_URL (default http://127.0.0.1:5000)
Each run registers one "owner" company with a random RUT (test data).
"""
import os
import random
import re
import secrets

import pytest
import requests

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:5000").rstrip("/")
QA_USER = os.environ.get("SETTINGS_QA_USER")
QA_PASSWORD = os.environ.get("SETTINGS_QA_PASSWORD")
TIMEOUT = 10

DUPLICATE_RUT_MESSAGE = "Ya existe una empresa registrada con ese RUT"
LEAK_HINTS = [
    "traceback", "sqlalchemy", "psycopg", "werkzeug", "integrityerror",
    "uniqueviolation", "companies_rut_key", "insert into",
]

pytestmark = pytest.mark.skipif(
    not (QA_USER and QA_PASSWORD),
    reason="SETTINGS_QA_USER / SETTINGS_QA_PASSWORD not set",
)


def random_rut():
    return "".join(random.choice("0123456789") for _ in range(8)) + "-" + random.choice("0123456789")


def register_payload(rut, name=None):
    suffix = secrets.token_hex(4)
    name = name or f"Dup Test {suffix}"
    return {
        "company_name": name,
        "contact_email": f"dup.{suffix}@example.com",
        "password": "Aa1!" + secrets.token_hex(6),
        "rut": rut,
    }


def register(payload):
    return requests.post(f"{BASE_URL}/api/auth/register", json=payload, timeout=TIMEOUT)


def expected_username(company_name):
    return "admin@" + re.sub(r"[^a-z0-9]", "", company_name.lower())


def assert_no_internal_leak(response):
    body = response.text.lower()
    for hint in LEAK_HINTS:
        assert hint not in body, f"response leaks internal detail: {hint}"


@pytest.fixture(scope="module")
def owner_rut():
    """A company registered through the API that owns a random RUT."""
    rut = random_rut()
    response = register(register_payload(rut))
    assert response.status_code == 201, f"could not create owner company: {response.status_code}"
    return rut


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
    return requests.put(f"{BASE_URL}/api/settings", headers=headers, json=payload, timeout=TIMEOUT)


@pytest.fixture
def restore_rut(auth_headers):
    original = get_company(auth_headers)["rut"]
    yield
    put_settings(auth_headers, {"rut": original or ""})


def test_register_with_existing_rut_returns_409(owner_rut):
    response = register(register_payload(owner_rut))
    assert response.status_code == 409
    assert response.json() == {"error": DUPLICATE_RUT_MESSAGE}
    assert_no_internal_leak(response)


def test_rejected_register_creates_no_user(owner_rut):
    payload = register_payload(owner_rut)
    assert register(payload).status_code == 409
    login = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": expected_username(
            payload["company_name"]), "password": payload["password"]},
        timeout=TIMEOUT,
    )
    # 401 = the user does not exist. 403 would mean an unverified user was left behind.
    assert login.status_code == 401


def test_settings_with_rut_of_other_company_returns_409(auth_headers, owner_rut, restore_rut):
    before = get_company(auth_headers)["rut"]
    response = put_settings(auth_headers, {"rut": owner_rut})
    assert response.status_code == 409
    assert response.json() == {"error": DUPLICATE_RUT_MESSAGE}
    assert_no_internal_leak(response)
    assert get_company(auth_headers)["rut"] == before


def test_settings_with_own_rut_returns_200(auth_headers, restore_rut):
    own_rut = random_rut()
    assert put_settings(auth_headers, {"rut": own_rut}).status_code == 200
    assert put_settings(auth_headers, {"rut": own_rut}).status_code == 200
    assert get_company(auth_headers)["rut"] == own_rut
