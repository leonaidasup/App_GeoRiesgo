import time
from collections import defaultdict, deque

from fastapi import HTTPException


class LimitadorLogin:
    """Limita intentos fallidos por (correo, ip). En memoria: sirve para
    un solo proceso. Si un día hay varios, pasar a Redis."""

    def __init__(self) -> None:
        self.fallos: dict[str, deque] = defaultdict(deque)

    def _vigentes(self, clave: str, ventana_s: float) -> deque:
        q = self.fallos[clave]
        ahora = time.monotonic()
        while q and ahora - q[0] > ventana_s:
            q.popleft()
        return q

    def verificar(self, clave: str, maximo: int, ventana_s: float) -> None:
        if len(self._vigentes(clave, ventana_s)) >= maximo:
            raise HTTPException(429, "Demasiados intentos fallidos. Intenta más tarde.")

    def fallo(self, clave: str) -> None:
        self.fallos[clave].append(time.monotonic())

    def exito(self, clave: str) -> None:
        self.fallos.pop(clave, None)


limitador = LimitadorLogin()