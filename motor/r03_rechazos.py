"""R03 — Gándolas rechazadas. Port de `legacy/scripts/reporte_rechazos.py`.

`motivos` tiene el formato de `motivos_rechazo.json`:
{"por_up": {"G14": "..."}, "por_ticket": {"0000937755": "..."}, "por_defecto": null}.
"""
from __future__ import annotations

import datetime as dt
from collections import defaultdict

from .formato import n, pct
from .opciones import Opciones

UMBRAL_TOLVA_T = 80  # más de esto en Saturno = tolva mal cargada (regla legacy)


def comprador(c: str | None) -> str:
    """Unifica variantes del nombre del comprador (SILOS EL SOCORRO C.A = SILOS EL SOCORRO, etc.)."""
    k = " ".join((c or "Sin comprador").upper().replace(".", " ").replace(",", " ").replace("-", " ").split())
    for suf in (" C A", " CA"):
        if k.endswith(suf):
            k = k[: -len(suf)]
    return {"AGROPA": "AGROPACA", "AGROP": "AGROP CA"}.get(k, k)


def _gandola(n_: int) -> str:
    return "gándola" if n_ == 1 else "gándolas"


def _clave(r: dict) -> str:
    return "T" + r["ticket_sap"] if r.get("ticket_sap") else "G" + (r.get("gr_grupo_id") or r["id"])


def _sin_fusionadas(registros: list[dict]) -> tuple[list[dict], dict[str, str]]:
    """Quita los registros fusionados (absorbidos) o quitados en grAIn.

    Al fusionar, el registro absorbido queda en el mismo `gr_grupo_id` que el principal y el
    peso final lo suman los registros no fusionados del grupo. Si el absorbido traía el ticket
    SAP, ese ticket pasa a la gándola del grupo (si no, el ticket quedaría como "pendiente").
    """
    vigentes = [r for r in registros if not r.get("gr_fusionada_en") and not r.get("gr_quitada_at")]
    por_id = {r["id"]: r for r in registros}
    alias = {}
    for r in registros:
        if r.get("gr_fusionada_en") and not r.get("gr_quitada_at") and r.get("ticket_sap"):
            destino = next((v for v in vigentes if r.get("gr_grupo_id") and v.get("gr_grupo_id") == r["gr_grupo_id"]),
                           por_id.get(r["gr_fusionada_en"]))
            if destino is not None and _clave(destino) != "T" + r["ticket_sap"]:
                alias["T" + r["ticket_sap"]] = _clave(destino)
    return vigentes, alias


def gandolas(datos: dict, op: Opciones = Opciones(), motivos: dict | None = None) -> list[dict]:
    """Arma la lista de gándolas rechazadas (misma lógica y mismo orden que el legacy)."""
    mot = {"por_up": {}, "por_ticket": {}, "por_defecto": None}
    mot.update(motivos or {})
    ups = {u["codigo_up"]: u for u in datos["ups"]}
    sap = [dict(r) for r in datos["sap"]]  # copia: se completa la UP sin tocar los datos de entrada
    reg = datos["registros"]
    alias = {}  # ticket de un registro absorbido por fusión -> clave de la gándola que lo absorbió
    if op.r03_excluir_fusionadas:
        reg, alias = _sin_fusionadas(reg)

    sat = {}  # guía Saturno -> [toneladas, {lotes}]
    for r in datos["lote_cosecha"]:
        g = r.get("guia_cosecha")
        if not g or not (r.get("unidad_produccion_v") or "").endswith(op.ciclo):
            continue
        t = float(r.get("tolva_numero") or 0) * float(r.get("tolva_capacidad") or 0)
        s = sat.setdefault(g, [0.0, set()])
        s[0] += t
        s[1].add((r.get("lote_id") or "")[:3])

    def guia_saturno(g):
        if not g:
            return None
        if g in sat:
            return g
        for k in sat:
            if k.endswith(g):
                return k
        return None

    for r in sap:
        if not r.get("up_code") and r.get("contrato_sap"):
            ucs = {x.get("up_code") for x in datos["sap_por_contrato"].get(r["contrato_sap"], [])} - {None}
            if len(ucs) == 1:
                r["up_code"] = ucs.pop()

    gs_ = {}
    for r in sap:
        k = alias.get("T" + r["ticket_sap"], "T" + r["ticket_sap"])
        gd = gs_.setdefault(k, {"up": r["up_code"], "ticket": r["ticket_sap"], "fecha": r["fecha_entrega"],
                                "guias": set(), "registros": []})
        gd["neto_sap"] = r.get("peso_neto") or gd.get("neto_sap")
        g = guia_saturno(r.get("guia_insai"))
        if g:
            gd["guias"].add(g)
    for r in reg:
        k = _clave(r)
        gd = gs_.setdefault(k, {"up": r["up_code"], "ticket": r.get("ticket_sap"),
                                "fecha": (r.get("registrado_at") or "")[:10], "guias": set(), "registros": []})
        gd["registros"].append(r)
        g = guia_saturno(r.get("guia_cosecha"))
        if g:
            gd["guias"].add(g)

    for gd in gs_.values():
        gd["lotes"] = sorted({l for g in gd["guias"] for l in sat[g][1]})
        if gd["registros"]:
            gd["estado"] = "vendida"
            gd["t"] = sum(r["peso_rechazado_t"] or 0 for r in gd["registros"])
            gd["comprador"] = gd["registros"][0].get("comprador") or "Sin comprador"
            gd["con_precio"] = all(r.get("precio_usd_t") for r in gd["registros"])
        else:
            gd["estado"] = "pendiente"
            gd["t"] = sum(sat[g][0] for g in gd["guias"])
            if gd["t"] > UMBRAL_TOLVA_T and not op.r03_peso_saturno_sin_corregir:
                gd["t"] = gd.get("neto_sap") or 0
        gd["region"] = (ups.get(gd["up"]) or {}).get("region_cosecha") or "Sin región"
        gd["motivo"] = (mot["por_ticket"].get(gd["ticket"] or "") or mot["por_up"].get(gd["up"])
                        or mot.get("por_defecto") or "Por confirmar")
    return list(gs_.values())


