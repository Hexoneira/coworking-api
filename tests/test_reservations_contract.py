import pyotp
from app.core.security import normalize_totp_secret
from uuid import uuid4


def auth_headers(client, codigo="U001", password="hash_maria_2025"):
    login = client.post("/api/auth/login", json={"codigo": codigo, "contrasena": password})
    data = login.json()["data"]
    if data.get("requires_2fa"):
        from app.db.session import SessionLocal
        from app.modules.auth.models import Usuario
        db = SessionLocal()
        try:
            user = db.query(Usuario).filter(Usuario.codigo == codigo).first()
            otp = pyotp.TOTP(normalize_totp_secret(user.totp_secret)).now()
        finally:
            db.close()
        verify = client.post("/api/auth/verify-2fa", json={"codigo": otp}, headers={"Authorization": f"Bearer {data['access_token']}"})
        token = verify.json()["data"]["access_token"]
    else:
        token = data["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_reservation_request_and_conflict(client):
    headers = auth_headers(client, "U002", "hash_carlos_2025")
    # unique slot to avoid collisions with prior runs
    day = 24 + (int(uuid4().hex[:2], 16) % 5)
    payload = {
        "espacio_id": "ESP01",
        "fecha_inicio": f"2031-11-{day:02d}T14:00:00Z",
        "fecha_fin": f"2031-11-{day:02d}T16:00:00Z",
        "motivo": "Reunión de equipo"
    }
    r = client.post("/api/reservation/request", json=payload, headers=headers)
    assert r.status_code == 201
    b = r.json()
    assert b["success"] is True
    assert b["data"]["estado"] == "PENDIENTE"
    assert b["data"]["espacio"]["id_espacio"] == "ESP01"

    conflict = client.post("/api/reservation/request", json=payload, headers=headers)
    assert conflict.status_code == 400
    cb = conflict.json()
    assert cb["success"] is False
    assert cb["error_code"] == "SCHEDULE_CONFLICT"
