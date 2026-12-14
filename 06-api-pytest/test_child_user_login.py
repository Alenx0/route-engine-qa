"""
BUG-012 / SCRUM-25: a child user (driver) created by the parent admin must be able
to log in without verifying an email. The company owner (registered through
POST /api/auth/register) still has to verify the email first.

Requires a verified ADMIN test account. Credentials come from environment
variables and are never stored in this file:

    $env:SETTINGS_QA_USER='admin@pruebasettings'
    $env:SETTINGS_QA_PASSWORD='...'      (single quotes in PowerShell)

Optional: BASE_URL (default http://127.0.0.1:5000)
Needs the backend started with RATELIMIT_ENABLED=false (registers one company per run).
Each created driver is deactivated at the end of its test.
"""
import os
import secrets

import pytest
import requests

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:5000").rstrip("/")
QA_USER = os.environ.get("SETTINGS_QA_USER")
QA_PASSWORD = os.environ.get("SETTINGS_QA_PASSWORD")
TIMEOUT = 10

EXPECTED_DRIVER_LOGIN_STATUS = 200
EXPECTED_UNVERIFIED_OWNER_STATUS = 403

pytestmark = pytest.mark.skipif(
    not (QA_USER and QA_PASSWORD),
    reason="SETTINGS_QA_USER / SETTINGS_QA_PASSWORD not set",
)


def login(email, password):
    return requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": email, "password": password},
        timeout=TIMEOUT,
    )


@pytest.fixture(scope="module")
def admin_headers():
    response = login(QA_USER, QA_PASSWORD)
    assert response.status_code == 200, (
        f"admin login failed with {response.status_code}: check the environment variables"
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def new_driver(admin_headers):
    """Creates a driver through the API and deactivates it afterwards."""
    suffix = secrets.token_hex(4)
    credentials = {
        "full_name": f"Driver QA {suffix}",
        "email": f"driver.{suffix}@example.com",
        "password": "Aa1!" + secrets.token_hex(6),
    }
    response = requests.post(
        f"{BASE_URL}/api/drivers", headers=admin_headers, json=credentials, timeout=TIMEOUT
    )
    assert response.status_code == 201, f"could not create driver: {response.status_code}"
    driver_id = response.json()["driver"]["id"]
    yield credentials
    requests.delete(f"{BASE_URL}/api/drivers/{driver_id}",
                    headers=admin_headers, timeout=TIMEOUT)


def test_new_driver_can_log_in(new_driver):
    response = login(new_driver["email"], new_driver["password"])
    assert response.status_code == EXPECTED_DRIVER_LOGIN_STATUS
    assert response.json()["user"]["role"] == "CONDUCTOR"


def test_driver_with_wrong_password_is_rejected(new_driver):
    response = login(new_driver["email"], new_driver["password"] + "x")
    assert response.status_code == 401


def test_company_owner_still_needs_email_verification():
    suffix = secrets.token_hex(4)
    payload = {
        "company_name": f"Owner Check {suffix}",
        "contact_email": f"owner.{suffix}@example.com",
        "password": "Aa1!" + secrets.token_hex(6),
    }
    response = requests.post(
        f"{BASE_URL}/api/auth/register", json=payload, timeout=TIMEOUT)
    assert response.status_code == 201
    username = response.json()["username"]
    owner_login = login(username, payload["password"])
    assert owner_login.status_code == EXPECTED_UNVERIFIED_OWNER_STATUS
