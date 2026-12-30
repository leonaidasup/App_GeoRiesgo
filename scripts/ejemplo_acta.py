import json
import uuid
from datetime import datetime, timezone

from app.integridad import hash_acta

acta_id = uuid.uuid4()
codigo = "EST-AD-0001"
lugar = "Vereda La Raya, La Estrella"
latitud = 6.1578000
longitud = -75.6431000
precision_m = 4.5
capturado_en = datetime.now(timezone.utc).replace(microsecond=0)
descripcion = "En esta posición se encontró un afloramiento con signos de deslizamiento."

h = hash_acta(acta_id, codigo, lugar, latitud, longitud,
              precision_m, capturado_en, descripcion)

cuerpo = {
    "codigo": codigo,
    "lugar": lugar,
    "latitud": latitud,
    "longitud": longitud,
    "precision_m": precision_m,
    "capturado_en": capturado_en.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "descripcion": descripcion,
    "fotos_esperadas": 1,
    "hash": h,
}

print("acta_id (va en la URL):", acta_id)
print()
print("Cuerpo (va en el Request body):")
print(json.dumps(cuerpo, ensure_ascii=False, indent=2))