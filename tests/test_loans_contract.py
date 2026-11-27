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


def test_loan_request_return_and_my_loans(client):
    headers = auth_headers(client, "U002", "hash_carlos_2025")

    r = client.post("/api/loan/request", json={"elemento_id": "E001", "motivo": "Uso personal"}, headers=headers)
    assert r.status_code == 201
    b = r.json()
    assert b["success"] is True
    assert b["data"]["estado"] == "ACTIVO"
    loan_id = b["data"]["id_prestamo"]

    my = client.get("/api/loan/my-loans", headers=headers)
    assert my.status_code == 200
    mb = my.json()["data"]
    assert mb["total"] >= 1
    assert any(x["id_prestamo"] == loan_id for x in mb["active_loans"])

    ret = client.post(f"/api/loan/{loan_id}/return", headers=headers)
    assert ret.status_code == 200
    rb = ret.json()["data"]
    assert rb["id_prestamo"] == loan_id
    assert rb["estado"] == "DEVUELTO"
