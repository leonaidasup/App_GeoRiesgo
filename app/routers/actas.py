from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import auditoria
from ..database import get_db
from ..deps import Sesion, get_sesion
from ..integridad import hash_acta
from ..models import Acta
from ..schemas import ActaIn, ActaOut

router = APIRouter(prefix="/actas", tags=["actas"])


@router.put("/{acta_id}", response_model=ActaOut, status_code=201)
def guardar_acta(acta_id: UUID, datos: ActaIn, response: Response,
                 sesion: Sesion = Depends(get_sesion),
                 db: Session = Depends(get_db)):
    """Idempotente: el UUID lo genera la app. Reenviar la misma acta devuelve 200.
    Una acta ya recibida NO se modifica (si el contenido cambia, devuelve 409)."""
    calculado = hash_acta(acta_id, datos.codigo, datos.lugar, datos.latitud,
                          datos.longitud, datos.precision_m,
                          datos.capturado_en, datos.descripcion)
    if calculado != datos.hash.lower():
        raise HTTPException(422, "El hash no coincide con el contenido del acta")

    existente = db.get(Acta, acta_id)
    if existente is not None:
        if existente.autor_id != sesion.usuario.id:
            raise HTTPException(403, "Esta acta pertenece a otro usuario")
        if existente.hash != calculado:
            raise HTTPException(
                409, "El acta ya fue recibida con otro contenido; no se modifica")
        response.status_code = 200
        return existente

    acta = Acta(
        id=acta_id, codigo=datos.codigo, autor_id=sesion.usuario.id,
        lugar=datos.lugar, latitud=datos.latitud, longitud=datos.longitud,
        precision_m=datos.precision_m, capturado_en=datos.capturado_en,
        descripcion=datos.descripcion, fotos_esperadas=datos.fotos_esperadas,
        hash=calculado, dispositivo_id=sesion.dispositivo.id,
    )
    db.add(acta)
    auditoria.registrar(db, "acta_creada", usuario_id=sesion.usuario.id,
                        dispositivo_id=sesion.dispositivo.id, acta_id=acta_id,
                        ip=sesion.ip, detalle=datos.codigo)
    db.commit()
    return acta


@router.get("", response_model=list[ActaOut])
def listar_actas(desde: datetime | None = None,
                 limite: int = Query(50, ge=1, le=200),
                 desplazamiento: int = Query(0, ge=0),
                 orden: Literal["asc", "desc"] = "desc",
                 sesion: Sesion = Depends(get_sesion),
                 db: Session = Depends(get_db)):
    q = select(Acta)
    if sesion.usuario.rol != "admin":
        q = q.where(Acta.autor_id == sesion.usuario.id)
    if desde is not None:
        if desde.tzinfo is None:
            desde = desde.replace(tzinfo=timezone.utc)
        q = q.where(Acta.recibido_en >= desde)
    q = q.order_by(Acta.recibido_en.asc() if orden == "asc"
                   else Acta.recibido_en.desc(), Acta.id)
    return db.scalars(q.offset(desplazamiento).limit(limite)).all()


@router.get("/{acta_id}", response_model=ActaOut)
def obtener_acta(acta_id: UUID, sesion: Sesion = Depends(get_sesion),
                 db: Session = Depends(get_db)):
    acta = db.get(Acta, acta_id)
    if acta is None or (sesion.usuario.rol != "admin"
                        and acta.autor_id != sesion.usuario.id):
        raise HTTPException(404, "Acta no encontrada")
    auditoria.registrar(db, "acta_consultada", usuario_id=sesion.usuario.id,
                        dispositivo_id=sesion.dispositivo.id, acta_id=acta_id,
                        ip=sesion.ip)
    db.commit()
    return acta