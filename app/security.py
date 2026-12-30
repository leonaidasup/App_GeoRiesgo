from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from .config import get_settings

_ph = PasswordHasher()
# Se verifica contra este hash cuando el correo no existe, para que la
# respuesta tarde igual y no revele si el usuario existe.
HASH_RELLENO = _ph.hash("relleno-no-es-una-clave-real")


def hash_clave(clave: str) -> str:
    return _ph.hash(clave)


def verificar_clave(clave: str, hash_guardado: str) -> bool:
    try:
        return _ph.verify(hash_guardado, clave)
    except (VerificationError, InvalidHashError):
        return False


def crear_token(usuario_id: UUID, dispositivo_id: UUID) -> str:
    cfg = get_settings()
    exp = datetime.now(timezone.utc) + timedelta(hours=cfg.token_horas)
    return jwt.encode(
        {"sub": str(usuario_id), "did": str(dispositivo_id), "exp": exp},
        cfg.secret_key,
        algorithm="HS256",
    )


def decodificar_token(token: str) -> dict:
    return jwt.decode(token, get_settings().secret_key, algorithms=["HS256"])