import base64
import hashlib
import json
import sys
import urllib.error
import urllib.request
import uuid

BASE = "http://127.0.0.1:8000"
CORREO = "admin@gmail.com"
CLAVE = "1234567890"

if len(sys.argv) < 2:
    sys.exit("Uso: python -m scripts.enviar_foto <acta_id> [ruta_de_imagen]")
ACTA_ID = sys.argv[1]
RUTA = sys.argv[2] if len(sys.argv) > 2 else None

# Imagen mínima de 1x1 píxel, por si no indicas una foto
PNG_MINIMO = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")


def llamar(metodo, ruta, cuerpo=None, cabeceras=None, token=None, crudo=False):
    req = urllib.request.Request(BASE + ruta, data=cuerpo, method=metodo)
    for k, v in (cabeceras or {}).items():
        req.add_header(k, v)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req) as r:
            datos = r.read()
            return r.status, (datos if crudo else json.loads(datos or b"null"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


def multipart(campos, nombre_archivo, contenido, mime):
    limite = uuid.uuid4().hex
    partes = []
    for k, v in campos.items():
        partes.append(
            f'--{limite}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    partes.append(
        (f'--{limite}\r\nContent-Disposition: form-data; name="archivo"; '
         f'filename="{nombre_archivo}"\r\nContent-Type: {mime}\r\n\r\n').encode()
        + contenido + b"\r\n")
    partes.append(f"--{limite}--\r\n".encode())
    return b"".join(partes), f"multipart/form-data; boundary={limite}"


# 1. Login
cuerpo = json.dumps({"correo": CORREO, "clave": CLAVE,
                     "device_uid": "pruebas-001", "device_nombre": "Mi PC"}).encode()
estado, resp = llamar("POST", "/auth/login", cuerpo,
                      {"Content-Type": "application/json"})
print("LOGIN:", estado)
if estado != 200:
    sys.exit(resp)
token = resp["access_token"]

# 2. Preparar la imagen
if RUTA:
    contenido = open(RUTA, "rb").read()
    nombre = RUTA.replace("\\", "/").split("/")[-1]
    ext = nombre.lower().rsplit(".", 1)[-1]
    mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png",
            "webp": "image/webp"}.get(ext, "application/octet-stream")
else:
    contenido, nombre, mime = PNG_MINIMO, "prueba.png", "image/png"

foto_id = uuid.uuid4()
sha = hashlib.sha256(contenido).hexdigest()
campos = {"foto_id": str(foto_id), "sha256": sha}

# 3. Subir la foto
cuerpo_mp, tipo = multipart(campos, nombre, contenido, mime)
estado, resp = llamar("POST", f"/actas/{ACTA_ID}/fotos", cuerpo_mp,
                      {"Content-Type": tipo}, token)
print("SUBIR FOTO:", estado, "(esperado: 201)")
print(resp if isinstance(resp, str) else json.dumps(resp, indent=2))

# 4. Reenviar lo mismo: debe dar 200 y no duplicar
cuerpo_mp, tipo = multipart(campos, nombre, contenido, mime)
estado, _ = llamar("POST", f"/actas/{ACTA_ID}/fotos", cuerpo_mp,
                   {"Content-Type": tipo}, token)
print("REENVÍO:", estado, "(esperado: 200)")

# 5. Ver el acta
estado, acta = llamar("GET", f"/actas/{ACTA_ID}", token=token)
if isinstance(acta, dict):
    print("ACTA -> fotos_recibidas:", acta["fotos_recibidas"],
          "| completa:", acta["completa"])

# 6. Descargar la foto y comprobar que es idéntica
estado, datos = llamar("GET", f"/fotos/{foto_id}/archivo", token=token, crudo=True)
if estado == 200:
    igual = hashlib.sha256(datos).hexdigest() == sha
    print("DESCARGA:", estado, "| idéntica a la original:", igual)
else:
    print("DESCARGA:", estado, datos)