from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (registra las tablas)
from .config import get_settings
from .database import Base, engine
from .routers import actas, admin, auth, fotos

cfg = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    (cfg.storage_dir / "fotos").mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)  # MVP; luego pasar a Alembic
    yield


app = FastAPI(
    title="Actas geológicas - API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs" if cfg.habilitar_docs else None,
    redoc_url=None,
    openapi_url="/openapi.json" if cfg.habilitar_docs else None,
)

origenes = [o.strip() for o in cfg.cors_origins.split(",") if o.strip()]
if origenes:
    app.add_middleware(CORSMiddleware, allow_origins=origenes,
                       allow_methods=["*"], allow_headers=["*"])

app.include_router(auth.router)
app.include_router(actas.router)
app.include_router(fotos.router)
app.include_router(admin.router)


@app.get("/salud", tags=["sistema"])
def salud():
    return {"estado": "ok"}