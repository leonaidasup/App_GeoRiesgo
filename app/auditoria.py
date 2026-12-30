from uuid import UUID

from sqlalchemy.orm import Session

from .models import Auditoria


def registrar(db: Session, accion: str, *, usuario_id: UUID | None = None,
              dispositivo_id: UUID | None = None, acta_id: UUID | None = None,
              ip: str | None = None, detalle: str | None = None) -> None:
    """Agrega un registro; quien llama hace el commit."""
    db.add(Auditoria(accion=accion, usuario_id=usuario_id,
                     dispositivo_id=dispositivo_id, acta_id=acta_id,
                     ip=ip, detalle=detalle[:300] if detalle else None))