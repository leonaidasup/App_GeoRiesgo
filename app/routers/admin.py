from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import auditoria
from ..database import get_db
from ..deps import Sesion, requiere_admin
from ..models import Dispositivo, Usuario
from ..schemas import DispositivoOut, UsuarioIn, UsuarioOut
from ..security import hash_clave

router = APIRouter(tags=["admin"])


@router.post("/usuarios", response_model=UsuarioOut, status_code=201)
def crear_usuario(datos: UsuarioIn, sesion: Sesion = Depends(requiere_admin),
                  db: Session = Depends(get_db)):
    correo = datos.correo.strip().lower()
    if db.scalar(select(Usuario).where(Usuario.correo == correo)):
        raise HTTPException(409, "Ya existe un usuario con ese correo")
    u = Usuario(nombre=datos.nombre.strip(), correo=correo,
                clave_hash=hash_clave(datos.clave), rol=datos.rol)
    db.add(u)
    auditoria.registrar(db, "usuario_creado", usuario_id=sesion.usuario.id,
                        dispositivo_id=sesion.dispositivo.id, ip=sesion.ip,
                        detalle=correo)
    db.commit()
    return u


@router.get("/usuarios", response_model=list[UsuarioOut])
def listar_usuarios(sesion: Sesion = Depends(requiere_admin),
                    db: Session = Depends(get_db)):
    return db.scalars(select(Usuario).order_by(Usuario.nombre)).all()


@router.post("/usuarios/{usuario_id}/desactivar", response_model=UsuarioOut)
def desactivar_usuario(usuario_id: UUID,
                       sesion: Sesion = Depends(requiere_admin),
                       db: Session = Depends(get_db)):
    u = db.get(Usuario, usuario_id)
    if u is None:
        raise HTTPException(404, "Usuario no encontrado")
    if u.id == sesion.usuario.id:
        raise HTTPException(400, "No puedes desactivarte a ti mismo")
    u.activo = False
    auditoria.registrar(db, "usuario_desactivado", usuario_id=sesion.usuario.id,
                        dispositivo_id=sesion.dispositivo.id, ip=sesion.ip,
                        detalle=u.correo)
    db.commit()
    return u


@router.get("/dispositivos", response_model=list[DispositivoOut])
def listar_dispositivos(sesion: Sesion = Depends(requiere_admin),
                        db: Session = Depends(get_db)):
    return db.scalars(select(Dispositivo).order_by(Dispositivo.creado_en)).all()


@router.post("/dispositivos/{dispositivo_id}/revocar", response_model=DispositivoOut)
def revocar_dispositivo(dispositivo_id: UUID,
                        sesion: Sesion = Depends(requiere_admin),
                        db: Session = Depends(get_db)):
    d = db.get(Dispositivo, dispositivo_id)
    if d is None:
        raise HTTPException(404, "Dispositivo no encontrado")
    d.revocado = True
    auditoria.registrar(db, "dispositivo_revocado", usuario_id=sesion.usuario.id,
                        dispositivo_id=sesion.dispositivo.id, ip=sesion.ip,
                        detalle=str(d.id))
    db.commit()
    return d