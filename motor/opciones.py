"""Parámetros y correcciones de los reportes.

Por defecto se aplican las correcciones aprobadas por Luis (21/11/2026, ver
`docs/REPORTES.md` → "Diferencias aprobadas"). `Opciones.legacy()` las apaga todas para
reproducir exactamente el texto de `legacy/scripts/` (pruebas de paridad).
"""
from __future__ import annotations

from dataclasses import dataclass, replace

CICLO = "742cb71b"


@dataclass(frozen=True)
class Opciones:
    ciclo: str = CICLO

    # R02 — configurables (valores por defecto = los del script legacy)
    precio_usd_t: float = 340.0
    umbral_rojo_usd: float = 10000
    umbral_nombre_pct: int = 70
    menciones: str = "@Ma Valentina Rodriguez EP @Wladimir Manrique EP"

    # Correcciones aprobadas (True = comportamiento nuevo)
    r01_rendimiento_por_region: bool = True   # líneas "• *Oriente:* X ton/ha (N ha cerradas)"
    excluir_fuera_programa: bool = True       # lotes fuera_programa no cuentan para "UP terminada"
    pnl_hasta_hoy: bool = True                # P&L con fecha_referencia <= hoy (Caracas)
    r03_excluir_fusionadas: bool = True       # sin registros fusionados ni quitados
    r03_peso_saturno_sin_corregir: bool = True  # pendientes: no cambiar a peso SAP si > 80 t

    @classmethod
    def legacy(cls, **cambios) -> "Opciones":
        base = cls(r01_rendimiento_por_region=False, excluir_fuera_programa=False, pnl_hasta_hoy=False,
                   r03_excluir_fusionadas=False, r03_peso_saturno_sin_corregir=False)
        return replace(base, **cambios)
