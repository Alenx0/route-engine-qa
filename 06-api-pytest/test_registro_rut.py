"""BUG-008 (SCRUM-21): el registro valida el largo del rut (maximo 20).

Solo contra el ambiente local. Cada ejecucion crea empresas de prueba con
nombre y correo de contacto distintos y una clave aleatoria que no se guarda.
"""
import random
import secrets
import uuid

import pytest
import requests

REGISTRO = "http://127.0.0.1:5000/api/auth/register"
MENSAJE = "El RUT no puede tener más de 20 caracteres"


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


def test_rut_de_exactamente_20_caracteres_se_acepta():
    rut = "".join(random.choices("0123456789", k=20))
    assert len(rut) == 20
    respuesta = registrar(rut)
    assert respuesta.status_code == 201, respuesta.text[:200]


@pytest.mark.parametrize("largo", [21, 25, 100, 1000])
def test_rut_de_mas_de_20_caracteres_responde_400(largo):
    respuesta = registrar("1" * largo)
    assert respuesta.status_code == 400, respuesta.text[:200]
    assert respuesta.json().get("error") == MENSAJE
