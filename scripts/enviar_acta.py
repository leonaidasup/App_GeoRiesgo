import json
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone

from app.integridad import hash_acta

BASE = "http://127.0.0.1:8000"
CORREO = "admin@gmail.com"
CLAVE = "1234567890"


def llamar(metodo, ruta, cuerpo=None, token=None):
    datos = json.dumps(cuerpo).encode("utf-8") if cuerpo is not None else None
    req = urllib.request.Request(BASE + ruta, data=datos, method=metodo)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


# 1. Login
estado, resp = llamar("POST", "/auth/login", {
    "correo": CORREO, "clave": CLAVE,
    "device_uid": "pruebas-001", "device_nombre": "Mi PC"})
print("LOGIN:", estado)
if estado != 200:
    print(resp)
    raise SystemExit(1)
token = resp["access_token"]

# 2. Armar el acta con su hash
acta_id = uuid.uuid4()
codigo = "EST-AD-0001"
lugar = "Vereda La Raya, La Estrella"
latitud, longitud, precision_m = 6.1578, -75.6431, 4.5
capturado_en = datetime.now(timezone.utc).replace(microsecond=0)
descripcion = "En esta posición se encontró un afloramiento con signos de deslizamiento."

cuerpo = {
    "codigo": codigo,
    "lugar": lugar,
    "latitud": latitud,
    "longitud": longitud,
    "precision_m": precision_m,
    "capturado_en": capturado_en.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "descripcion": descripcion,
    "fotos_esperadas": 1,
    "hash": hash_acta(acta_id, codigo, lugar, latitud, longitud,
                      precision_m, capturado_en, descripcion),
}

# 3. Enviar (PUT)
estado, resp = llamar("PUT", f"/actas/{acta_id}", cuerpo, token)
print(f"PUT /actas/{acta_id}:", estado)
print(json.dumps(resp, indent=2, ensure_ascii=False) if not isinstance(resp, str) else resp)

# 4. Reenviar lo mismo: debe dar 200 (idempotente)
estado2, _ = llamar("PUT", f"/actas/{acta_id}", cuerpo, token)
print("Reenvío del mismo PUT:", estado2, "(esperado: 200)")

# 5. Listar
estado3, lista = llamar("GET", "/actas", token=token)
print("GET /actas:", estado3, "-> cantidad:", len(lista) if isinstance(lista, list) else lista)