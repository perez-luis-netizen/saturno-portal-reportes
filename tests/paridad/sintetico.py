"""Fixtures sintéticos derivados del real, para cubrir ramas que los datos del día no tocan.

- `a`: gándolas pendientes (con y sin guía en Saturno, una de más de 80 t), UP deducida del
  contrato SAP y UP imposible de deducir ("Sin región"), UP por iniciar, 6 fincas terminadas
  ("seis"), una UP en riesgo sin lotes cerrados ("Rend. estimado"), notas por UP y motivo por ticket.
- `b`: una sola finca terminada ("Ya una finca terminó"), ningún productor en riesgo y motivo
  por defecto.
"""
import copy
import functools
import gzip
import json
import os
import tempfile

from motor.api import clave_consulta

from .legacy import FIXTURES, RAIZ

HOY = "2026-11-20"
REAL = os.path.join(FIXTURES, f"{HOY}.json.gz")
C = "742cb71b"
K_UPS = clave_consulta(dict(recurso="tabla", nombre="public.gr_v_bot_up", eq_ciclo_id=C))
K_LOTES = clave_consulta(dict(recurso="funcion", nombre="fn_cosecha_por_lote_interna", ciclo=C))
K_PNL = clave_consulta(dict(recurso="tabla", nombre="public.gr_pnl_up_resumen", eq_ciclo_id=C,
                            gte_fecha_referencia="2026-11-13"))
K_SAP = clave_consulta(dict(recurso="tabla", nombre="public.v_sap_guias", eq_ciclo_cosecha_id=C,
                            eq_situacion="RECHAZADO"))
K_SAP_TODO = clave_consulta(dict(recurso="tabla", nombre="public.v_sap_guias", eq_ciclo_cosecha_id=C))
K_REG = clave_consulta(dict(recurso="tabla", nombre="public.gr_gandola_rechazada", eq_ciclo_cosecha_id=C))
K_LC = clave_consulta(dict(recurso="tabla", nombre="saturno.lote_cosecha"))


def _k_contrato(c):
    return clave_consulta(dict(recurso="tabla", nombre="public.v_sap_guias", eq_contrato_sap=c))


def _leer():
    with gzip.open(REAL, "rt", encoding="utf-8") as f:
        fx = json.load(f)
    return {c["clave"]: c["data"] for c in fx["llamadas"]}


def _terminadas(lotes):
    por = {}
    for l in lotes:
        por.setdefault(l["up_code"], []).append(l)
    return [u for u, ls in por.items() if all(l["lote_cerrado"] for l in ls)]


def _dejar_terminadas(lotes, k):
    """Reabre el último lote de cada UP terminada salvo las primeras k."""
    for up in _terminadas(lotes)[k:]:
        [l for l in lotes if l["up_code"] == up][-1]["lote_cerrado"] = False


def _escribir(nombre, d, motivos, notas):
    tmp = tempfile.mkdtemp(prefix=f"sintetico_{nombre}_")
    ruta = os.path.join(tmp, f"{nombre}.json.gz")
    with gzip.open(ruta, "wt", encoding="utf-8") as f:
        json.dump({"hoy": HOY, "llamadas": [{"clave": k, "data": v} for k, v in d.items()]}, f, ensure_ascii=False)
    rm, rn = os.path.join(tmp, "motivos.json"), os.path.join(tmp, "notas.json")
    json.dump(motivos, open(rm, "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(notas, open(rn, "w", encoding="utf-8"), ensure_ascii=False)
    return {"fixture": ruta, "hoy": HOY, "motivos": rm, "notas": rn}


@functools.lru_cache(maxsize=None)
def caso_a():
    d = copy.deepcopy(_leer())
    sap, reg, lc = d[K_SAP], d[K_REG], d[K_LC]
    tickets = list(dict.fromkeys(r["ticket_sap"] for r in sap))[:3]
    t1, t2, t3 = tickets
    d[K_REG] = [r for r in reg if r.get("ticket_sap") not in tickets]  # quedan pendientes
    base = next(r for r in lc if (r.get("unidad_produccion_v") or "").endswith(C))
    # t2 > 80 t en Saturno (regla de tolva): se suma una carga a la guía con la que ya cruza
    g2 = next(r["guia_insai"] for r in sap if r["ticket_sap"] == t2)
    guia2 = next(r["guia_cosecha"] for r in lc if (r.get("unidad_produccion_v") or "").endswith(C)
                 and (r.get("guia_cosecha") or "").endswith(g2))
    lc.append({**base, "guia_cosecha": guia2, "tolva_numero": "5", "tolva_capacidad": "10"})
    for r in sap:
        if r["ticket_sap"] == t3:  # sin guía en Saturno: 0 t
            r["guia_insai"] = "000000000000"
    for r in sap:
        if r["ticket_sap"] == t2:
            r["peso_neto"] = 31.5
        if r["ticket_sap"] == t1:  # UP deducible por contrato
            c = r["contrato_sap"]
            d[_k_contrato(c)] = [x for x in d[K_SAP_TODO] if x["contrato_sap"] == c] or [{"up_code": r["up_code"]}]
            r["up_code"] = None
        if r["ticket_sap"] == t3:  # contrato con dos UP: no se puede deducir
            r["up_code"], r["contrato_sap"] = None, "SINTETICO-1"
    d[_k_contrato("SINTETICO-1")] = [{"up_code": "G01"}, {"up_code": "P02"}]

    for u in d[K_UPS]:
        if u["codigo_up"] in ("G22", "P16"):
            u["ha_cosechadas"], u["inicio_cosecha"] = 0, False
    lotes = d[K_LOTES]
    _dejar_terminadas(lotes, 6)
    for l in lotes:
        if l["up_code"] == "G05":
            l["lote_cerrado"] = False
    for r in d[K_PNL]:
        if r["codigo_up"] == "G05":
            r["costo_total_real"] *= 2
    motivos = json.load(open(os.path.join(RAIZ, "legacy/datos/motivos_rechazo.json"), encoding="utf-8"))
    motivos["por_ticket"] = {t1: "Humedad"}
    return _escribir("a", d, motivos, {"G03": "Nota de prueba", "G05": "Sin lotes cerrados"})


@functools.lru_cache(maxsize=None)
def caso_b():
    d = copy.deepcopy(_leer())
    _dejar_terminadas(d[K_LOTES], 1)
    for r in d[K_PNL]:
        r["costo_total_real"] = 1.0
    return _escribir("b", d, {"por_up": {"G20": "Aflatoxina"}, "por_ticket": {}, "por_defecto": "Granos partidos"}, {})


def caso_real():
    return {"fixture": REAL, "hoy": HOY,
            "motivos": os.path.join(RAIZ, "legacy/datos/motivos_rechazo.json"),
            "notas": os.path.join(RAIZ, "legacy/datos/notas_up.json")}
