import pyotp
from app.core.security import normalize_totp_secret


def register_payload(codigo="20232020172"):
    return {
        "codigo": codigo,
        "nombres": "Juan Carlos",
        "apellidos": "Quintero Rubiano",
        "correo": f"{codigo}@example.com",
        "contrasena": "Hash@2024!",
        "grupo_id": "G-AZUL",
    }


def test_register_login_2fa_contract(client):
    r = client.post("/api/auth/register", json=register_payload())
    assert r.status_code in (201, 400)
    if r.status_code == 201:
        body = r.json()
        assert body["success"] is True
        assert body["message"] == "Usuario registrado exitosamente"
        assert body["data"]["id_rol"] == "MEMB"

    r2 = client.post("/api/auth/register", json=register_payload())
    assert r2.status_code == 400
    assert r2.json()["error_code"] == "USER_EXISTS"

    login = client.post("/api/auth/login", json={"codigo": "20232020172", "contrasena": "Hash@2024!"})
    assert login.status_code == 200
    lb = login.json()
    assert lb["success"] is True
    assert lb["data"]["requires_2fa"] is True
    pending = lb["data"]["access_token"]

    from app.db.session import SessionLocal
    from app.modules.auth.models import Usuario
    db = SessionLocal()
    try:
        user = db.query(Usuario).filter(Usuario.codigo == "20232020172").first()
        code = pyotp.TOTP(normalize_totp_secret(user.totp_secret)).now()
    finally:
        db.close()

    verify = client.post("/api/auth/verify-2fa", json={"codigo": code}, headers={"Authorization": f"Bearer {pending}"})
    assert verify.status_code == 200
    vb = verify.json()
    assert vb["success"] is True
    assert vb["data"]["user"]["codigo"] == "20232020172"
    assert "access_token" in vb["data"]
