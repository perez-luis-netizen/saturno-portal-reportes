"""Carga de datos desde la API de grAIn para cada reporte.

Cada `cargar_*` hace exactamente las mismas consultas que el script legacy correspondiente
(así un mismo fixture sirve para ambos) y devuelve un dict con las filas crudas. Los módulos
de reportes son funciones puras sobre ese dict.
"""
from __future__ import annotations

import datetime as dt

from .opciones import Opciones


def _bot_up(cliente, op):
    return cliente.consultar(recurso="tabla", nombre="public.gr_v_bot_up", eq_ciclo_id=op.ciclo)


def _lotes(cliente, op):
    return cliente.consultar(recurso="funcion", nombre="fn_cosecha_por_lote_interna", ciclo=op.ciclo)


def cargar_r01(cliente, op: Opciones) -> dict:
    return {"ups": _bot_up(cliente, op), "lotes": _lotes(cliente, op)}


def cargar_r02(cliente, op: Opciones, hoy: dt.date) -> dict:
    return {
        "ups": _bot_up(cliente, op),
        "lotes": _lotes(cliente, op),
        "estimacion": cliente.consultar(recurso="tabla", nombre="public.gr_v_estimacion_up", eq_ciclo_id=op.ciclo),
        "pnl": cliente.consultar(recurso="tabla", nombre="public.gr_pnl_up_resumen", eq_ciclo_id=op.ciclo,
                                 gte_fecha_referencia=(hoy - dt.timedelta(days=7)).isoformat()),
    }


def cargar_r03(cliente, op: Opciones) -> dict:
    d = {
        "ups": _bot_up(cliente, op),
        "sap": cliente.consultar(recurso="tabla", nombre="public.v_sap_guias", eq_ciclo_cosecha_id=op.ciclo,
                                 eq_situacion="RECHAZADO"),
        "registros": cliente.consultar(recurso="tabla", nombre="public.gr_gandola_rechazada",
                                       eq_ciclo_cosecha_id=op.ciclo),
        "lote_cosecha": cliente.consultar(recurso="tabla", nombre="saturno.lote_cosecha"),
    }
    # UP faltante: guías del mismo contrato SAP (una consulta por fila sin UP, como el legacy)
    d["sap_por_contrato"] = {}
    for r in d["sap"]:
        c = r.get("contrato_sap")
        if not r.get("up_code") and c and c not in d["sap_por_contrato"]:
            d["sap_por_contrato"][c] = cliente.consultar(recurso="tabla", nombre="public.v_sap_guias",
                                                         eq_contrato_sap=c)
    return d


def cargar_r05(cliente, op: Opciones) -> dict:
    return {
        "ups": _bot_up(cliente, op),
        "fuente_cosecha": cliente.consultar(recurso="tabla", nombre="public.gr_v_fuente_cosecha", eq_ciclo_id=op.ciclo),
        "sap_guias": cliente.consultar(recurso="tabla", nombre="public.v_sap_guias", eq_ciclo_cosecha_id=op.ciclo),
    }


def cargar_r06(cliente, op: Opciones) -> dict:
    return {"ups": _bot_up(cliente, op), "lotes": _lotes(cliente, op)}


def consultas_extra(hoy: dt.date, op: Opciones | None = None) -> list[dict]:
    """Consultas de los reportes nuevos que no hacen los scripts legacy (para grabar fixtures)."""
    op = op or Opciones()

    class Registro:
        def __init__(self):
            self.params = []

        def consultar(self, **p):
            self.params.append(p)
            return []

    reg = Registro()
    cargar_r05(reg, op)
    cargar_r06(reg, op)
    return reg.params
