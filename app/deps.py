from dataclasses import dataclass
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .database import get_db
from .models import Dispositivo, Usuario
from .security import decodificar_token

_bearer = HTTPBearer(auto_error=False)


@dataclass
class Sesion:
    usuario: Usuario
    dispositivo: Dispositivo
    ip: str | None


def _no_autorizado(detalle: str) -> HTTPException:
    return HTTPException(401, detalle, headers={"WWW-Authenticate": "Bearer"})


def get_sesion(request: Request,
               cred: HTTPAuthorizationCredentials | None = Depends(_bearer),
               db: Session = Depends(get_db)) -> Sesion:
    if cred is None:
        raise _no_autorizado("Falta el token")
    try:
        datos = decodificar_token(cred.credentials)
        uid, did = UUID(datos["sub"]), UUID(datos["did"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise _no_autorizado("Token inválido o vencido")

    usuario = db.get(Usuario, uid)
    dispositivo = db.get(Dispositivo, did)
    if usuario is None or not usuario.activo:
        raise _no_autorizado("Usuario inactivo")
    if dispositivo is None or dispositivo.usuario_id != uid or dispositivo.revocado:
        raise _no_autorizado("Dispositivo no autorizado")

    ip = request.client.host if request.client else None
    return Sesion(usuario, dispositivo, ip)


def requiere_admin(sesion: Sesion = Depends(get_sesion)) -> Sesion:
    if sesion.usuario.rol != "admin":
        raise HTTPException(403, "Se requiere rol administrador")
    return sesion