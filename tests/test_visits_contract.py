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


def test_visit_create_contract(client):
    headers = auth_headers(client, "U002", "hash_carlos_2025")
    suffix = uuid4().hex[:6]
    payload = {
        "nombre": "Pedro",
        "apellido": "Gonzalez",
        "email": f"pedro+{suffix}@gmail.com",
        "telefono": f"3{suffix[:9].ljust(9,'0')}",
        "motivo": "Visita técnica"
    }
    r = client.post("/api/visit/room", json=payload, headers=headers)
    assert r.status_code == 201
    b = r.json()
    assert b["success"] is True
    assert b["message"] == "Invitación generada exitosamente"
    d = b["data"]
    assert "id_visita" in d
    assert d["codigo_acceso"].startswith("VIS-")
    assert d["qr_payload"].startswith("COWORKING_VIS|")
    assert "fecha_caducidad" in d
