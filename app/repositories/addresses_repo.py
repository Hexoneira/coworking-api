from __future__ import annotations

from app.db.connection import execute, fetch_all, fetch_one

SQL_TIPOS_LINEA1 = 'SELECT id_tipo_linea1 AS id, codigo, descripcion FROM "TipoLinea1" ORDER BY codigo'
SQL_COMPLEMENTOS = 'SELECT id_complemento AS id, codigo, descripcion FROM "Complemento" ORDER BY codigo'
SQL_TIPOS_COMPLEMENTO = 'SELECT id_tipo_complemento AS id, codigo, descripcion FROM "TipoComplementoLinea2" ORDER BY codigo'

SQL_ADDRESS = """
    SELECT d.id_direccion, d.ciudad, d.departamento,
           p.numero1, p.numero2, p.numero3,
           p.id_tipo_linea1, tl.codigo AS tipo_linea1_codigo,
           p.id_complemento1, c1.codigo AS complemento1_codigo,
           p.id_complemento2, c2.codigo AS complemento2_codigo,
           p.id_complemento3, c3.codigo AS complemento3_codigo
    FROM "Direccion" d
    JOIN "DireccionPrincipal" p ON p.id_direccion = d.id_direccion
    JOIN "TipoLinea1" tl ON tl.id_tipo_linea1 = p.id_tipo_linea1
    LEFT JOIN "Complemento" c1 ON c1.id_complemento = p.id_complemento1
    LEFT JOIN "Complemento" c2 ON c2.id_complemento = p.id_complemento2
    LEFT JOIN "Complemento" c3 ON c3.id_complemento = p.id_complemento3
    WHERE d.id_direccion = %(id)s
"""

SQL_EXTRAS = """
    SELECT dc.id_direccion, dc.orden, dc.id_tipo_complemento, tc.codigo AS tipo_codigo, dc.texto
    FROM "DireccionComplementaria" dc
    JOIN "TipoComplementoLinea2" tc ON tc.id_tipo_complemento = dc.id_tipo_complemento
    WHERE dc.id_direccion = %(id)s
    ORDER BY dc.orden
"""

SQL_ALL_ADDRESSES = SQL_ADDRESS.replace("WHERE d.id_direccion = %(id)s", "")
SQL_ALL_EXTRAS = SQL_EXTRAS.replace("WHERE dc.id_direccion = %(id)s", "")

SQL_INSERT_DIRECCION = 'INSERT INTO "Direccion" (id_direccion, ciudad, departamento) VALUES (%(id)s, %(ciudad)s, %(departamento)s)'
SQL_INSERT_PRINCIPAL = """
    INSERT INTO "DireccionPrincipal" (id_direccion, numero1, numero2, numero3, id_tipo_linea1, id_complemento1, id_complemento2, id_complemento3)
    VALUES (%(id)s, %(numero1)s, %(numero2)s, %(numero3)s, %(tipo_linea1)s, %(complemento1)s, %(complemento2)s, %(complemento3)s)
"""
SQL_UPDATE_DIRECCION = 'UPDATE "Direccion" SET ciudad = %(ciudad)s, departamento = %(departamento)s WHERE id_direccion = %(id)s'
SQL_UPDATE_PRINCIPAL = """
    UPDATE "DireccionPrincipal" SET numero1 = %(numero1)s, numero2 = %(numero2)s, numero3 = %(numero3)s,
        id_tipo_linea1 = %(tipo_linea1)s, id_complemento1 = %(complemento1)s, id_complemento2 = %(complemento2)s, id_complemento3 = %(complemento3)s
    WHERE id_direccion = %(id)s
"""
SQL_DELETE_EXTRAS = 'DELETE FROM "DireccionComplementaria" WHERE id_direccion = %(id)s'
SQL_INSERT_EXTRA = """
    INSERT INTO "DireccionComplementaria" (id_complemento, id_direccion, orden, id_tipo_complemento, texto)
    VALUES (%(id)s, %(direccion)s, %(orden)s, %(tipo)s, %(texto)s)
"""


