from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _exigir_zona(v: datetime) -> datetime:
    if v.tzinfo is None:
        raise ValueError("La fecha debe incluir zona horaria (usa UTC con 'Z')")
    return v


class LoginIn(BaseModel):
    correo: str = Field(min_length=3, max_length=200)
    clave: str = Field(min_length=1, max_length=200)
    device_uid: str = Field(min_length=8, max_length=100)
    device_nombre: str = Field(default="", max_length=120)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario_id: UUID
    nombre: str
    rol: str


class UsuarioIn(BaseModel):
    nombre: str = Field(min_length=2, max_length=120)
    correo: str = Field(min_length=3, max_length=200)
    clave: str = Field(min_length=10, max_length=200)
    rol: Literal["tecnico", "admin"] = "tecnico"


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    nombre: str
    correo: str
    rol: str
    activo: bool


class DispositivoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    usuario_id: UUID
    device_uid: str
    nombre: str
    revocado: bool
    ultimo_uso: datetime | None


class ActaIn(BaseModel):
    codigo: str = Field(min_length=1, max_length=40)
    lugar: str = Field(min_length=1, max_length=300)
    latitud: float = Field(ge=-90, le=90)
    longitud: float = Field(ge=-180, le=180)
    precision_m: float | None = Field(default=None, ge=0, le=100000)
    capturado_en: datetime
    descripcion: str = Field(min_length=1, max_length=5000)
    fotos_esperadas: int = Field(default=0, ge=0, le=50)
    hash: str = Field(min_length=64, max_length=64)

    _zona = field_validator("capturado_en")(_exigir_zona)


class FotoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    acta_id: UUID
    hash: str
    tamano_bytes: int
    content_type: str
    tomada_en: datetime | None
    recibido_en: datetime


class ActaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    codigo: str
    autor_id: UUID
    autor_nombre: str
    lugar: str
    latitud: float
    longitud: float
    precision_m: float | None
    capturado_en: datetime
    descripcion: str
    fotos_esperadas: int
    fotos_recibidas: int
    completa: bool
    hash: str
    estado: str
    recibido_en: datetime
    fotos: list[FotoOut]