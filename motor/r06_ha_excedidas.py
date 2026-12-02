"""R06 — Lotes con hectáreas cosechadas mayores a las efectivas (recordatorio para técnicos).

Condición por lote: `ha_cosechadas - ha_efectivas >= 0,5` (sin lotes fuera del programa).
No hay mensaje real de referencia: el formato sigue el estilo de R05 (propuesta a validar).
"""
from __future__ import annotations

import datetime as dt
from collections import defaultdict

from .formato import DIAS_SEMANA, n, nombre_corto, plural, sumar_dias_habiles
from .opciones import Opciones
from .reglas import lotes_programa

TOLERANCIA_HA = 0.5
DIAS_HABILES_LIMITE = 2  # fecha límite por defecto: hoy + 2 días hábiles (sin sábados ni domingos)


def lotes_excedidos(datos: dict, op: Opciones = Opciones()) -> list[dict]:
    return [l for l in lotes_programa(datos["lotes"], op)
            if (l["ha_cosechadas"] or 0) - (l["ha_efectivas"] or 0) >= TOLERANCIA_HA]


def texto(datos: dict, hoy: dt.date, op: Opciones = Opciones(), fecha_limite: dt.date | None = None) -> str:
    ls = lotes_excedidos(datos, op)
    if not ls:
        return f"✅ No hay lotes con hectáreas cosechadas mayores a las efectivas (Corte grAIn {hoy:%d/%m/%Y})."
    ups = {u["codigo_up"]: u for u in datos["ups"]}
    limite = fecha_limite or sumar_dias_habiles(hoy, DIAS_HABILES_LIMITE)
    m = ["🌾 LOTES CON HECTÁREAS COSECHADAS MAYORES A LAS EFECTIVAS 📋", f"(Corte grAIn {hoy:%d/%m/%Y})", "",
         f"Buen día equipo 👋 Tenemos {plural(len(ls), 'lote', 'lotes')} donde las hectáreas cosechadas cargadas en "
         "Saturno superan a las efectivas en 0,5 ha o más. Mientras no se corrijan, el avance y el rendimiento de "
         "esos lotes salen distorsionados.", "",
         "👉 Por favor, cada técnico revise sus lotes y corrija las hectáreas en Saturno. "
         f"Fecha límite: {DIAS_SEMANA[limite.weekday()]} {limite:%d/%m} ⏰", ""]
    por_tecnico = defaultdict(list)
    for l in ls:
        por_tecnico[nombre_corto((ups.get(l["up_code"]) or {}).get("tecnico_responsable"))].append(l)
    for tecnico, lt in sorted(por_tecnico.items(), key=lambda x: (-len(x[1]), x[0])):
        m.append(f"👤 {tecnico} ({plural(len(lt), 'lote', 'lotes')})")
        por_up = defaultdict(list)
        for l in lt:
            por_up[l["up_code"]].append(l)
        for up, lu in sorted(por_up.items(), key=lambda x: (-len(x[1]), x[0])):
            finca = (ups.get(up) or {}).get("finca") or lu[0].get("nombre_finca") or ""
            m.append(f"🌽 {up} – {finca}")
            for l in sorted(lu, key=lambda l: l["codigo_lote"]):
                dif = l["ha_cosechadas"] - l["ha_efectivas"]
                m.append(f"* {l['codigo_lote']} · cosechadas {n(l['ha_cosechadas'], 2)} ha vs. efectivas "
                         f"{n(l['ha_efectivas'], 2)} ha (+{n(dif, 2)} ha)")
        m.append("")
    m.append("Cualquier duda con algún caso me escriben. ¡Gracias! 🙌")
    return "\n".join(m)