def list_tipos_linea1(conn):
    return fetch_all(conn, SQL_TIPOS_LINEA1)


def list_complementos(conn):
    return fetch_all(conn, SQL_COMPLEMENTOS)


def list_tipos_complemento(conn):
    return fetch_all(conn, SQL_TIPOS_COMPLEMENTO)


def _row_to_address(row, extras):
    from app.schemas.address import Address, AddressExtra
    return Address(
        id=row["id_direccion"],
        ciudad=row["ciudad"],
        departamento=row["departamento"],
        tipoLinea1Id=row["id_tipo_linea1"],
        tipoLinea1Codigo=row["tipo_linea1_codigo"],
        numero1=row["numero1"],
        complemento1Id=row["id_complemento1"],
        complemento1Codigo=row["complemento1_codigo"],
        numero2=row["numero2"],
        complemento2Id=row["id_complemento2"],
        complemento2Codigo=row["complemento2_codigo"],
        numero3=row["numero3"],
        complemento3Id=row["id_complemento3"],
        complemento3Codigo=row["complemento3_codigo"],
        extras=[
            AddressExtra(orden=e["orden"], tipoComplementoId=e["id_tipo_complemento"], tipoCodigo=e["tipo_codigo"], texto=e["texto"])
            for e in extras
        ],
    )


def get_address(conn, address_id):
    row = fetch_one(conn, SQL_ADDRESS, {"id": address_id})
    if not row:
        return None
    extras = fetch_all(conn, SQL_EXTRAS, {"id": address_id})
    return _row_to_address(row, extras)


def list_addresses_map(conn):
    rows = fetch_all(conn, SQL_ALL_ADDRESSES)
    all_extras = fetch_all(conn, SQL_ALL_EXTRAS)
    by_dir = {}
    for e in all_extras:
        by_dir.setdefault(e["id_direccion"], []).append(e)
    return {r["id_direccion"]: _row_to_address(r, by_dir.get(r["id_direccion"], [])) for r in rows}


def insert_address(conn, address_id, data):
    execute(conn, SQL_INSERT_PRINCIPAL, {
        "id": address_id,
        "numero1": data.get("numero1"),
        "numero2": data.get("numero2"),
        "numero3": data.get("numero3"),
        "tipo_linea1": data["tipoLinea1Id"],
        "complemento1": data.get("complemento1Id"),
        "complemento2": data.get("complemento2Id"),
        "complemento3": data.get("complemento3Id"),
    })
    execute(conn, SQL_INSERT_DIRECCION, {"id": address_id, "ciudad": data["ciudad"], "departamento": data["departamento"]})
    for index, extra in enumerate(data.get("extras", []), start=1):
        execute(conn, SQL_INSERT_EXTRA, {
            "id": f"{address_id}-X{index}",
            "direccion": address_id,
            "orden": index,
            "tipo": extra["tipoComplementoId"],
            "texto": extra["texto"],
        })
    return get_address(conn, address_id)


def update_address(conn, address_id, data):
    execute(conn, SQL_UPDATE_DIRECCION, {"id": address_id, "ciudad": data["ciudad"], "departamento": data["departamento"]})
    execute(conn, SQL_UPDATE_PRINCIPAL, {
        "id": address_id,
        "numero1": data.get("numero1"),
        "numero2": data.get("numero2"),
        "numero3": data.get("numero3"),
        "tipo_linea1": data["tipoLinea1Id"],
        "complemento1": data.get("complemento1Id"),
        "complemento2": data.get("complemento2Id"),
        "complemento3": data.get("complemento3Id"),
    })
    execute(conn, SQL_DELETE_EXTRAS, {"id": address_id})
    for index, extra in enumerate(data.get("extras", []), start=1):
        execute(conn, SQL_INSERT_EXTRA, {
            "id": f"{address_id}-X{index}",
            "direccion": address_id,
            "orden": index,
            "tipo": extra["tipoComplementoId"],
            "texto": extra["texto"],
        })
    return get_address(conn, address_id)
