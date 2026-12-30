import argparse
import getpass
import sys

from sqlalchemy import select

from app import models  # noqa: F401
from app.database import Base, SessionLocal, engine
from app.models import Usuario
from app.security import hash_clave


def main() -> None:
    p = argparse.ArgumentParser(description="Crea el primer usuario administrador")
    p.add_argument("--correo", required=True)
    p.add_argument("--nombre", required=True)
    a = p.parse_args()

    clave = getpass.getpass("Clave (mínimo 10 caracteres): ")
    if len(clave) < 10:
        sys.exit("La clave debe tener al menos 10 caracteres")
    if clave != getpass.getpass("Repite la clave: "):
        sys.exit("Las claves no coinciden")

    Base.metadata.create_all(engine)
    correo = a.correo.strip().lower()
    with SessionLocal() as db:
        if db.scalar(select(Usuario).where(Usuario.correo == correo)):
            sys.exit("Ya existe un usuario con ese correo")
        db.add(Usuario(nombre=a.nombre.strip(), correo=correo,
                       clave_hash=hash_clave(clave), rol="admin"))
        db.commit()
    print("Administrador creado.")


if __name__ == "__main__":
    main()