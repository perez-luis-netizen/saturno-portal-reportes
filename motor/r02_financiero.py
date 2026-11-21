"""R02 — Reporte agrícola y financiero. Port de `legacy/scripts/reporte_financiero.py`.

`solo_agricola=True` genera la variante "sin lo financiero": solo la sección 1 con el título
`REPORTE AGRÍCOLA - CICLO 2026` (mismos emojis y misma fecha de corte que el reporte completo).
"""
from __future__ import annotations

import datetime as dt
from collections import defaultdict

from .formato import n
from .opciones import Opciones
from .reglas import DatosInsuficientes, lotes_por_up


def texto(datos: dict, hoy: dt.date, op: Opciones = Opciones(), notas: dict | None = None,
          solo_agricola: bool = False) -> str:
    notas = notas or {}
    ups = {u["codigo_up"]: u for u in datos["ups"]}
    estim = {e["unidad_produccion_id"].split("-")[0]: e for e in datos["estimacion"]}
    pnl = {}
    for r in datos["pnl"]:
        if op.pnl_hasta_hoy and r["fecha_referencia"] > hoy.isoformat():
            continue
        if r["codigo_up"] not in pnl or r["fecha_referencia"] > pnl[r["codigo_up"]]["fecha_referencia"]:
            pnl[r["codigo_up"]] = r
    if not pnl:
        raise DatosInsuficientes("No hay P&L de los últimos 7 días: no se puede fijar la fecha de corte.")
    corte = max(r["fecha_referencia"] for r in pnl.values())
    por_up = lotes_por_up(datos["lotes"], op)

    fin, proceso, iniciar = [], [], []
    for code, u in sorted(ups.items()):
        ls = por_up.get(code, [])
        sem = u["ha_sembradas"] or 0
        pct = min(100, round(100 * (u["ha_cosechadas"] or 0) / sem)) if sem else 0
        if ls and all(l["lote_cerrado"] for l in ls):
            fin.append(f"{code} - {u['finca']} ({u['productor']})")
        elif u["inicio_cosecha"] or (u["ha_cosechadas"] or 0) > 0:
            proceso.append((code, u["finca"], pct))
        else:
            iniciar.append(f"{code} {u['finca']}")
    proceso.sort(key=lambda t: -t[2])

    titulo = "REPORTE AGRÍCOLA - CICLO 2026" if solo_agricola else "REPORTE AGRÍCOLA Y FINANCIERO - CICLO 2026"
    m = [f"📊 *{titulo}* 📅", f"Fecha de corte: {dt.date.fromisoformat(corte[:10]):%d/%m/%Y}", "",
         f"🌾 *1. ESTADO DE COSECHA DE UP ({len(ups)} FINCAS)*", "",
         f"✅ *Finalizaron cosecha ({len(fin)} UP):*"] + [f"• {x}" for x in fin] + ["",
         f"🚜 *En proceso de cosecha ({len(proceso)} UP):*",
         " · ".join(f"{c} {f} {p}%" if p >= op.umbral_nombre_pct else f"{c} {p}%" for c, f, p in proceso), ""]
    if iniciar:
        m += [f"⏳ *Por iniciar cosecha ({len(iniciar)} UP):*", " · ".join(iniciar), ""]
    else:
        m += ["✅ *Todas las UP ya iniciaron cosecha*", ""]
    if solo_agricola:
        return "\n".join(m).rstrip()

    precio = op.precio_usd_t
    riesgo = []
    for code, e in estim.items():
        p, u = pnl.get(code), ups.get(code)
        if not p or not u or not e.get("rendimiento_ponderado_kg_ha") or not p["ha_sembradas"]:
            continue
        ha, costo = p["ha_sembradas"], p["costo_total_real"]
        ls = por_up.get(code, [])
        cer = [l for l in ls if l["lote_cerrado"] and l.get("rendimiento_sap_kg_ha") and l.get("ton_sap_a_pagar")]
        if cer:
            ton = sum(l["ton_sap_a_pagar"] for l in cer)
            rend = ton / sum(l["ton_sap_a_pagar"] * 1000 / l["rendimiento_sap_kg_ha"] for l in cer)
            etiqueta = f"Rend. lotes cerrados ({sum(1 for l in ls if l['lote_cerrado'])}/{len(ls)})"
        else:
            rend = e["rendimiento_ponderado_kg_ha"] / 1000
            etiqueta = "Rend. estimado"
        equilibrio = costo / ha / precio
        resultado = (rend - equilibrio) * ha * precio
        if resultado < 0:
            riesgo.append((resultado, code, u, rend, equilibrio, etiqueta))
    riesgo.sort(key=lambda t: t[0])

    m += [f"⚠️ *2. PRODUCTORES EN RIESGO DE PÉRDIDA* (Cálculo sobre costo real P&L vs. proyección por coqueo a "
          f"${n(precio, 0)}/t; rendimiento SAP de lotes cerrados o, si no hay, estimado) {op.menciones}", ""]
    for resultado, code, u, rend, eq, etiqueta in riesgo:
        icono = "🔴" if -resultado >= op.umbral_rojo_usd else "🟠"
        m += [f"{icono} *{u['productor']}* | {u['finca']} ({code})",
              f"• {etiqueta}: {n(rend, 2)} t/ha vs. Pto. equilibrio: {n(eq, 2)} t/ha",
              f"• Pérdida proyectada: *-${n(-resultado, 0)} USD*"]
        if notas.get(code):
            m.append(f"• _{notas[code]}_")
        m.append("")
    if not riesgo:
        m.append("Ningún productor con pérdida proyectada. ✅")
    return "\n".join(m).rstrip()
