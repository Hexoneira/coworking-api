import pyotp
from app.core.security import normalize_totp_secret


def auth_headers(client, codigo="U001", password="hash_maria_2025"):
    login = client.post("/api/auth/login", json={"codigo": codigo, "contrasena": password})
    assert login.status_code == 200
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
        assert verify.status_code == 200
        token = verify.json()["data"]["access_token"]
    else:
        token = data["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_profile_access_card_membership(client):
    headers = auth_headers(client)

    profile = client.get("/api/users/U001/profile", headers=headers)
    assert profile.status_code == 200
    b = profile.json()
    assert b["success"] is True
    assert b["data"]["codigo"] == "U001"
    assert b["data"]["rol"]["id_rol"] in {"MEMB", "R02"}
    assert "grupo_trabajo" in b["data"]

    card = client.get("/api/users/U001/access-card", headers=headers)
    assert card.status_code == 200
    c = card.json()["data"]
    assert c["codigo"] == "U001"
    assert c["qr_payload"].startswith("COWORKING|U001|")
    assert "valid_until" in c

    mem = client.get("/api/users/me/membership", headers=headers)
    assert mem.status_code == 200
    m = mem.json()["data"]
    assert m["codigo_usuario"] == "U001"
    assert m["grupo"] == "G-AZUL"
    assert m["rol_actual"] in {"MEMB", "R02"}
