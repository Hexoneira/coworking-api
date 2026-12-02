"""Pruebas de inyección SQL (requisito 10) — archivo aparte, no es parte del producto.

Parte A: demostración con psycopg crudo — la misma búsqueda hecha por concatenación
deja pasar `' OR '1'='1`; hecha con sentencia preparada lo trata como texto.

Parte B: la capa de datos del producto (app.repositories + app.db.connection) usa
siempre parámetros `%(placeholder)s` con prepare=True; los payloads de inyección
deben dar "no encontrado"/vacío y no dañar datos.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.db.connection import connect, fetch_all, fetch_one
from app.repositories.users_repo import SQL_GET_USER, get_user

PAYLOAD = "' OR '1'='1"


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture(scope="module")
def conn():
    c = connect()
    yield c
    c.close()


def test_demo_concatenada_vs_preparada(conn):
    # Mala: el texto del usuario se vuelve parte de la sentencia (concatenación)
    mala = 'SELECT codigo, nombres FROM "Usuario" WHERE codigo = \'' + PAYLOAD + "'"
    cur = conn.cursor()
    cur.execute(mala)
    filas_mala = cur.fetchall()

    # Buena: el texto viaja como dato (sentencia preparada con parámetro)
    buena = 'SELECT codigo, nombres FROM "Usuario" WHERE codigo = %(codigo)s'
    cur.execute(buena, {"codigo": PAYLOAD}, prepare=True)
    filas_buena = cur.fetchall()
    cur.close()

    assert len(filas_mala) > 0, "la concatenada debió devolver filas (demostración del ataque)"
    assert filas_buena == [], "la preparada debe tratar el payload como texto literal"


def test_capa_datos_producto_no_inyecta(conn):
    # El repo del producto usa placeholder + prepare: el payload es un código literal inexistente
    assert get_user(conn, PAYLOAD) is None
    assert get_user(conn, "x'; DROP TABLE \"Usuario\"; --") is None
    # La tabla sigue viva y con sus filas después de los intentos
    filas = fetch_all(conn, 'SELECT COUNT(*) AS n FROM "Usuario"', {})
    assert filas[0]["n"] >= 8


def test_login_bypass_http_falla(client: TestClient):
    resp = client.post(
        "/api/v1/auth/login",
        json={"documentNumber": PAYLOAD, "password": "cualquiera123"},
    )
    assert resp.status_code == 401
    assert resp.json()["code"] == "INVALID_CREDENTIALS"


def test_busqueda_usuarios_con_payload_vacia(client: TestClient):
    login = client.post("/api/v1/auth/login", json={"documentNumber": "U002", "password": "password123"})
    assert login.status_code == 200
    cookies = login.cookies
    resp = client.get(
        "/api/v1/users",
        params={"query": PAYLOAD, "page": 1, "pageSize": 100},
        cookies=cookies,
    )
    assert resp.status_code == 200
    assert resp.json()["totalItems"] == 0
