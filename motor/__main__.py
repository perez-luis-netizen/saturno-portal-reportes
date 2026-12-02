"""Genera reportes desde la línea de comandos (mismo motor que usará el portal).

Ejemplos:
  python -m motor r01                    # estatus de cosecha de hoy (texto)
  python -m motor r01 --png estatus.png  # además guarda el gráfico
  python -m motor r02 --agricola         # reporte agrícola sin lo financiero
  python -m motor todos                  # R01, R02, R03, R05 y R06
  python -m motor r03 --fixture tests/paridad/fixtures/2026-11-20.json.gz --fecha 2026-11-20

Datos: API de grAIn (GRAIN_API_KEY) o un fixture. Motivos/notas/parámetros: BD auxiliar si hay
APP_DB_URL; si no, `legacy/datos/`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import sys

from . import fuentes, r01_estatus, r02_financiero, r03_rechazos, r05_guias_insai, r06_ha_excedidas
from .almacen import AlmacenJSON, AlmacenPostgres, ErrorAlmacen
from .api import ClienteFixture, ClienteGrain, ErrorAPI
from .formato import hoy_caracas
from .opciones import Opciones
from .reglas import DatosInsuficientes

REPORTES = ["r01", "r02", "r03", "r05", "r06"]


def generar(reporte: str, cliente, almacen, hoy: dt.date, op: Opciones, agricola=False, png=None,
            fecha_limite=None) -> str:
    if reporte == "r01":
        datos = fuentes.cargar_r01(cliente, op)
        if png:
            with open(png, "wb") as f:
                f.write(r01_estatus.png(datos, hoy, op))
        return r01_estatus.texto(datos, hoy, op)
    if reporte == "r02":
        return r02_financiero.texto(fuentes.cargar_r02(cliente, op, hoy), hoy, op,
                                    notas=almacen.notas(op.ciclo), solo_agricola=agricola)
    if reporte == "r03":
        return r03_rechazos.texto(fuentes.cargar_r03(cliente, op), hoy, op, motivos=almacen.motivos(op.ciclo))
    if reporte == "r05":
        return r05_guias_insai.texto(fuentes.cargar_r05(cliente, op), hoy, fecha_limite)
    if reporte == "r06":
        return r06_ha_excedidas.texto(fuentes.cargar_r06(cliente, op), hoy, op, fecha_limite)
    raise ValueError(f"Reporte desconocido: {reporte}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m motor", description="Reportes grAIn para WhatsApp")
    p.add_argument("reporte", choices=REPORTES + ["todos"])
    p.add_argument("--fecha", type=dt.date.fromisoformat, help="fecha del reporte (por defecto hoy en Caracas)")
    p.add_argument("--fixture", help="leer datos de un fixture en vez de la API")
    p.add_argument("--png", help="R01: ruta donde guardar el gráfico")
    p.add_argument("--agricola", action="store_true", help="R02 sin la sección financiera")
    p.add_argument("--fecha-limite", type=dt.date.fromisoformat, help="R05/R06: fecha límite del recordatorio")
    p.add_argument("--legacy", action="store_true", help="sin las correcciones aprobadas (igual a los scripts)")
    p.add_argument("--sin-bd", action="store_true",
                   help="no usar la BD auxiliar: motivos y notas de legacy/datos/ (con aviso)")
    a = p.parse_args(argv)

    hoy = a.fecha or hoy_caracas()
    try:
        cliente = ClienteFixture(a.fixture) if a.fixture else ClienteGrain()
        if os.environ.get("APP_DB_URL") and not a.sin_bd:
            almacen = AlmacenPostgres()
        else:
            almacen = AlmacenJSON()
            print("⚠️ Motivos de rechazo y notas tomados de legacy/datos/ (estado al 16/11/2026), "
                  "no de la BD auxiliar.", file=sys.stderr)
        op = almacen.opciones(Opciones.legacy() if a.legacy else Opciones())
        for r in (REPORTES if a.reporte == "todos" else [a.reporte]):
            texto = generar(r, cliente, almacen, hoy, op, a.agricola, a.png, a.fecha_limite)
            if a.reporte == "todos":
                print(f"\n===== {r.upper()} =====")
            print(texto)
    except (ErrorAPI, DatosInsuficientes, ErrorAlmacen) as e:
        print(f"⚠️ No se pudo generar el reporte: {e}", file=sys.stderr)
        if isinstance(e, ErrorAlmacen):
            print("   Para generar igual con los motivos de legacy/datos/, use --sin-bd.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
