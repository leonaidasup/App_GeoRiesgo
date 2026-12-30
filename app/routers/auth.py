from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import auditoria
from ..config import get_settings
from ..database import get_db
from ..limitador import limitador
from ..models import Dispositivo, Usuario, ahora
from ..schemas import LoginIn, TokenOut
from ..security import HASH_RELLENO, crear_token, verificar_clave

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenOut)
def login(datos: LoginIn, request: Request, db: Session = Depends(get_db)):
    cfg = get_settings()
    ip = request.client.host if request.client else None
    correo = datos.correo.strip().lower()
    clave_limite = f"{correo}|{ip}"
    limitador.verificar(clave_limite, cfg.max_intentos_login,
                        cfg.ventana_login_min * 60)

    usuario = db.scalar(select(Usuario).where(Usuario.correo == correo))
    clave_ok = verificar_clave(
        datos.clave, usuario.clave_hash if usuario else HASH_RELLENO)

    if usuario is None or not clave_ok or not usuario.activo:
        limitador.fallo(clave_limite)
        auditoria.registrar(db, "login_fallido",
                            usuario_id=usuario.id if usuario else None,
                            ip=ip, detalle=correo)
        db.commit()
        raise HTTPException(401, "Correo o clave incorrectos")
    limitador.exito(clave_limite)

    disp = db.scalar(select(Dispositivo).where(
        Dispositivo.usuario_id == usuario.id,
        Dispositivo.device_uid == datos.device_uid))
    if disp is None:
        disp = Dispositivo(usuario_id=usuario.id, device_uid=datos.device_uid,
                           nombre=datos.device_nombre)
        db.add(disp)
        db.flush()
    elif disp.revocado:
        auditoria.registrar(db, "login_dispositivo_revocado",
                            usuario_id=usuario.id, dispositivo_id=disp.id, ip=ip)
        db.commit()
        raise HTTPException(403, "Este dispositivo fue revocado. Contacta al administrador.")

    disp.ultimo_uso = ahora()
    auditoria.registrar(db, "login", usuario_id=usuario.id,
                        dispositivo_id=disp.id, ip=ip)
    db.commit()

    return TokenOut(access_token=crear_token(usuario.id, disp.id),
                    usuario_id=usuario.id, nombre=usuario.nombre,
                    rol=usuario.rol)