from __future__ import annotations

import argparse
import asyncio
import os

from sqlalchemy import select

from app.core.config import settings
from app.core.security import generate_temporary_password, hash_password
from app.db.session import SessionLocal
from app.models.tables import GrupoTrabajo, Rol, Usuario
from app.services.sessions import set_password_change_required


def ensure_role(db, role_id: str, name: str, description: str) -> None:
    if db.get(Rol, role_id):
        return
    db.add(Rol(id_rol=role_id, nombre=name, descripcion=description))


async def main() -> None:
    parser = argparse.ArgumentParser(description="Bootstrap initial global admin")
    parser.add_argument("--document-number", default=os.getenv("BOOTSTRAP_ADMIN_DOCUMENT_NUMBER", ""))
    parser.add_argument("--email", default=os.getenv("BOOTSTRAP_ADMIN_EMAIL", ""))
    parser.add_argument("--first-name", default=os.getenv("BOOTSTRAP_ADMIN_FIRST_NAME", "Admin"))
    parser.add_argument("--last-name", default=os.getenv("BOOTSTRAP_ADMIN_LAST_NAME", "Global"))
    parser.add_argument("--group-id", default=os.getenv("BOOTSTRAP_ADMIN_GROUP_ID", "G-ADMIN"))
    args = parser.parse_args()

    if not args.document_number or not args.email:
        raise SystemExit("BOOTSTRAP_ADMIN_DOCUMENT_NUMBER and BOOTSTRAP_ADMIN_EMAIL are required")

    temp_password = generate_temporary_password()
    with SessionLocal() as db:
        ensure_role(db, "R01", "Administrador", "Administra el sistema")
        ensure_role(db, "R06", "Recepción", "Accesos, pases y ocupación")
        group = db.get(GrupoTrabajo, args.group_id)
        if not group:
            db.add(GrupoTrabajo(id_grupo=args.group_id, nombre="Administración", descripcion="Grupo bootstrap", estado_activo=True))
            db.flush()
        existing = db.get(Usuario, args.document_number)
        if existing:
            print(f"User {args.document_number} already exists")
            return
        user = Usuario(
            codigo=args.document_number,
            contrasena=hash_password(temp_password),
            nombres=args.first_name,
            apellidos=args.last_name,
            correo=args.email,
            totp_secret="BOOTSTRAP-NO-TOTP-SECRET",
            estado_activo=True,
            id_rol="R01",
            grupo_trabajo_id_grupo=args.group_id,
        )
        db.add(user)
        db.commit()
    await set_password_change_required(args.document_number)
    print("BOOTSTRAP_ADMIN_CREATED")
    print(f"documentNumber={args.document_number}")
    print(f"temporaryPassword={temp_password}")


if __name__ == "__main__":
    asyncio.run(main())
