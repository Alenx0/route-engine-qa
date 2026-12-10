"""Pruebas de inyeccion SQL sobre POST /api/auth/login (SCRUM-10).

Casos CP-LOGIN-020 a CP-LOGIN-027. Todos esperan 401 con el mensaje generico,
sin errores internos de base de datos y sin demoras anormales.
Solo se usa contra el ambiente local. No se envia ninguna sentencia que
borre o modifique datos.
"""
import time

import pytest
import requests

LOGIN = "http://127.0.0.1:5000/api/auth/login"
USUARIO_EXISTENTE = "admin@alenxo"
USUARIO_INEXISTENTE = "qa.no.existe@ejemplo.cl"
CLAVE_CUALQUIERA = "ClaveMala123"

# Texto que no debe aparecer nunca en una respuesta: delata errores internos.
PISTAS_DE_ERROR_INTERNO = [
    "sql", "syntax", "psycopg", "postgres", "sqlalchemy",
    "traceback", "operationalerror", "programmingerror",
]

CASOS = [
    ("CP-LOGIN-020", "' OR '1'='1", CLAVE_CUALQUIERA),
    ("CP-LOGIN-021", "admin' --", CLAVE_CUALQUIERA),
    ("CP-LOGIN-022", "' OR 1=1 --", CLAVE_CUALQUIERA),
    ("CP-LOGIN-023", '" OR ""="', CLAVE_CUALQUIERA),
    ("CP-LOGIN-024", "' UNION SELECT NULL--", CLAVE_CUALQUIERA),
    ("CP-LOGIN-025", "x'; SELECT pg_sleep(3);--", CLAVE_CUALQUIERA),
    ("CP-LOGIN-026", USUARIO_EXISTENTE, "' OR '1'='1"),
    ("CP-LOGIN-027", USUARIO_INEXISTENTE, "' OR '1'='1' --"),
]


@pytest.mark.parametrize(
    "email,clave",
    [(email, clave) for _, email, clave in CASOS],
    ids=[caso_id for caso_id, _, _ in CASOS],
)
def test_inyeccion_sql_en_login_responde_401_generico(email, clave):
    inicio = time.perf_counter()
    respuesta = requests.post(
        LOGIN, json={"email": email, "password": clave}, timeout=30
    )
    duracion = time.perf_counter() - inicio

    assert respuesta.status_code == 401, (
        f"esperaba 401 y respondio {respuesta.status_code}: {respuesta.text[:200]}"
    )
    assert respuesta.json().get("error") == "Credenciales inválidas"

    texto = respuesta.text.lower()
    for pista in PISTAS_DE_ERROR_INTERNO:
        assert pista not in texto, f"la respuesta contiene '{pista}'"

    # Un login normal tarda ~0,3 s por bcrypt; 3 s o mas indicaria que
    # la inyeccion de pg_sleep se ejecuto.
    assert duracion < 2.0, f"respuesta demasiado lenta: {duracion:.2f} s"
