"""Hash de integridad del acta.

campos = [
    id (UUID en minúsculas), codigo, lugar,
    latitud con 7 decimales   (ej. "6.1678000"),
    longitud con 7 decimales  (ej. "-75.6431000"),
    precision con 1 decimal   (ej. "4.5", o "" si no hay),
    capturado_en en UTC       ("YYYY-MM-DDTHH:MM:SSZ", sin fracciones),
    descripcion,
]
hash = SHA-256( UTF-8( JSON compacto del arreglo de textos ) ), en hex minúscula
JSON compacto: sin espacios, separadores "," y ":", sin escapar caracteres no ASCII.
"""
import hashlib
import json
from datetime import datetime, timezone
from uuid import UUID


def fecha_canonica(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def hash_acta(acta_id: UUID, codigo: str, lugar: str, latitud: float,
              longitud: float, precision_m: float | None,
              capturado_en: datetime, descripcion: str) -> str:
    campos = [
        str(acta_id).lower(),
        codigo,
        lugar,
        f"{latitud:.7f}",
        f"{longitud:.7f}",
        "" if precision_m is None else f"{precision_m:.1f}",
        fecha_canonica(capturado_en),
        descripcion,
    ]
    texto = json.dumps(campos, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()