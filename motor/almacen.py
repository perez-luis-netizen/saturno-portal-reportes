"""Datos propios del portal: motivos de rechazo, notas por UP y parámetros de los reportes.

- `AlmacenJSON`: lee `legacy/datos/*.json` (solo lectura). Sirve mientras no exista la BD.
- `AlmacenPostgres`: BD auxiliar (`db/migraciones/`). Los motivos son de **solo agregar**: la
  BD rechaza cambios y borrados, y un segundo motivo para la misma UP y ciclo.

Ambos devuelven los motivos en el formato de `motivos_rechazo.json` que usa R03.
"""
from __future__ import annotations

import json
import os

from .opciones import Opciones

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAVE_MOTIVO_DEFECTO = "r03.motivo_por_defecto"
# Parámetros configurables de R02 (clave en portal.parametros -> campo de Opciones)
PARAMETROS_R02 = {"r02.precio_usd_t": "precio_usd_t", "r02.umbral_rojo_usd": "umbral_rojo_usd",
                  "r02.umbral_nombre_pct": "umbral_nombre_pct", "r02.menciones": "menciones"}


class ErrorAlmacen(RuntimeError):
    """No se pudo usar la BD auxiliar. El mensaje es apto para el usuario (sin credenciales)."""


class MotivoExistente(ValueError):
    """La UP ya tiene motivo en el ciclo: los motivos no se sobrescriben."""


class AlmacenJSON:
    def __init__(self, motivos: str | None = None, notas: str | None = None):
        self.ruta_motivos = motivos or os.path.join(RAIZ, "legacy/datos/motivos_rechazo.json")
        self.ruta_notas = notas or os.path.join(RAIZ, "legacy/datos/notas_up.json")

    def motivos(self, ciclo: str) -> dict:
        m = {"por_up": {}, "por_ticket": {}, "por_defecto": None}
        if os.path.exists(self.ruta_motivos):
            with open(self.ruta_motivos, encoding="utf-8") as f:
                m.update(json.load(f))
        return m

    def notas(self, ciclo: str) -> dict:
        if not os.path.exists(self.ruta_notas):
            return {}
        with open(self.ruta_notas, encoding="utf-8") as f:
            return json.load(f)

    def opciones(self, base: Opciones | None = None) -> Opciones:
        return base or Opciones()

    def agregar_motivo_up(self, ciclo: str, up_code: str, motivo: str, autor: str) -> None:
        raise PermissionError("El almacén JSON es de solo lectura: los motivos se agregan en la BD auxiliar.")


class AlmacenPostgres:
    def __init__(self, url: str | None = None):
        import psycopg  # import diferido: solo hace falta con BD

        self.url = url or os.environ["APP_DB_URL"]
        self._psycopg = psycopg

    def _conn(self):
        try:
            return self._psycopg.connect(self.url, autocommit=True, connect_timeout=10)
        except self._psycopg.OperationalError as e:
            from urllib.parse import urlparse

            u = urlparse(self.url)
            detalle = str(e).replace(u.password, "***") if u.password else str(e)
            raise ErrorAlmacen(f"No se pudo conectar con la BD auxiliar ({u.hostname}): "
                               f"{detalle.splitlines()[0][:200]}") from None

    def motivos(self, ciclo: str) -> dict:
        m = {"por_up": {}, "por_ticket": {}, "por_defecto": None}
        with self._conn() as c:
            for up, ticket, motivo in c.execute(
                    "select up_code, ticket_sap, motivo from portal.motivos_rechazo where ciclo = %s order by id",
                    (ciclo,)):
                if up:
                    m["por_up"][up] = motivo
                else:
                    m["por_ticket"][ticket] = motivo
            fila = c.execute("select valor from portal.parametros_vigentes where clave = %s",
                             (CLAVE_MOTIVO_DEFECTO,)).fetchone()
            m["por_defecto"] = fila[0] if fila else None
        return m

    def notas(self, ciclo: str) -> dict:
        with self._conn() as c:
            return {up: nota for up, nota in c.execute(
                "select up_code, nota from portal.notas_up_vigentes where ciclo = %s and nota <> ''", (ciclo,))}

    def opciones(self, base: Opciones | None = None) -> Opciones:
        """Opciones con los parámetros de R02 guardados en la BD (si los hay)."""
        from dataclasses import replace

        base = base or Opciones()
        with self._conn() as c:
            vals = {clave: valor for clave, valor in c.execute(
                "select clave, valor from portal.parametros_vigentes where clave = any(%s)", (list(PARAMETROS_R02),))}
        return replace(base, **{PARAMETROS_R02[k]: v for k, v in vals.items()})

    def agregar_motivo_up(self, ciclo: str, up_code: str, motivo: str, autor: str) -> None:
        if not motivo or not motivo.strip():
            raise ValueError("El motivo no puede estar vacío.")
        with self._conn() as c:
            try:
                c.execute("insert into portal.motivos_rechazo (ciclo, up_code, motivo, creado_por) "
                          "values (%s, %s, %s, %s)", (ciclo, up_code, motivo.strip(), autor))
            except self._psycopg.errors.UniqueViolation:
                raise MotivoExistente(f"La UP {up_code} ya tiene motivo de rechazo en este ciclo; "
                                      "los motivos no se sobrescriben.") from None
            c.execute("insert into portal.log_auditoria (usuario, accion, detalle) values (%s, %s, %s)",
                      (autor, "agregar_motivo", self._psycopg.types.json.Jsonb(
                          {"ciclo": ciclo, "up_code": up_code, "motivo": motivo.strip()})))

    def guardar_nota(self, ciclo: str, up_code: str, nota: str, autor: str) -> None:
        with self._conn() as c:
            c.execute("insert into portal.notas_up (ciclo, up_code, nota, creado_por) values (%s, %s, %s, %s)",
                      (ciclo, up_code, (nota or "").strip(), autor))

    def guardar_parametro(self, clave: str, valor, autor: str) -> None:
        with self._conn() as c:
            c.execute("insert into portal.parametros (clave, valor, creado_por) values (%s, %s, %s)",
                      (clave, self._psycopg.types.json.Jsonb(valor), autor))
