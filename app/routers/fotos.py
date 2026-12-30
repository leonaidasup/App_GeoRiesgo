import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import (APIRouter, Depends, File, Form, HTTPException, Response,
                     UploadFile)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .. import auditoria
from ..config import get_settings
from ..database import get_db
from ..deps import Sesion, get_sesion
from ..models import Acta, Foto
from ..schemas import FotoOut

router = APIRouter(tags=["fotos"])


def _detectar_tipo(cabecera: bytes):
    """Detecta el formato por los primeros bytes, sin confiar en el cliente."""
    if cabecera.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", ".jpg"
    if cabecera.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", ".png"
    if cabecera[:4] == b"RIFF" and cabecera[8:12] == b"WEBP":
        return "image/webp", ".webp"
    return None


@router.post("/actas/{acta_id}/fotos", response_model=FotoOut, status_code=201)
def subir_foto(acta_id: UUID, response: Response,
               foto_id: UUID = Form(...),
               sha256: str = Form(..., min_length=64, max_length=64),
               tomada_en: datetime | None = Form(None),
               archivo: UploadFile = File(...),
               sesion: Sesion = Depends(get_sesion),
               db: Session = Depends(get_db)):
    cfg = get_settings()
    sha256 = sha256.lower()

    acta = db.get(Acta, acta_id)
    if acta is None or acta.autor_id != sesion.usuario.id:
        raise HTTPException(404, "Acta no encontrada (envíala antes de sus fotos)")

    existente = db.get(Foto, foto_id)
    if existente is not None:
        if existente.acta_id != acta_id or existente.hash != sha256:
            raise HTTPException(409, "Ya existe una foto con ese id y otro contenido")
        response.status_code = 200
        return existente

    max_bytes = cfg.max_foto_mb * 1024 * 1024
    tmp_dir = cfg.storage_dir / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = tmp_dir / f"{uuid4()}.part"
    destino: Path | None = None

    h = hashlib.sha256()
    total = 0
    cabecera = b""
    try:
        with open(tmp_path, "wb") as f:
            while chunk := archivo.file.read(1024 * 1024):
                if not cabecera:
                    cabecera = chunk[:16]
                total += len(chunk)
                if total > max_bytes:
                    raise HTTPException(413, f"La foto supera {cfg.max_foto_mb} MB")
                h.update(chunk)
                f.write(chunk)

        tipo = _detectar_tipo(cabecera)
        if tipo is None:
            raise HTTPException(415, "Solo se aceptan imágenes JPEG, PNG o WEBP")
        if h.hexdigest() != sha256:
            raise HTTPException(422, "El sha256 no coincide con el archivo recibido")

        content_type, ext = tipo
        ruta_rel = Path("fotos") / str(acta_id) / f"{foto_id}{ext}"
        destino = cfg.storage_dir / ruta_rel
        destino.parent.mkdir(parents=True, exist_ok=True)
        os.replace(tmp_path, destino)
    finally:
        tmp_path.unlink(missing_ok=True)

    if tomada_en is not None and tomada_en.tzinfo is None:
        tomada_en = tomada_en.replace(tzinfo=timezone.utc)

    foto = Foto(id=foto_id, acta_id=acta_id, archivo_ruta=ruta_rel.as_posix(),
                hash=sha256, tamano_bytes=total, content_type=content_type,
                tomada_en=tomada_en)
    db.add(foto)
    auditoria.registrar(db, "foto_subida", usuario_id=sesion.usuario.id,
                        dispositivo_id=sesion.dispositivo.id, acta_id=acta_id,
                        ip=sesion.ip, detalle=str(foto_id))
    try:
        db.commit()
    except Exception:
        db.rollback()
        destino.unlink(missing_ok=True)
        raise
    return foto


@router.get("/fotos/{foto_id}/archivo")
def descargar_foto(foto_id: UUID, sesion: Sesion = Depends(get_sesion),
                   db: Session = Depends(get_db)):
    foto = db.get(Foto, foto_id)
    if foto is None or (sesion.usuario.rol != "admin"
                        and foto.acta.autor_id != sesion.usuario.id):
        raise HTTPException(404, "Foto no encontrada")
    ruta = get_settings().storage_dir / foto.archivo_ruta
    if not ruta.is_file():
        raise HTTPException(404, "Archivo no disponible")
    auditoria.registrar(db, "foto_descargada", usuario_id=sesion.usuario.id,
                        dispositivo_id=sesion.dispositivo.id,
                        acta_id=foto.acta_id, ip=sesion.ip, detalle=str(foto_id))
    db.commit()
    return FileResponse(ruta, media_type=foto.content_type,
                        headers={"Cache-Control": "private, no-store"})