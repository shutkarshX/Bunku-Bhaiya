import json
from pathlib import Path

from api.app import app
from core.schemas.errors import BadCredentials, PortalDown
from core.schemas.session import PortalSession
from fastapi.testclient import TestClient

client = TestClient(app)
FIXTURE_PATH = Path(__file__).parent / "fixtures" / "attendance_sample.json"


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200, resp.text
    assert resp.json() == {"status": "ok"}


def test_auth_login_success(monkeypatch):
    monkeypatch.setattr(
        "api.routes_auth.login",
        lambda _creds: PortalSession(cookies={"JSESSIONID": "abc"}),
    )
    resp = client.post(
        "/auth/login",
        json={"username": "2300001", "password": "secret", "mode": "v2"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["mode"] == "v2"
    assert data["session"]["cookies"]["JSESSIONID"] == "abc"


def test_auth_login_bad_credentials_returns_401(monkeypatch):
    def _fail(_creds):
        raise BadCredentials("Invalid login")

    monkeypatch.setattr("api.routes_auth.login", _fail)
    resp = client.post(
        "/auth/login",
        json={"username": "2300001", "password": "wrong"},
    )
    assert resp.status_code == 401


def test_attendance_summary_portal_down_returns_502(monkeypatch):
    def _down(_client):
        raise PortalDown("Portal unreachable")

    monkeypatch.setattr("api.routes_attendance.fetch_terms", _down)
    resp = client.post(
        "/attendance/summary",
        json={"session": {"cookies": {"JSESSIONID": "abc"}}},
    )
    assert resp.status_code == 502


def test_attendance_summary_success(monkeypatch):
    sample_attendance = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    monkeypatch.setattr(
        "api.routes_attendance.fetch_terms",
        lambda _client: [
            {
                "semesterId": 3,
                "terms2Name": "SEM-III",
                "terms2Status": True,
                "batchsemesterCapacity": "60",
                "subejctwiseBatchIds": "1,2",
                "subjectwiseStudentIds": "10,20",
                "subjectStudentAndBatchIds": "10_1,20_2",
                "teachingStartDate": "Jul 01, 2026",
                "teachingEndDate": "Dec 15, 2026",
            }
        ],
    )
    monkeypatch.setattr(
        "api.routes_attendance.fetch_attendance",
        lambda _client, **_kw: sample_attendance,
    )
    resp = client.post(
        "/attendance/summary",
        json={"session": {"cookies": {"JSESSIONID": "abc"}}},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["totals"]["attended"] == 560
    assert data["totals"]["held"] == 705
    assert data["effective_percentage"] == 79.43
    assert data["can_bunk"] == 41
    assert data["must_attend"] == 0
