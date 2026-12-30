from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    secret_key: str
    database_url: str = "sqlite:///./dev.db"
    storage_dir: Path = Path("./storage")
    token_horas: int = 12
    max_foto_mb: int = 10
    habilitar_docs: bool = True
    cors_origins: str = ""
    max_intentos_login: int = 5
    ventana_login_min: int = 15

    @field_validator("secret_key")
    @classmethod
    def _clave_larga(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("SECRET_KEY debe tener al menos 32 caracteres")
        return v

    @field_validator("database_url")
    @classmethod
    def _normalizar_url(cls, v: str) -> str:
        if v.startswith("postgres://"):
            v = "postgresql://" + v[len("postgres://"):]
        if v.startswith("postgresql://"):
            v = "postgresql+psycopg://" + v[len("postgresql://"):]
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()