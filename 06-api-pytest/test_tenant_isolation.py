"""
SCRUM-16: data isolation between companies (multi-tenant).

Two throwaway companies take part:
  A = the owner of the resources   (TENANT_A_USER / TENANT_A_PASSWORD)
  B = the "attacker" admin         (SETTINGS_QA_USER / SETTINGS_QA_PASSWORD)

A creates a driver. Then B, using its own valid token, tries to see, deactivate or
modify A's resources. Every attempt must be rejected (403/404) and A's data must stay
intact. Credentials come from environment variables and are never stored here:

    $env:TENANT_A_USER='admin@tenantaqa'
    $env:TENANT_A_PASSWORD='...'
    $env:SETTINGS_QA_USER='admin@pruebasettings'
    $env:SETTINGS_QA_PASSWORD='...'      (single quotes in PowerShell)

Optional: BASE_URL (default http://127.0.0.1:5000)
Needs the backend started with RATELIMIT_ENABLED=false.
"""
import base64
import json
import os
import secrets

import pytest
import requests

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:5000").rstrip("/")
A_USER = os.environ.get("TENANT_A_USER")
A_PASSWORD = os.environ.get("TENANT_A_PASSWORD")
B_USER = os.environ.get("SETTINGS_QA_USER")
B_PASSWORD = os.environ.get("SETTINGS_QA_PASSWORD")
TIMEOUT = 10
DENIED = (403, 404)

pytestmark = pytest.mark.skipif(
    not (A_USER and A_PASSWORD and B_USER and B_PASSWORD),
    reason="TENANT_A_* and SETTINGS_QA_* environment variables not set",
)


def login(email, password):
    return requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": email, "password": password},
        timeout=TIMEOUT,
    )


def token_claims(token):
    payload = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))


def user_list(headers):
    response = requests.get(
        f"{BASE_URL}/api/settings/users", headers=headers, timeout=TIMEOUT)
    assert response.status_code == 200, f"user list failed: {response.status_code}"
    body = response.json()
    users = body if isinstance(body, list) else next(
        (value for value in body.values() if isinstance(value, list)), []
    )
    return users


@pytest.fixture(scope="module")
def headers_a():
    response = login(A_USER, A_PASSWORD)
    assert response.status_code == 200, f"tenant A login failed: {response.status_code}"
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture(scope="module")
def headers_b():
    response = login(B_USER, B_PASSWORD)
    assert response.status_code == 200, f"tenant B login failed: {response.status_code}"
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture(scope="module")
def company_id_a(headers_a):
    return token_claims(headers_a["Authorization"].split(" ")[1])["company_id"]


@pytest.fixture
def driver_of_a(headers_a):
    """A driver that belongs to company A. Deactivated at the end."""
    suffix = secrets.token_hex(4)
    data = {
        "full_name": f"Isolation Driver {suffix}",
        "email": f"isolation.{suffix}@example.com",
        "password": "Aa1!" + secrets.token_hex(6),
    }
    created = requests.post(f"{BASE_URL}/api/drivers",
                            headers=headers_a, json=data, timeout=TIMEOUT)
    assert created.status_code == 201, f"could not create driver in A: {created.status_code}"
    data["employee_id"] = created.json()["driver"]["id"]
    user = next((u for u in user_list(headers_a)
                if u.get("email") == data["email"]), None)
    assert user is not None, "driver of A not found in A's user list"
    data["user_id"] = user["id"]
    yield data
    requests.delete(
        f"{BASE_URL}/api/drivers/{data['employee_id']}", headers=headers_a, timeout=TIMEOUT)


def driver_can_still_log_in(driver):
    return login(driver["email"], driver["password"]).status_code == 200


def test_control_company_a_sees_its_own_driver(headers_a, driver_of_a):
    response = requests.get(f"{BASE_URL}/api/drivers",
                            headers=headers_a, timeout=TIMEOUT)
    assert response.status_code == 200
    assert driver_of_a["full_name"] in response.text


def test_company_b_does_not_see_drivers_of_a(headers_b, driver_of_a):
    response = requests.get(f"{BASE_URL}/api/drivers",
                            headers=headers_b, timeout=TIMEOUT)
    assert response.status_code == 200
    assert driver_of_a["full_name"] not in response.text
    assert driver_of_a["email"] not in response.text


def test_company_b_does_not_see_users_of_a(headers_b, driver_of_a):
    response = requests.get(
        f"{BASE_URL}/api/settings/users", headers=headers_b, timeout=TIMEOUT)
    assert response.status_code == 200
    assert driver_of_a["email"] not in response.text


def test_company_b_cannot_deactivate_driver_of_a(headers_b, driver_of_a):
    response = requests.delete(
        f"{BASE_URL}/api/drivers/{driver_of_a['employee_id']}", headers=headers_b, timeout=TIMEOUT
    )
    assert response.status_code in DENIED, f"expected 403/404, got {response.status_code}"
    assert driver_can_still_log_in(
        driver_of_a), "driver of A was deactivated by B"


def test_company_b_cannot_toggle_user_of_a(headers_b, driver_of_a):
    response = requests.put(
        f"{BASE_URL}/api/settings/users/{driver_of_a['user_id']}/toggle",
        headers=headers_b,
        timeout=TIMEOUT,
    )
    assert response.status_code in DENIED, f"expected 403/404, got {response.status_code}"
    assert driver_can_still_log_in(driver_of_a), "user of A was toggled by B"


def test_company_b_cannot_change_plan_of_a(headers_a, headers_b, company_id_a):
    plan_before = requests.get(
        f"{BASE_URL}/api/settings/plan", headers=headers_a, timeout=TIMEOUT).json()
    response = requests.put(
        f"{BASE_URL}/api/settings/plan/{company_id_a}",
        headers=headers_b,
        json={"plan_key": "starter"},
        timeout=TIMEOUT,
    )
    assert response.status_code in DENIED, f"expected 403/404, got {response.status_code}"
    plan_after = requests.get(
        f"{BASE_URL}/api/settings/plan", headers=headers_a, timeout=TIMEOUT).json()
    assert plan_after == plan_before
