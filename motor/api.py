"""Acceso de solo lectura a la API de grAIn (Edge Function `estimaciones-export`).

La clave se lee de `GRAIN_API_KEY` (o, mientras se renombra en el entorno, de `api_key`).
Nunca se incluye en mensajes de error, logs ni respuestas.
"""
from __future__ import annotations

import gzip
import json
import os
import urllib.error
import urllib.parse
import urllib.request

URL_POR_DEFECTO = "https://nwouogywyofnvxsgjttd.supabase.co/functions/v1/estimaciones-export"
LIMITE = 2000


class ErrorAPI(RuntimeError):
    """La API de grAIn no respondió bien. El mensaje es apto para mostrar al usuario."""


def clave_consulta(params: dict) -> str:
    """Clave canónica de una consulta (sin paginación), usada por los fixtures."""
    p = {k: str(v) for k, v in params.items() if k not in ("limit", "offset")}
    return json.dumps(p, sort_keys=True, ensure_ascii=False)


class ClienteGrain:
    """Cliente HTTP real. `consultar(**params)` devuelve todas las filas (pagina sola)."""

    def __init__(self, url: str | None = None, clave: str | None = None, timeout: int = 60):
        self.url = url or os.environ.get("GRAIN_API_URL") or URL_POR_DEFECTO
        self._clave = clave or os.environ.get("GRAIN_API_KEY") or os.environ.get("api_key")
        if not self._clave or self._clave == "pendiente":
            raise ErrorAPI("Falta la clave de la API de grAIn (GRAIN_API_KEY) en el servidor.")
        self.timeout = timeout

    def consultar(self, **params) -> list[dict]:
        filas, offset = [], 0
        while True:
            q = urllib.parse.urlencode({**params, "limit": LIMITE, "offset": offset})
            req = urllib.request.Request(f"{self.url}?{q}", headers={"x-api-key": self._clave})
            nombre = params.get("nombre", "?")
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    p = json.load(r)
            except urllib.error.HTTPError as e:
                raise ErrorAPI(f"La API de grAIn respondió HTTP {e.code} al consultar {nombre}.") from None
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                raise ErrorAPI(f"No se pudo conectar con la API de grAIn ({nombre}): {e}.") from None
            except json.JSONDecodeError:
                raise ErrorAPI(f"La API de grAIn devolvió una respuesta inválida ({nombre}).") from None
            if not p.get("ok"):
                detalle = p.get("mensaje") or p.get("error") or "sin detalle"
                raise ErrorAPI(f"La API de grAIn devolvió un error al consultar {nombre}: {detalle}.")
            filas += p.get("data") or []
            if not p.get("hay_mas"):
                return filas
            offset += LIMITE


class ClienteFixture:
    """Sirve consultas desde un fixture grabado (`tests/paridad/fixtures/*.json.gz`)."""

    def __init__(self, ruta: str):
        with gzip.open(ruta, "rt", encoding="utf-8") as f:
            self.fixture = json.load(f)
        self._datos = {c["clave"]: c["data"] for c in self.fixture["llamadas"]}

    def consultar(self, **params) -> list[dict]:
        k = clave_consulta(params)
        if k not in self._datos:
            raise ErrorAPI(f"La consulta no está en el fixture: {k}")
        return json.loads(json.dumps(self._datos[k]))  # copia: los reportes no deben mutar el fixture
