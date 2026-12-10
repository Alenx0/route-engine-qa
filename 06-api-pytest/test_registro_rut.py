"""BUG-008: el registro responde 500 cuando el rut supera los 20 caracteres.

Solo contra el ambiente local. Cada ejecucion crea empresas de prueba con
nombre y correo de contacto distintos y una clave aleatoria que no se guarda.
"""
import random
import secrets
import uuid

import pytest
import requests

REGISTRO = "http://127.0.0.1:5000/api/auth/register"


def registrar(rut):
    cuerpo = {
        "company_name": f"Prueba Rut {uuid.uuid4().hex[:6]}",
        "contact_email": f"qa.{uuid.uuid4().hex[:10]}@example.com",
        "password": "Aa1!" + secrets.token_hex(6),
        "rut": rut,
    }
    return requests.post(REGISTRO, json=cuerpo, timeout=30)


def rut_de_largo_valido():
    return f"{random.randint(10_000_000, 99_999_999)}-{random.choice('0123456789K')}"


def test_rut_de_largo_valido_se_acepta():
    respuesta = registrar(rut_de_largo_valido())
    assert respuesta.status_code == 201, respuesta.text[:200]


@pytest.mark.xfail(
    strict=True,
    reason="BUG-008: un rut de mas de 20 caracteres hace fallar el INSERT y responde 500",
)
def test_rut_de_mas_de_20_caracteres_debe_responder_400():
    respuesta = registrar("1" * 25)
    assert respuesta.status_code == 400
