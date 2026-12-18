"""
SCRUM-14: only a Super Admin may use /api/superadmin/*.

Every route is called with an id that does not exist and an empty body, so nothing real can be
changed or sent even if a check were missing: the permission check runs before any lookup, so the
expected answers are exact and any other answer shows a missing check.

  1. No token                      -> 401
  2. Company admin (ADMIN) token   -> 403 "Acceso restringido a Super Admin"
  3. ADMIN token whose role claim was edited to SUPER_ADMIN (signature kept) -> 401

No Super Admin account is used, so there is no positive control: a 403 here is not proof that a
real Super Admin would get in.

Needs a verified ADMIN test account (single quotes in PowerShell):
    $env:SETTINGS_QA_USER='admin@pruebasettings'
    $env:SETTINGS_QA_PASSWORD='...'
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
MISSING = 999999999

EXPECTED_NO_TOKEN = (401,)
EXPECTED_FORBIDDEN = (403,)
EXPECTED_FORGED = (401,)

ROUTES = [
    ("GET", "/api/superadmin/companies"),
    ("GET", f"/api/superadmin/companies/{MISSING}/users"),
    ("PUT", f"/api/superadmin/companies/{MISSING}/users/{MISSING}/toggle"),
    ("PUT", f"/api/superadmin/companies/{MISSING}/plan"),
    ("PUT", f"/api/superadmin/companies/{MISSING}/seats"),
    ("PUT", f"/api/superadmin/companies/{MISSING}/toggle"),
    ("PUT", f"/api/superadmin/companies/{MISSING}/extend-trial"),
    ("POST", f"/api/superadmin/companies/{MISSING}/impersonate"),
    ("GET", "/api/superadmin/audit-logs"),
    ("POST", "/api/superadmin/broadcast"),
    ("GET", "/api/superadmin/growth"),
    ("GET", "/api/superadmin/top-companies"),
    ("GET", "/api/superadmin/metrics"),
]
IDS = [f"{m} {p.replace(str(MISSING), '<id>')}" for m, p in ROUTES]

pytestmark = pytest.mark.skipif(
    not (QA_USER and QA_PASSWORD),
    reason="SETTINGS_QA_USER / SETTINGS_QA_PASSWORD not set",
)


def b64url_decode(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def b64url_encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


@pytest.fixture(scope="module")
def admin_token():
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": QA_USER, "password": QA_PASSWORD},
        timeout=TIMEOUT,
    )
    assert response.status_code == 200, f"login failed: {response.status_code}"
    return response.json()["access_token"]


def call(method, path, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return requests.request(method, BASE_URL + path, json={}, headers=headers, timeout=TIMEOUT)


@pytest.mark.parametrize("method,path", ROUTES, ids=IDS)
def test_no_token_is_rejected(method, path):
    response = call(method, path)
    assert response.status_code in EXPECTED_NO_TOKEN, f"got {response.status_code}"


@pytest.mark.parametrize("method,path", ROUTES, ids=IDS)
def test_company_admin_is_forbidden(admin_token, method, path):
    response = call(method, path, admin_token)
    assert response.status_code in EXPECTED_FORBIDDEN, f"got {response.status_code}"
    assert "super admin" in response.text.lower(
    ), "403 does not come from the Super Admin check"


@pytest.mark.parametrize("method,path", ROUTES, ids=IDS)
def test_role_claim_edited_to_super_admin_is_rejected(admin_token, method, path):
    header, payload, signature = admin_token.split(".")
    claims = json.loads(b64url_decode(payload))
    claims["role"] = "SUPER_ADMIN"
    forged = f"{header}.{b64url_encode(json.dumps(claims, separators=(',', ':')).encode())}.{signature}"
    response = call(method, path, forged)
    assert response.status_code in EXPECTED_FORGED, f"got {response.status_code}"
