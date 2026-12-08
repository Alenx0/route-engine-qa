import os
import statistics
import time

import requests

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:5000")
LOGIN = f"{BASE_URL}/api/auth/login"
N = 30
UMBRAL_MS = 30

CASOS = {
    "A inexistente, clave corta": ("qa.no.existe@ejemplo.cl", "ClaveMala123"),
    "B existente, clave incorrecta": ("admin@alenxo", "ClaveMala123"),
    "C existente, clave de 100 bytes": ("admin@alenxo", "a" * 100),
    "D inexistente, clave de 100 bytes": ("qa.no.existe@ejemplo.cl", "a" * 100),
}


def medir(email, clave):
    inicio = time.perf_counter()
    r = requests.post(LOGIN, json={"email": email, "password": clave}, timeout=30)
    return r.status_code, (time.perf_counter() - inicio) * 1000


tiempos = {nombre: [] for nombre in CASOS}
estados = {nombre: set() for nombre in CASOS}

for _ in range(3):  # calentamiento, no se cuenta
    for email, clave in CASOS.values():
        medir(email, clave)

for _ in range(N):
    for nombre, (email, clave) in CASOS.items():
        estado, ms = medir(email, clave)
        tiempos[nombre].append(ms)
        estados[nombre].add(estado)

print(f"\n{N} intentos por caso\n")
medianas = {}
for nombre, valores in tiempos.items():
    medianas[nombre] = statistics.median(valores)
    print(f"{nombre}: mediana {medianas[nombre]:.0f} ms, min {min(valores):.0f}, "
          f"max {max(valores):.0f}, estados {sorted(estados[nombre])}")

base = medianas["B existente, clave incorrecta"]
print()
for nombre, mediana in medianas.items():
    if nombre.startswith("B"):
        continue
    diff = abs(mediana - base)
    veredicto = "OK" if diff < UMBRAL_MS else "FUERA DEL CRITERIO"
    print(f"{nombre} contra B: diferencia {diff:.0f} ms -> {veredicto}")