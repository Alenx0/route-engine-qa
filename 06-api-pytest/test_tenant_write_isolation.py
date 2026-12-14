"""
SCRUM-16: write isolation between companies (clients and vehicles).

Company A (TENANT_A_*) is a throwaway company: for every attack it creates its own client
and vehicle. Company B (SETTINGS_QA_*) then tries to modify / delete them using A's ids.
Two things must hold:
  1. B gets the same status it gets for an id that does not exist (999999999).
  2. A's resource is exactly the same afterwards (nothing changed, nothing deleted).

Nothing real is touched: only data created by this test in company A.

    $env:TENANT_A_USER='admin@tenantaqa'      $env:TENANT_A_PASSWORD='...'
    $env:SETTINGS_QA_USER='admin@pruebasettings'   $env:SETTINGS_QA_PASSWORD='...'
Optional: BASE_URL. Needs the backend with RATELIMIT_ENABLED=false.

Red check (no file edit): set RED_CHECK_ATTACKER_IS_OWNER=1 -> "B" uses A's own token,
so the attacks legitimately succeed and the tests must FAIL. Remove the variable afterwards.
"""
import os
import random
import string

import pytest
import requests

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:5000").rstrip("/")
A_USER = os.environ.get("TENANT_A_USER")
A_PASSWORD = os.environ.get("TENANT_A_PASSWORD")
B_USER = os.environ.get("SETTINGS_QA_USER")
B_PASSWORD = os.environ.get("SETTINGS_QA_PASSWORD")
RED_CHECK = bool(os.environ.get("RED_CHECK_ATTACKER_IS_OWNER"))
TIMEOUT = 15
NONEXISTENT_ID = 999999999

pytestmark = pytest.mark.skipif(
    not (A_USER and A_PASSWORD and B_USER and B_PASSWORD),
    reason="TENANT_A_* or SETTINGS_QA_* not set",
)


def login(user, password):
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": user, "password": password},
        timeout=TIMEOUT,
    )
    assert response.status_code == 200, f"login failed for {user}: {response.status_code}"
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture(scope="module")
def headers_a():
    return login(A_USER, A_PASSWORD)


@pytest.fixture(scope="module")
def headers_b(headers_a):
    if RED_CHECK:
        return headers_a
    return login(B_USER, B_PASSWORD)


def as_list(payload):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for value in payload.values():
            if isinstance(value, list):
                return value
    return []


def find_item(headers, path, item_id):
    response = requests.get(BASE_URL + path, headers=headers, timeout=TIMEOUT)
    assert response.status_code == 200, f"GET {path} gave {response.status_code}"
    for item in as_list(response.json()):
        if isinstance(item, dict) and item.get("id") == item_id:
            return item
    return None


@pytest.fixture
def a_client(headers_a):
    name = "QA-Tenant-Client-" + \
        "".join(random.choices(string.ascii_lowercase, k=6))
    response = requests.post(f"{BASE_URL}/api/clients", json={"name": name},
                             headers=headers_a, timeout=TIMEOUT)
    assert response.status_code == 201, f"could not create client in A: {response.status_code}"
    client_id = response.json()["client"]["id"]
    yield client_id
    requests.delete(f"{BASE_URL}/api/clients/{client_id}",
                    headers=headers_a, timeout=TIMEOUT)


@pytest.fixture
def a_vehicle(headers_a):
    plate = "QA" + "".join(random.choices(string.digits, k=4))
    response = requests.post(f"{BASE_URL}/api/vehicles", json={"plate": plate},
                             headers=headers_a, timeout=TIMEOUT)
    assert response.status_code == 201, f"could not create vehicle in A: {response.status_code}"
    vehicle_id = response.json()["vehicle"]["id"]
    yield vehicle_id
    requests.delete(f"{BASE_URL}/api/maintenance/vehicles/{vehicle_id}",
                    headers=headers_a, timeout=TIMEOUT)


def attack(headers, method, path, body):
    return requests.request(method, BASE_URL + path, json=body, headers=headers, timeout=TIMEOUT)


CLIENT_ATTACKS = [
    ("PUT", "/api/clients/{id}", {"name": "HACKED-BY-B"}),
    ("DELETE", "/api/clients/{id}", None),
    ("POST", "/api/clients/{id}/locations",
     {"address": "HACKED", "name": "HACKED"}),
]

VEHICLE_ATTACKS = [
    ("PUT", "/api/vehicles/{id}", {"plate": "HACKED1", "brand": "HACKED"}),
    ("PUT", "/api/vehicles/{id}/status", {"status": "MAINTENANCE"}),
    ("PUT", "/api/vehicles/{id}/odometer", {"odometer_km": 123456}),
    ("DELETE", "/api/maintenance/vehicles/{id}", None),
    ("PUT", "/api/maintenance/vehicles/{id}/workshop", {}),
    ("POST", "/api/maintenance/vehicles/{id}/records",
     {"description": "HACKED", "cost": 1}),
]


def run_attack(headers_b, headers_a, method, template, body, resource_id, list_path):
    before = find_item(headers_a, list_path, resource_id)
    assert before is not None, "setup problem: A cannot see its own resource"

    baseline = attack(headers_b, method,
                      template.format(id=NONEXISTENT_ID), body)
    real = attack(headers_b, method, template.format(id=resource_id), body)

    after = find_item(headers_a, list_path, resource_id)
    assert after is not None, f"{method} {template}: A's resource was DELETED by B"
    assert after == before, f"{method} {template}: A's resource was CHANGED by B"
    assert real.status_code == baseline.status_code, (
        f"{method} {template}: B got {real.status_code} for A's id but "
        f"{baseline.status_code} for a nonexistent id"
    )
    assert real.status_code < 500, f"{method} {template}: server error {real.status_code}"


@pytest.mark.parametrize("method,template,body", CLIENT_ATTACKS,
                         ids=[f"{m} {t}" for m, t, _ in CLIENT_ATTACKS])
def test_b_cannot_touch_a_client(headers_a, headers_b, a_client, method, template, body):
    run_attack(headers_b, headers_a, method, template,
               body, a_client, "/api/clients")


@pytest.mark.parametrize("method,template,body", VEHICLE_ATTACKS,
                         ids=[f"{m} {t}" for m, t, _ in VEHICLE_ATTACKS])
def test_b_cannot_touch_a_vehicle(headers_a, headers_b, a_vehicle, method, template, body):
    run_attack(headers_b, headers_a, method, template,
               body, a_vehicle, "/api/vehicles")


# Controls: prove the harness can see a real change, so "unchanged" is not vacuous.
def test_control_owner_can_edit_own_client(headers_a, a_client):
    response = attack(
        headers_a, "PUT", f"/api/clients/{a_client}", {"name": "QA-Renamed-By-Owner"})
    assert response.status_code == 200
    assert find_item(headers_a, "/api/clients",
                     a_client)["name"] == "QA-Renamed-By-Owner"


def test_control_owner_can_edit_own_vehicle(headers_a, a_vehicle):
    before = find_item(headers_a, "/api/vehicles", a_vehicle)
    response = attack(headers_a, "PUT",
                      f"/api/vehicles/{a_vehicle}", {"brand": "QA-Brand"})
    assert response.status_code == 200
    assert find_item(headers_a, "/api/vehicles", a_vehicle) != before