def texto(datos: dict, hoy: dt.date, op: Opciones = Opciones(), motivos: dict | None = None) -> str:
    ups = {u["codigo_up"]: u for u in datos["ups"]}
    G = gandolas(datos, op, motivos)
    tot_n, tot_t = len(G), sum(g["t"] for g in G)
    m = ["🚛 *REPORTE DE GÁNDOLAS RECHAZADAS*", f"(Actualizado al {hoy:%d/%m/%Y})", "",
         "📍 *1. Rechazos por Región y UP*", ""]
    for region in ("Oriente", "Occidente", "Sin región"):
        gr = [g for g in G if g["region"] == region]
        if not gr:
            continue
        t = sum(g["t"] for g in gr)
        m.append(f"*{region}: {len(gr)} gándolas ({pct(len(gr), tot_n)}) | {n(t, 2)} t*")
        por_up = defaultdict(list)
        for g in gr:
            por_up[g["up"]].append(g)
        for up, gs in sorted(por_up.items(), key=lambda x: -sum(g["t"] for g in x[1])):
            finca = (ups.get(up) or {}).get("finca", "")
            pend = sum(1 for g in gs if g["estado"] == "pendiente")
            extra = f" · {pend} por registrar" if pend else ""
            m.append(f"• UP {up} ({finca}): {len(gs)} {_gandola(len(gs))} ({n(sum(g['t'] for g in gs), 2)} t){extra}")
        m.append("")
    vend = [g for g in G if g["estado"] == "vendida"]
    pend = [g for g in G if g["estado"] == "pendiente"]
    m += [f"🔹 *Total: {tot_n} gándolas | {n(tot_t, 2)} t* ({len(vend)} vendidas / {len(pend)} pendientes por registro)", "",
          "📋 *2. Desglose por Estatus*", ""]
    if pend:
        dias = [(hoy - dt.date.fromisoformat(g["fecha"])).days for g in pend if g["fecha"]]
        m += [f"⏳ *Pendiente por Registrar: {len(pend)} gándolas ({pct(len(pend), tot_n)}) | "
              f"~{n(sum(g['t'] for g in pend), 2)} t estimadas (Saturno) | "
              f"{n(sum(dias) / len(dias), 1) if dias else '-'} días prom. sin venta*"]
        for g in sorted(pend, key=lambda g: g["fecha"] or "9999-12-31"):
            f = f"{dt.date.fromisoformat(g['fecha']):%d/%m}" if g["fecha"] else "s/f"
            m.append(f"• {g['up']} · ticket {g['ticket']} · {f} · ~{n(g['t'], 2)} t")
        m += ["📝 _Observación: el tonelaje no entra al P&L hasta concretar la venta._", ""]
    sin_precio = [g for g in vend if not g["con_precio"]]
    m.append(f"✍️ *Registrada / Vendida: {len(vend)} gándolas ({pct(len(vend), tot_n)}) | {n(sum(g['t'] for g in vend), 2)} t*"
             + (f" · {len(sin_precio)} sin precio" if sin_precio else ""))
    por_comp = defaultdict(list)
    for g in vend:
        por_comp[comprador(g["comprador"])].append(g)
    for comp, gs in sorted(por_comp.items(), key=lambda x: -sum(g["t"] for g in x[1])):
        ups_c = sorted({g["up"] for g in gs})
        m.append(f"• {comp}: {len(gs)} {_gandola(len(gs))} ({n(sum(g['t'] for g in gs), 2)} t) – {', '.join(ups_c)}")
    m += ["", "🧪 *3. Motivos de Rechazo*", ""]
    for titulo, gs in [("General", G)] + [(r, [g for g in G if g["region"] == r]) for r in ("Oriente", "Occidente")]:
        if not gs:
            continue
        t = sum(g["t"] for g in gs)
        m.append(f"*{titulo}: {len(gs)} gándolas | {n(t, 2)} t*")
        mot = defaultdict(list)
        for g in gs:
            mot[g["motivo"]].append(g)
        for mo, x in sorted(mot.items(), key=lambda x: (x[0] == "Por confirmar", -len(x[1]))):
            tt = sum(g["t"] for g in x)
            m.append(f"• {mo}: {len(x)} {_gandola(len(x))} ({pct(len(x), len(gs))}) | {n(tt, 2)} t ({pct(tt, t)})")
        m.append("")
    return "\n".join(m).rstrip()
