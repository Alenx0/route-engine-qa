"""
SCRUM-12 (exploration): what happens with a user that the parent admin deactivates?

1. The deactivated user must not be able to log in again.
2. A token issued BEFORE the deactivation should stop working too.

Case 2 is a hypothesis from reading the code (tokens carry the role and the
decorators only read the token). If it fails, the failure IS the reproduction.

Requires a verified ADMIN test account. Credentials come from environment
variables and are never stored in this file:

    $env:SETTINGS_QA_USER='admin@pruebasettings'
    $env:SETTINGS_QA_PASSWORD='...'      (single quotes in PowerShell)

Optional: BASE_URL (default http://127.0.0.1:5000)
Each created driver is removed (deactivated) at the end of its test.
"""
import os
import secrets

import pytest
import requests

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:5000").rstrip("/")
QA_USER = os.environ.get("SETTINGS_QA_USER")
QA_PASSWORD = os.environ.get("SETTINGS_QA_PASSWORD")
TIMEOUT = 10
REJECTED = (401, 403, 422)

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


def find_user_id(admin_headers, email):
    """GET /api/settings/users: the response shape is not documented, so be defensive."""
    response = requests.get(
        f"{BASE_URL}/api/settings/users", headers=admin_headers, timeout=TIMEOUT)
    assert response.status_code == 200, f"user list failed: {response.status_code}"
    body = response.json()
    users = body if isinstance(body, list) else next(
        (value for value in body.values() if isinstance(value, list)), []
    )
    for user in users:
        if user.get("email") == email:
            return user["id"]
    pytest.fail("created driver not found in GET /api/settings/users")


@pytest.fixture(scope="module")
def admin_headers():
    response = login(QA_USER, QA_PASSWORD)
    assert response.status_code == 200, (
        f"admin login failed with {response.status_code}: check the environment variables"
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def driver(admin_headers):
    suffix = secrets.token_hex(4)
    credentials = {
        "full_name": f"Driver QA {suffix}",
        "email": f"driver.{suffix}@example.com",
        "password": "Aa1!" + secrets.token_hex(6),
    }
    created = requests.post(
        f"{BASE_URL}/api/drivers", headers=admin_headers, json=credentials, timeout=TIMEOUT
    )
    assert created.status_code == 201, f"could not create driver: {created.status_code}"
    credentials["employee_id"] = created.json()["driver"]["id"]
    credentials["user_id"] = find_user_id(admin_headers, credentials["email"])
    yield credentials
    requests.delete(
        f"{BASE_URL}/api/drivers/{credentials['employee_id']}", headers=admin_headers, timeout=TIMEOUT
    )


def deactivate(admin_headers, user_id):
    response = requests.put(
        f"{BASE_URL}/api/settings/users/{user_id}/toggle", headers=admin_headers, timeout=TIMEOUT
    )
    assert response.status_code == 200, f"toggle failed: {response.status_code}"


def test_control_driver_token_works_before_deactivation(driver):
    token = login(driver["email"], driver["password"]).json()["access_token"]
    response = requests.get(
        f"{BASE_URL}/api/driver/profile", headers={"Authorization": f"Bearer {token}"}, timeout=TIMEOUT
    )
    assert response.status_code == 200, f"control failed with {response.status_code}"


def test_deactivated_user_cannot_log_in(admin_headers, driver):
    deactivate(admin_headers, driver["user_id"])
    response = login(driver["email"], driver["password"])
    assert response.status_code in REJECTED, f"expected rejection, got {response.status_code}"


def test_token_issued_before_deactivation_is_rejected(admin_headers, driver):
    token = login(driver["email"], driver["password"]).json()["access_token"]
    deactivate(admin_headers, driver["user_id"])
    response = requests.get(
        f"{BASE_URL}/api/driver/profile", headers={"Authorization": f"Bearer {token}"}, timeout=TIMEOUT
    )
    assert response.status_code in REJECTED, (
        f"deactivated user's old token still works: got {response.status_code}"
    )
