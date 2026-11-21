"""Reglas de negocio compartidas por los reportes."""
from __future__ import annotations

from collections import defaultdict

from .opciones import Opciones


def rend_sap(lotes: list[dict]) -> tuple[float | None, float]:
    """Rendimiento (t/ha) de lotes cerrados con rendimiento SAP y su denominador en ha.

    = Σ t SAP / Σ (t SAP · 1000 / rendimiento_sap_kg_ha). Devuelve (None, 0) si no hay lotes.
    Las ha del denominador son las de los lotes cuyo rendimiento ya es definitivo.
    """
    ls = [l for l in lotes if l["lote_cerrado"] and l.get("rendimiento_sap_kg_ha") and l.get("ton_sap_a_pagar")]
    if not ls:
        return None, 0
    ton = sum(l["ton_sap_a_pagar"] for l in ls)
    ha = sum(l["ton_sap_a_pagar"] * 1000 / l["rendimiento_sap_kg_ha"] for l in ls)
    return ton / ha, ha


class DatosInsuficientes(ValueError):
    """Los datos no alcanzan para armar el reporte. El mensaje es apto para el usuario."""


def lotes_programa(lotes: list[dict], op: Opciones) -> list[dict]:
    """Lotes que cuentan (sin los `fuera_programa` si la corrección está activa), en el mismo orden."""
    if not op.excluir_fuera_programa:
        return list(lotes)
    return [l for l in lotes if not l.get("fuera_programa")]


def lotes_por_up(lotes: list[dict], op: Opciones) -> dict[str, list[dict]]:
    """Lotes del programa agrupados por UP."""
    por_up = defaultdict(list)
    for l in lotes_programa(lotes, op):
        por_up[l["up_code"]].append(l)
    return por_up


def up_terminada(lotes_up: list[dict]) -> bool:
    """La UP tiene lotes y todos están cerrados."""
    return bool(lotes_up) and all(l["lote_cerrado"] for l in lotes_up)
