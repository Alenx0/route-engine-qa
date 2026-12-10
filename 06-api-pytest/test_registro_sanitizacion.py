"""Retest de BUG-007 (SCRUM-20) y regresion de la limpieza de texto.

POST /api/auth/register con nombres de empresa con caracteres especiales.
Solo contra el ambiente local. Cada ejecucion crea empresas de prueba con
un correo de contacto distinto y una clave aleatoria que no se guarda.
"""
import secrets
import uuid

import pytest
import requests

REGISTRO = "http://127.0.0.1:5000/api/auth/register"


def registrar(nombre):
    cuerpo = {
        "company_name": nombre,
        "contact_email": f"qa.{uuid.uuid4().hex[:10]}@example.com",
        "password": "Aa1!" + secrets.token_hex(6),
    }
    return requests.post(REGISTRO, json=cuerpo, timeout=30)


# (id, nombre enviado, empresa esperada, el usuario debe terminar en)
CASOS_AMPERSAND = [
    ("A&B", "Transportes A&B", "Transportes A&B", "@transportesab"),
    ("con espacios", "Fletes & Hijos", "Fletes & Hijos", "@fleteshijos"),
    ("Tom y Jerry", "Tom & Jerry", "Tom & Jerry", "@tomjerry"),
]


@pytest.mark.parametrize(
    "nombre,empresa,sufijo_usuario",
    [(n, e, s) for _, n, e, s in CASOS_AMPERSAND],
    ids=[i for i, _, _, _ in CASOS_AMPERSAND],
)
def test_nombre_con_ampersand_se_guarda_tal_como_se_escribio(nombre, empresa, sufijo_usuario):
    r = registrar(nombre)
    assert r.status_code == 201, r.text[:200]
    cuerpo = r.json()
    assert cuerpo["company"] == empresa
    assert "&Amp;" not in cuerpo["company"] and "&amp;" not in cuerpo["company"]
    assert cuerpo["username"].startswith("admin")
    assert cuerpo["username"].endswith(sufijo_usuario), cuerpo["username"]


def test_menor_que_no_se_guarda_escapado():
    r = registrar("5 < 6 Fletes")
    assert r.status_code == 201, r.text[:200]
    assert r.json()["company"] == "5 < 6 Fletes"


# Regresion: las etiquetas HTML siguen eliminandose del nombre.
ETIQUETAS = [
    ("img con onerror", "<img src=x onerror=window.__xss=1> QA"),
    ("script", "<script>alert(1)</script> Fletes"),
    ("etiqueta que se reconstruye",
     "<scr<script>ipt>alert(1)</scr</script>ipt> Fletes"),
    ("svg con onload", "<svg onload=window.__xss=1> Fletes"),
]


@pytest.mark.parametrize(
    "nombre", [n for _, n in ETIQUETAS], ids=[i for i, _ in ETIQUETAS]
)
def test_etiquetas_html_siguen_eliminadas_del_nombre(nombre):
    r = registrar(nombre)
    assert r.status_code == 201, r.text[:200]
    empresa = r.json()["company"].lower()
    for peligroso in ("<script", "<img", "<svg", "onerror", "onload="):
        assert peligroso not in empresa, f"quedo '{peligroso}' en: {empresa}"
