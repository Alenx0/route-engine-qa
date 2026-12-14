"""
SCRUM-16: read-only sweep of GET routes that take a numeric id, as company B.

Company B (SETTINGS_QA_USER) is an empty throwaway company. For every GET route with an
<int:...> parameter, B asks for a range of ids and compares each answer with the answer
for an id that cannot exist (999999999). If B receives anything different for a real id,
B is seeing data that belongs to another company.

The list of routes is read from a LOCAL file (ROUTES_FILE, the output of `flask routes`)
and is never stored in this repository. Only GET requests are made.

    $env:ROUTES_FILE="$env:USERPROFILE\\Desktop\\routes.txt"
    $env:SETTINGS_QA_USER='admin@pruebasettings'
    $env:SETTINGS_QA_PASSWORD='...'      (single quotes in PowerShell)

    $env:B_OWN_EMPLOYEE_IDS='31,32,...'   (ids that belong to company B itself)
    $env:B_OWN_USER_IDS='70,99,...'

Optional: BASE_URL (default http://127.0.0.1:5000)
Needs the backend started with RATELIMIT_ENABLED=false.
"""
import os
import re

import pytest
import requests

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:5000").rstrip("/")
QA_USER = os.environ.get("SETTINGS_QA_USER")
QA_PASSWORD = os.environ.get("SETTINGS_QA_PASSWORD")
ROUTES_FILE = os.environ.get("ROUTES_FILE")
TIMEOUT = 15
NONEXISTENT_ID = 999999999
IDS_TO_TRY = list(range(1, 151))


def parse_ids(text):
    return {int(x) for x in (text or "").replace(" ", "").split(",") if x.isdigit()}


# Ids that really belong to company B (legitimate data, not a leak). Read from env vars.
OWN_EMPLOYEE_IDS = parse_ids(os.environ.get("B_OWN_EMPLOYEE_IDS"))
OWN_USER_IDS = parse_ids(os.environ.get("B_OWN_USER_IDS"))
LEAK_HINTS = ["traceback", "sqlalchemy", "psycopg", "werkzeug"]


def read_routes_file(path):
    raw = open(path, "rb").read()
    for encoding in ("utf-8-sig", "utf-16"):
        try:
            return raw.decode(encoding)
        except UnicodeError:
            continue
    return raw.decode("latin-1")


def routes_with_int_id():
    """GET routes under /api/ whose parameters are all <int:...>."""
    if not ROUTES_FILE or not os.path.exists(ROUTES_FILE):
        return []
    found = []
    for line in read_routes_file(ROUTES_FILE).splitlines():
        parts = line.split()
        if len(parts) < 3 or not parts[-1].startswith("/api/"):
            continue
        rule = parts[-1]
        methods = line[len(parts[0]):line.rfind(rule)]
        params = re.findall(r"<([^>]+)>", rule)
        if "GET" in methods and params and all(p.startswith("int:") for p in params):
            found.append(rule)
    return sorted(set(found))


ROUTES = routes_with_int_id()

pytestmark = pytest.mark.skipif(
    not (QA_USER and QA_PASSWORD and ROUTES),
    reason="SETTINGS_QA_* or ROUTES_FILE not set, or no routes found",
)


@pytest.fixture(scope="module")
def headers_b():
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": QA_USER, "password": QA_PASSWORD},
        timeout=TIMEOUT,
    )
    assert response.status_code == 200, f"login failed: {response.status_code}"
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def fill(rule, number):
    return re.sub(r"<int:[^>]+>", str(number), rule)


def normalized(response, number):
    text = re.sub(r"(?<!\d)" + str(number) + r"(?!\d)", "<ID>", response.text)
    return response.status_code, text


def same_as_baseline(response, number, baseline_response, baseline):
    """Identical raw answer, or identical once the id itself (as a whole number) is masked."""
    if (response.status_code, response.text) == (baseline_response.status_code, baseline_response.text):
        return True
    return normalized(response, number) == baseline


@pytest.mark.parametrize("rule", ROUTES)
def test_company_b_gets_nothing_for_real_ids(headers_b, rule):
    baseline_response = requests.get(
        BASE_URL + fill(rule, NONEXISTENT_ID), headers=headers_b, timeout=TIMEOUT
    )
    assert baseline_response.status_code < 500, f"baseline gave {baseline_response.status_code}"
    baseline = normalized(baseline_response, NONEXISTENT_ID)
    differences = []
    own_ids = OWN_USER_IDS if "<int:user_id>" in rule else OWN_EMPLOYEE_IDS
    for number in IDS_TO_TRY:
        if number in own_ids:
            continue
        response = requests.get(
            BASE_URL + fill(rule, number), headers=headers_b, timeout=TIMEOUT)
        if response.status_code >= 500:
            differences.append((number, response.status_code, "server error"))
        elif not same_as_baseline(response, number, baseline_response, baseline):
            differences.append((number, response.status_code,
                               "differs from nonexistent id"))
    assert not differences, f"{rule}: {differences[:5]}"
