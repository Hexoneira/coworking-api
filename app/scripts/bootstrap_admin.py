from __future__ import annotations

import argparse
import asyncio
import os

from app.core.config import settings
from app.core.security import generate_temporary_password, hash_password
from app.db.connection import connect, execute, fetch_one
from app.repositories import groups_repo, users_repo
from app.services.sessions import set_password_change_required

SQL_ENSURE_ROLE = """
    INSERT INTO "Rol" (id_rol, nombre, descripcion)
    SELECT %(id)s, %(nombre)s, %(descripcion)s
    WHERE NOT EXISTS (SELECT 1 FROM "Rol" WHERE id_rol = %(id)s)
"""


def main() -> None:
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
    conn = connect()
    try:
        execute(conn, SQL_ENSURE_ROLE, {"id": "R01", "nombre": "Administrador", "descripcion": "Administra el sistema"})
        execute(conn, SQL_ENSURE_ROLE, {"id": "R06", "nombre": "Recepción", "descripcion": "Accesos, pases y ocupación"})
        if not groups_repo.get_group(conn, args.group_id):
            groups_repo.insert_group(conn, {
                "id_grupo": args.group_id,
                "nombre": "Administración",
                "descripcion": "Grupo bootstrap",
                "fecha_creacion": None,
                "estado_activo": True,
            })
        if users_repo.get_user(conn, args.document_number):
            print(f"User {args.document_number} already exists")
            conn.rollback()
            return
        users_repo.insert_user(conn, {
            "codigo": args.document_number,
            "contrasena": hash_password(temp_password),
            "nombres": args.first_name,
            "apellidos": args.last_name,
            "correo": args.email,
            "totp_secret": "BOOTSTRAP-NO-TOTP-SECRET",
            "estado_activo": True,
            "id_rol": "R01",
            "grupo_trabajo_id_grupo": args.group_id,
        })
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    asyncio.run(set_password_change_required(args.document_number))
    print("BOOTSTRAP_ADMIN_CREATED")
    print(f"documentNumber={args.document_number}")
    print(f"temporaryPassword={temp_password}")


if __name__ == "__main__":
    main()
