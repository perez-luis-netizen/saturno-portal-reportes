"""R05 — Guías INSAI cargadas en SAP que faltan en Saturno (recordatorio para técnicos).

Formato tomado del mensaje real enviado el 16/11/2026. Fuente: `public.gr_v_fuente_cosecha`
con `sin_registro_saturno = true` (la base de "Casos pendientes" de grAIn); peso = `peso_neto`
de `v_sap_guias`; técnico = `tecnico_responsable` de la UP.
"""
from __future__ import annotations

import datetime as dt
from collections import defaultdict

from .formato import DIAS_SEMANA, n, nombre_corto, plural, sumar_dias_habiles

DIAS_HABILES_LIMITE = 2  # fecha límite por defecto: hoy + 2 días hábiles (sin sábados ni domingos)


def casos(datos: dict) -> list[dict]:
    ups = {u["codigo_up"]: u for u in datos["ups"]}
    neto = {}
    for r in datos["sap_guias"]:
        if r.get("peso_neto") and r["ticket_sap"] not in neto:
            neto[r["ticket_sap"]] = r["peso_neto"]
    salida = []
    for f in datos["fuente_cosecha"]:
        if not f.get("sin_registro_saturno"):
            continue
        u = ups.get(f["codigo_up"]) or {}
        salida.append({
            "ticket": f["referencia_id"], "up": f["codigo_up"], "finca": u.get("finca") or "",
            "tecnico": nombre_corto(u.get("tecnico_responsable")),
            "fecha": dt.date.fromisoformat(f["fecha_entrega"][:10]) if f.get("fecha_entrega") else None,
            "guias": [g.strip() for g in (f.get("guias_insai") or "").split(",") if g.strip()],
            "t": neto.get(f["referencia_id"]),
        })
    return salida


def texto(datos: dict, hoy: dt.date, fecha_limite: dt.date | None = None) -> str:
    cs = casos(datos)
    if not cs:
        return f"✅ No hay guías INSAI de SAP pendientes por cargar en Saturno (Corte grAIn {hoy:%d/%m/%Y})."
    limite = fecha_limite or sumar_dias_habiles(hoy, DIAS_HABILES_LIMITE)
    total = sum(c["t"] or 0 for c in cs)
    m = ["🚛 GUÍAS INSAI CARGADAS EN SAP QUE FALTAN EN SATURNO 📋", f"(Corte grAIn {hoy:%d/%m/%Y})", "",
         f"Buen día equipo 👋 Tenemos {plural(len(cs), 'gándola', 'gándolas')} (~{n(total, 0)} t) que ya entraron "
         "a planta y están en SAP, pero sus guías INSAI no están cargadas en Saturno (o el número no coincide). "
         "Mientras no se carguen, esas toneladas no concilian y los lotes no pueden cerrar.", "",
         "👉 Por favor, cada técnico revise sus casos, cargue la guía en Saturno (o corrija el número) y luego "
         "entre a su portal de grAIn → Casos pendientes para verificar y cerrarlos. "
         f"Fecha límite: {DIAS_SEMANA[limite.weekday()]} {limite:%d/%m} ⏰", ""]
    por_tecnico = defaultdict(list)
    for c in cs:
        por_tecnico[c["tecnico"]].append(c)
    for tecnico, ct in sorted(por_tecnico.items(), key=lambda x: (-len(x[1]), x[0])):
        m.append(f"👤 {tecnico} ({plural(len(ct), 'gándola', 'gándolas')})")
        por_up = defaultdict(list)
        for c in ct:
            por_up[c["up"]].append(c)
        for up, cu in sorted(por_up.items(), key=lambda x: (-len(x[1]), x[0])):
            m.append(f"🌽 {up} – {cu[0]['finca']}")
            for c in sorted(cu, key=lambda c: (c["fecha"] or dt.date.max, c["t"] or 0, c["ticket"])):
                fecha = f"{c['fecha']:%d/%m} ({plural((hoy - c['fecha']).days, 'día', 'días')})" if c["fecha"] else "s/f"
                guias = " / ".join(c["guias"]) or "s/d"
                peso = f"{n(c['t'], 2)} t" if c["t"] else "peso s/d"
                m.append(f"* Ticket {c['ticket']} · {fecha} · Guía INSAI {guias} · {peso}")
        m.append("")
    m.append("Cualquier duda con algún caso me escriben. ¡Gracias! 🙌")
    return "\n".join(m)
