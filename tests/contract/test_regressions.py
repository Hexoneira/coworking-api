from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://coworking:coworking@localhost:5432/coworking")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("SECURE_COOKIES", "false")

from app.main import app
from app.core.config import settings

FUTURE_BASE = datetime(2030, 1, 1, tzinfo=timezone.utc)


@pytest.fixture(scope="session")
def client() -> TestClient:
    return TestClient(app)


def _headers(csrf: str) -> dict:
    return {"X-CSRF-Token": csrf}


def _login(client: TestClient, doc: str = "U001") -> dict:
    resp = client.post("/api/v1/auth/login", json={"documentNumber": doc, "password": "password123"})
    assert resp.status_code == 200, resp.text
    data = resp.json()
    csrf = data["csrfToken"]
    cookies = resp.cookies
    return {"cookies": cookies, "csrf": csrf, "user_id": doc}


def _future_starts(days: int = 1) -> datetime:
    return FUTURE_BASE + timedelta(days=days)


def _future_ends(starts: datetime, hours: int = 2) -> datetime:
    return starts + timedelta(hours=hours)


def _make_reservation(client: TestClient, auth: dict, space_id: str = "ESP04", days_ahead: int = 10, reason: str = "Test") -> str:
    idem = f"idem-{uuid.uuid4().hex[:16]}"
    headers = {**_headers(auth["csrf"]), "Idempotency-Key": idem}
    starts = _future_starts(days_ahead)
    ends = _future_ends(starts)
    payload = {
        "spaceId": space_id,
        "startsAt": starts.isoformat(),
        "endsAt": ends.isoformat(),
        "attendeeCount": 2,
        "reason": reason
    }
    resp = client.post("/api/v1/reservations", json=payload, cookies=auth["cookies"], headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _make_invitation(client: TestClient, auth: dict) -> str:
    idem = f"idem-{uuid.uuid4().hex[:16]}"
    headers = {**_headers(auth["csrf"]), "Idempotency-Key": idem}
    unique_guest = f"X{uuid.uuid4().hex[:8].upper()}"
    unique_phone = f"300{uuid.uuid4().hex[:7].upper()}"[:10]
    payload = {
        "guest": {
            "documentNumber": unique_guest,
            "firstName": "Test",
            "lastName": "Guest",
            "email": "test@example.com",
            "phone": unique_phone
        },
        "spaceId": "ESP01",
        "purpose": "Visita de prueba automatizada",
        "validForMinutes": 120
    }
    resp = client.post("/api/v1/invitations", json=payload, cookies=auth["cookies"], headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()["invitation"]["id"]


def _make_loan(client: TestClient, auth: dict, object_id: str = "E004") -> str:
    idem = f"idem-{uuid.uuid4().hex[:16]}"
    headers = {**_headers(auth["csrf"]), "Idempotency-Key": idem}
    due = _future_starts(10).isoformat()
    payload = {"objectId": object_id, "dueAt": due}
    resp = client.post("/api/v1/loans", json=payload, cookies=auth["cookies"], headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


class TestSeedAndLogin:
    def test_login_member(self, client: TestClient):
        resp = client.post("/api/v1/auth/login", json={"documentNumber": "U001", "password": "password123"})
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["user"]["id"] == "U001"
        assert data["user"]["globalRole"] == "MEMBER"
        assert "csrfToken" in data
        assert settings.session_cookie_name in resp.cookies

    def test_login_admin(self, client: TestClient):
        resp = client.post("/api/v1/auth/login", json={"documentNumber": "U002", "password": "password123"})
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["user"]["globalRole"] == "GLOBAL_ADMIN"

    def test_login_fails_wrong_password(self, client: TestClient):
        resp = client.post("/api/v1/auth/login", json={"documentNumber": "U001", "password": "wrong"})
        assert resp.status_code == 401
        assert resp.json()["code"] == "INVALID_CREDENTIALS"


class TestUserCreatedAt:
    def test_session_includes_created_at(self, client: TestClient):
        auth = _login(client, "U001")
        resp = client.get("/api/v1/auth/session", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        created_at = data["user"]["createdAt"]
        assert created_at is not None
        dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        assert dt.tzinfo is not None

    def test_profile_includes_created_at(self, client: TestClient):
        auth = _login(client, "U001")
        resp = client.get("/api/v1/users/me", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        created_at = data["createdAt"]
        assert created_at is not None
        dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        assert dt.tzinfo is not None

    def test_admin_list_users_includes_created_at(self, client: TestClient):
        auth = _login(client, "U002")
        resp = client.get("/api/v1/users", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        for user in data["items"]:
            created_at = user.get("createdAt")
            if created_at is None:
                continue
            dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            assert dt.tzinfo is not None


class TestReservationReason:
    def test_create_reservation_with_reason(self, client: TestClient):
        auth = _login(client, "U001")
        res_id = _make_reservation(client, auth, space_id="ESP04", days_ahead=10, reason="Test reunion tecnica")
        assert res_id is not None

    def test_get_reservation_returns_reason(self, client: TestClient):
        auth = _login(client, "U001")
        reservation_id = _make_reservation(client, auth, space_id="ESP04", days_ahead=11, reason="Test reunion tecnica")
        resp = client.get(f"/api/v1/reservations/{reservation_id}", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["reason"] == "Test reunion tecnica"
        assert data["createdAt"] is not None

    def test_list_reservations_includes_reason(self, client: TestClient):
        auth = _login(client, "U001")
        _make_reservation(client, auth, space_id="ESP04", days_ahead=12, reason="Test list reason")
        resp = client.get("/api/v1/reservations", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        found = False
        for item in data["items"]:
            if item["reason"] == "Test list reason":
                assert item["createdAt"] is not None
                found = True
                break
        assert found


class TestInvitationPurposeValidUntil:
    def test_create_invitation_with_purpose(self, client: TestClient):
        auth = _login(client, "U002")
        invitation_id = _make_invitation(client, auth)
        assert invitation_id is not None

    def test_get_invitation_returns_purpose_and_valid_until(self, client: TestClient):
        auth = _login(client, "U002")
        invitation_id = _make_invitation(client, auth)
        resp = client.get(f"/api/v1/invitations/{invitation_id}", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["purpose"] == "Visita de prueba automatizada"
        assert data["validUntil"] is not None
        dt = datetime.fromisoformat(data["validUntil"].replace("Z", "+00:00"))
        assert dt.tzinfo is not None

    def test_list_invitations_includes_purpose(self, client: TestClient):
        auth = _login(client, "U002")
        _make_invitation(client, auth)
        resp = client.get("/api/v1/invitations", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        for item in data["items"]:
            if item["purpose"] == "Visita de prueba automatizada":
                assert item["validUntil"] is not None
                break


class TestMembershipStatusAndGroupRole:
    def test_list_memberships_status_mapping(self, client: TestClient):
        auth = _login(client, "U002")
        resp = client.get("/api/v1/groups/G-AZUL/memberships", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        for item in data["items"]:
            assert item["status"] in ("ACTIVE", "SUSPENDED", "ENDED")
            assert item["groupRole"] in ("MEMBER", "GROUP_ADMIN")
            if item["userId"] == "U008":
                continue
            assert item["fechaIngreso"] is not None

    def test_get_membership_status_mapping(self, client: TestClient):
        auth = _login(client, "U002")
        resp = client.get("/api/v1/groups/G-AZUL/memberships/U001", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["status"] in ("ACTIVE", "SUSPENDED", "ENDED")
        assert data["groupRole"] in ("MEMBER", "GROUP_ADMIN")
        assert data["fechaIngreso"] is not None

    def test_membership_history_uses_historical_role(self, client: TestClient):
        auth = _login(client, "U002")
        resp = client.get("/api/v1/groups/G-AZUL/memberships/U001/history", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert isinstance(data, list)
        for segment in data:
            assert segment["groupRole"] in ("MEMBER", "GROUP_ADMIN")
            assert segment["status"] in ("ACTIVE", "SUSPENDED", "ENDED")
            assert segment["fechaIngreso"] is not None


class TestCSRF:
    def test_login_no_csrf_required(self, client: TestClient):
        resp = client.post("/api/v1/auth/login", json={"documentNumber": "U001", "password": "password123"})
        assert resp.status_code == 200

    def test_session_csrf_stable_across_reads(self, client: TestClient):
        auth = _login(client, "U001")
        tokens = set()
        for _ in range(5):
            resp = client.get("/api/v1/auth/session", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
            assert resp.status_code == 200, resp.text
            tokens.add(resp.json()["csrfToken"])
        assert len(tokens) == 1

    def test_session_csrf_rotates_when_cookie_missing(self, client: TestClient):
        auth = _login(client, "U001")
        resp1 = client.get("/api/v1/auth/session", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
        csrf1 = resp1.json()["csrfToken"]
        session_only = {settings.session_cookie_name: auth["cookies"].get(settings.session_cookie_name)}
        fresh_client = TestClient(app)
        resp2 = fresh_client.get("/api/v1/auth/session", cookies=session_only)
        csrf2 = resp2.json()["csrfToken"]
        assert csrf1 != csrf2

    def test_logout_requires_csrf(self, client: TestClient):
        auth = _login(client, "U001")
        resp = client.post("/api/v1/auth/logout", cookies=auth["cookies"])
        assert resp.status_code == 403
        assert resp.json()["code"] == "CSRF_VALIDATION_FAILED"

    def test_change_password_requires_csrf(self, client: TestClient):
        auth = _login(client, "U001")
        resp = client.post("/api/v1/auth/change-password", json={"currentPassword": "password123", "newPassword": "newpassword123"}, cookies=auth["cookies"])
        assert resp.status_code == 403
        assert resp.json()["code"] == "CSRF_VALIDATION_FAILED"

    def test_create_reservation_requires_csrf(self, client: TestClient):
        auth = _login(client, "U001")
        idem = f"idem-{uuid.uuid4().hex[:16]}"
        headers = {"Idempotency-Key": idem}
        starts = _future_starts(1)
        ends = _future_ends(starts)
        payload = {"spaceId": "ESP01", "startsAt": starts.isoformat(), "endsAt": ends.isoformat(), "attendeeCount": 2, "reason": "Test"}
        resp = client.post("/api/v1/reservations", json=payload, cookies=auth["cookies"], headers=headers)
        assert resp.status_code == 403
        assert resp.json()["code"] == "CSRF_VALIDATION_FAILED"

    def test_create_loan_requires_csrf(self, client: TestClient):
        auth = _login(client, "U001")
        idem = f"idem-{uuid.uuid4().hex[:16]}"
        headers = {"Idempotency-Key": idem}
        due = _future_starts(3).isoformat()
        payload = {"objectId": "E001", "dueAt": due}
        resp = client.post("/api/v1/loans", json=payload, cookies=auth["cookies"], headers=headers)
        assert resp.status_code == 403
        assert resp.json()["code"] == "CSRF_VALIDATION_FAILED"

    def test_create_invitation_requires_csrf(self, client: TestClient):
        auth = _login(client, "U001")
        idem = f"idem-{uuid.uuid4().hex[:16]}"
        headers = {"Idempotency-Key": idem}
        payload = {"guest": {"documentNumber": "X999", "firstName": "Test", "lastName": "Guest", "email": "test@example.com", "phone": "3000000000"}, "spaceId": "ESP01", "purpose": "Test", "validForMinutes": 60}
        resp = client.post("/api/v1/invitations", json=payload, cookies=auth["cookies"], headers=headers)
        assert resp.status_code == 403
        assert resp.json()["code"] == "CSRF_VALIDATION_FAILED"

    def test_logout_works_with_valid_csrf_after_multiple_reads(self, client: TestClient):
        auth = _login(client, "U001")
        for _ in range(5):
            resp = client.get("/api/v1/auth/session", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
            assert resp.status_code == 200
        resp = client.post("/api/v1/auth/logout", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
        assert resp.status_code == 204
        resp = client.get("/api/v1/auth/session", cookies=auth["cookies"], headers=_headers(auth["csrf"]))
        assert resp.status_code == 401


class TestIdempotencyReplay:
    def test_reservation_idempotency_replay(self, client: TestClient):
        auth = _login(client, "U001")
        idem = f"idem-{uuid.uuid4().hex[:16]}"
        headers = {**_headers(auth["csrf"]), "Idempotency-Key": idem}
        starts = _future_starts(15)
        ends = _future_ends(starts)
        payload = {"spaceId": "ESP05", "startsAt": starts.isoformat(), "endsAt": ends.isoformat(), "attendeeCount": 2, "reason": "Idempotency test"}

        resp1 = client.post("/api/v1/reservations", json=payload, cookies=auth["cookies"], headers=headers)
        assert resp1.status_code == 201, resp1.text
        res_id = resp1.json()["id"]

        resp2 = client.post("/api/v1/reservations", json=payload, cookies=auth["cookies"], headers=headers)
        assert resp2.status_code == 201, resp2.text
        assert resp2.json()["id"] == res_id

    def test_reservation_idempotency_conflict_on_different_body(self, client: TestClient):
        auth = _login(client, "U001")
        idem = f"idem-{uuid.uuid4().hex[:16]}"
        headers = {**_headers(auth["csrf"]), "Idempotency-Key": idem}
        starts = _future_starts(20)
        ends = _future_ends(starts)
        payload1 = {"spaceId": "ESP05", "startsAt": starts.isoformat(), "endsAt": ends.isoformat(), "attendeeCount": 2, "reason": "First body"}

        resp1 = client.post("/api/v1/reservations", json=payload1, cookies=auth["cookies"], headers=headers)
        assert resp1.status_code == 201, resp1.text

        payload2 = {"spaceId": "ESP05", "startsAt": starts.isoformat(), "endsAt": ends.isoformat(), "attendeeCount": 3, "reason": "Different body"}
        resp2 = client.post("/api/v1/reservations", json=payload2, cookies=auth["cookies"], headers=headers)
        assert resp2.status_code == 409, resp2.text
        assert resp2.json()["code"] == "IDEMPOTENCY_KEY_REUSED"

    def test_loan_idempotency_replay(self, client: TestClient):
        auth = _login(client, "U003")
        idem = f"idem-{uuid.uuid4().hex[:16]}"
        headers = {**_headers(auth["csrf"]), "Idempotency-Key": idem}
        due = _future_starts(10).isoformat()
        payload = {"objectId": "E004", "dueAt": due}

        resp1 = client.post("/api/v1/loans", json=payload, cookies=auth["cookies"], headers=headers)
        assert resp1.status_code == 201, resp1.text
        loan_id = resp1.json()["id"]

        resp2 = client.post("/api/v1/loans", json=payload, cookies=auth["cookies"], headers=headers)
        assert resp2.status_code == 201, resp2.text
        assert resp2.json()["id"] == loan_id


class TestHealthEndpoints:
    def test_live(self, client: TestClient):
        resp = client.get("/health/live")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_ready(self, client: TestClient):
        resp = client.get("/health/ready")
        assert resp.status_code in (200, 503)
        if resp.status_code == 200:
            data = resp.json()
            assert data["status"] == "ok"
            assert data["checks"]["database"]["status"] == "up"
            assert data["checks"]["sessionStore"]["status"] == "up"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])