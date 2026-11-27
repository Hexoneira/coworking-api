import pyotp
from app.core.security import normalize_totp_secret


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


def test_incident_create_contract(client):
    headers = auth_headers(client, "U002", "hash_carlos_2025")
    payload = {
        "tipo_falta_id": "TF01",
        "descripcion": "No devolví el autor al devolver",
        "objeto_relacionado": {"tipo": "prestamo", "id": "P001"}
    }
    r = client.post("/api/incident/create", json=payload, headers=headers)
    assert r.status_code == 201
    b = r.json()
    assert b["success"] is True
    assert b["message"] == "Incidente registrado"
    d = b["data"]
    assert "id_multa" in d
    assert d["estado"] == "ABIERTE"
    assert "punto_cantidad" in d
