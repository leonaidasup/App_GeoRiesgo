import uuid
from datetime import datetime, timezone

from sqlalchemy import (Boolean, DateTime, Float, ForeignKey, Integer, String,
                        Text, TypeDecorator, UniqueConstraint, Uuid)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class UTCDateTime(TypeDecorator):
    """Guarda siempre en UTC y devuelve datetimes con zona horaria."""
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Se requiere un datetime con zona horaria")
        return value.astimezone(timezone.utc)

    def process_result_value(self, value, dialect):
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


def ahora() -> datetime:
    return datetime.now(timezone.utc)


def nuevo_id() -> uuid.UUID:
    return uuid.uuid4()


class Usuario(Base):
    __tablename__ = "usuarios"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=nuevo_id)
    nombre: Mapped[str] = mapped_column(String(120))
    correo: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    clave_hash: Mapped[str] = mapped_column(String(255))
    rol: Mapped[str] = mapped_column(String(20), default="tecnico")  # tecnico | admin
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    creado_en: Mapped[datetime] = mapped_column(UTCDateTime, default=ahora)


class Dispositivo(Base):
    __tablename__ = "dispositivos"
    __table_args__ = (UniqueConstraint("usuario_id", "device_uid"),)
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=nuevo_id)
    usuario_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("usuarios.id"), index=True)
    device_uid: Mapped[str] = mapped_column(String(100))  # id que genera la app
    nombre: Mapped[str] = mapped_column(String(120), default="")
    revocado: Mapped[bool] = mapped_column(Boolean, default=False)
    creado_en: Mapped[datetime] = mapped_column(UTCDateTime, default=ahora)
    ultimo_uso: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)

    usuario: Mapped[Usuario] = relationship()


class Acta(Base):
    __tablename__ = "actas"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)  # lo genera la app
    codigo: Mapped[str] = mapped_column(String(40), index=True)
    autor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("usuarios.id"), index=True)
    lugar: Mapped[str] = mapped_column(String(300))
    latitud: Mapped[float] = mapped_column(Float)
    longitud: Mapped[float] = mapped_column(Float)
    precision_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    capturado_en: Mapped[datetime] = mapped_column(UTCDateTime)
    descripcion: Mapped[str] = mapped_column(Text)
    fotos_esperadas: Mapped[int] = mapped_column(Integer, default=0)
    hash: Mapped[str] = mapped_column(String(64))
    estado: Mapped[str] = mapped_column(String(20), default="recibida")
    dispositivo_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("dispositivos.id"), nullable=True)
    recibido_en: Mapped[datetime] = mapped_column(UTCDateTime, default=ahora, index=True)

    autor: Mapped[Usuario] = relationship()
    fotos: Mapped[list["Foto"]] = relationship(back_populates="acta", order_by="Foto.recibido_en")

    @property
    def autor_nombre(self) -> str:
        return self.autor.nombre

    @property
    def fotos_recibidas(self) -> int:
        return len(self.fotos)

    @property
    def completa(self) -> bool:
        return len(self.fotos) >= self.fotos_esperadas


class Foto(Base):
    __tablename__ = "fotos"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)  # lo genera la app
    acta_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("actas.id"), index=True)
    archivo_ruta: Mapped[str] = mapped_column(String(300))  # relativa a STORAGE_DIR
    hash: Mapped[str] = mapped_column(String(64))
    tamano_bytes: Mapped[int] = mapped_column(Integer)
    content_type: Mapped[str] = mapped_column(String(50))
    tomada_en: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    recibido_en: Mapped[datetime] = mapped_column(UTCDateTime, default=ahora)

    acta: Mapped[Acta] = relationship(back_populates="fotos")


class Auditoria(Base):
    __tablename__ = "auditoria"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    fecha: Mapped[datetime] = mapped_column(UTCDateTime, default=ahora, index=True)
    usuario_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    dispositivo_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    accion: Mapped[str] = mapped_column(String(40))
    acta_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    detalle: Mapped[str | None] = mapped_column(String(300), nullable=True)