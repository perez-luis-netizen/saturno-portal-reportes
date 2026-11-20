"""Reporte de gándolas rechazadas (grAIn) para WhatsApp.

Una gándola rechazada es un ticket SAP en situación RECHAZADO, o un registro del módulo de
gándolas rechazadas de grAIn (agrupado por gr_grupo_id). Si el registro tiene el ticket SAP,
se une con ese ticket.
- Registrada / vendida: tiene registro en grAIn (peso = peso registrado).
- Pendiente por registrar: solo está en SAP (peso estimado = toneladas de Saturno de sus guías;
  si Saturno da más de 80 t, la tolva está mal cargada y se usa el peso neto de SAP).
- Si el ticket SAP no trae UP (guía no está en Saturno), se toma la UP de su contrato SAP.

Los motivos de rechazo no están en grAIn: se leen de motivos_rechazo.json (junto a este script).
Formato: {"por_up": {"G14": "Granos dañados totales"}, "por_ticket": {"0000937755": "..."},
          "por_defecto": "Aflatoxina"}. Lo que no esté en el archivo sale como "Por confirmar".

Uso: python3 reporte_rechazos.py [carpeta_salida] [ciclo]
"""
import json, os, sys, urllib.parse, urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

BASE = os.environ.get("GRAIN_API_URL",
                      "https://nwouogywyofnvxsgjttd.supabase.co/functions/v1/estimaciones-export")
KEY = os.environ["GRAIN_API_KEY"]
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
CICLO = sys.argv[2] if len(sys.argv) > 2 else "742cb71b"
HOY = datetime.now(timezone(timedelta(hours=-4))).date()  # hora de Venezuela
MOTIVOS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "motivos_rechazo.json")


def api(**params):
    filas, offset = [], 0
    while True:
        q = urllib.parse.urlencode({**params, "limit": 2000, "offset": offset})
        req = urllib.request.Request(f"{BASE}?{q}", headers={"x-api-key": KEY})
        with urllib.request.urlopen(req, timeout=60) as r:
            p = json.load(r)
        if not p.get("ok"):
            raise SystemExit(f"Error de la API: {p}")
        filas += p["data"]
        if not p.get("hay_mas"):
            return filas
        offset += 2000


def n(x, d=2):
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(a, b):
    return n(100 * a / b, 1) + "%" if b else "0%"


def comprador(c):
    """Unifica variantes del nombre del comprador (SILOS EL SOCORRO C.A = SILOS EL SOCORRO, etc.)."""
    k = " ".join((c or "Sin comprador").upper().replace(".", " ").replace(",", " ").replace("-", " ").split())
    for suf in (" C A", " CA"):
        if k.endswith(suf):
            k = k[: -len(suf)]
    return {"AGROPA": "AGROPACA", "AGROP": "AGROP CA"}.get(k, k)


motivos = {"por_up": {}, "por_ticket": {}, "por_defecto": None}
if os.path.exists(MOTIVOS_PATH):
    motivos.update(json.load(open(MOTIVOS_PATH, encoding="utf-8")))

ups = {u["codigo_up"]: u for u in api(recurso="tabla", nombre="public.gr_v_bot_up", eq_ciclo_id=CICLO)}
sap = api(recurso="tabla", nombre="public.v_sap_guias", eq_ciclo_cosecha_id=CICLO, eq_situacion="RECHAZADO")
reg = api(recurso="tabla", nombre="public.gr_gandola_rechazada", eq_ciclo_cosecha_id=CICLO)
lc = api(recurso="tabla", nombre="saturno.lote_cosecha")

# toneladas Saturno y lote por guía
sat = {}
for r in lc:
    g = r.get("guia_cosecha")
    if not g or not (r.get("unidad_produccion_v") or "").endswith(CICLO):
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


# UP faltante (guía no está en Saturno): se toma del contrato SAP
for r in sap:
    if not r.get("up_code") and r.get("contrato_sap"):
        ucs = {x.get("up_code") for x in api(recurso="tabla", nombre="public.v_sap_guias",
                                              eq_contrato_sap=r["contrato_sap"])} - {None}
        if len(ucs) == 1:
            r["up_code"] = ucs.pop()

gandolas = {}  # clave -> dict
for r in sap:
    k = "T" + r["ticket_sap"]
    gd = gandolas.setdefault(k, {"up": r["up_code"], "ticket": r["ticket_sap"], "fecha": r["fecha_entrega"],
                                "guias": set(), "registros": []})
    gd["neto_sap"] = r.get("peso_neto") or gd.get("neto_sap")
    gs = guia_saturno(r.get("guia_insai"))
    if gs:
        gd["guias"].add(gs)
for r in reg:
    k = "T" + r["ticket_sap"] if r.get("ticket_sap") else "G" + (r.get("gr_grupo_id") or r["id"])
    gd = gandolas.setdefault(k, {"up": r["up_code"], "ticket": r.get("ticket_sap"),
                                "fecha": (r.get("registrado_at") or "")[:10], "guias": set(), "registros": []})
    gd["registros"].append(r)
    gs = guia_saturno(r.get("guia_cosecha"))
    if gs:
        gd["guias"].add(gs)

for gd in gandolas.values():
    gd["lotes"] = sorted({l for g in gd["guias"] for l in sat[g][1]})
    if gd["registros"]:
        gd["estado"] = "vendida"
        gd["t"] = sum(r["peso_rechazado_t"] or 0 for r in gd["registros"])
        gd["comprador"] = gd["registros"][0].get("comprador") or "Sin comprador"
        gd["con_precio"] = all(r.get("precio_usd_t") for r in gd["registros"])
    else:
        gd["estado"] = "pendiente"
        gd["t"] = sum(sat[g][0] for g in gd["guias"])
        if gd["t"] > 80:  # tolvas mal cargadas en Saturno: se usa el peso neto de SAP
            gd["t"] = gd.get("neto_sap") or 0
    gd["region"] = (ups.get(gd["up"]) or {}).get("region_cosecha") or "Sin región"
    gd["motivo"] = (motivos["por_ticket"].get(gd["ticket"] or "") or motivos["por_up"].get(gd["up"])
                    or motivos.get("por_defecto") or "Por confirmar")

G = list(gandolas.values())
tot_n, tot_t = len(G), sum(g["t"] for g in G)
m = ["🚛 *REPORTE DE GÁNDOLAS RECHAZADAS*", f"(Actualizado al {HOY:%d/%m/%Y})", "",
     "📍 *1. Rechazos por Región y UP*", ""]
for region in ("Oriente", "Occidente", "Sin región"):
    gr = [g for g in G if g["region"] == region]
    if not gr:
        continue
    t = sum(g["t"] for g in gr)
    m.append(f"*{region}: {len(gr)} gándolas ({pct(len(gr), tot_n)}) | {n(t)} t*")
    por_up = defaultdict(list)
    for g in gr:
        por_up[g["up"]].append(g)
    for up, gs in sorted(por_up.items(), key=lambda x: -sum(g["t"] for g in x[1])):
        finca = (ups.get(up) or {}).get("finca", "")
        pend = sum(1 for g in gs if g["estado"] == "pendiente")
        extra = f" · {pend} por registrar" if pend else ""
        m.append(f"• UP {up} ({finca}): {len(gs)} {'gándola' if len(gs) == 1 else 'gándolas'} "
                 f"({n(sum(g['t'] for g in gs))} t){extra}")
    m.append("")
vend = [g for g in G if g["estado"] == "vendida"]
pend = [g for g in G if g["estado"] == "pendiente"]
m += [f"🔹 *Total: {tot_n} gándolas | {n(tot_t)} t* ({len(vend)} vendidas / {len(pend)} pendientes por registro)", "",
      "📋 *2. Desglose por Estatus*", ""]
if pend:
    dias = [(HOY - date.fromisoformat(g["fecha"])).days for g in pend if g["fecha"]]
    m += [f"⏳ *Pendiente por Registrar: {len(pend)} gándolas ({pct(len(pend), tot_n)}) | ~{n(sum(g['t'] for g in pend))} t "
          f"estimadas (Saturno) | {n(sum(dias) / len(dias), 1) if dias else '-'} días prom. sin venta*"]
    for g in sorted(pend, key=lambda g: g["fecha"]):
        m.append(f"• {g['up']} · ticket {g['ticket']} · {date.fromisoformat(g['fecha']):%d/%m} · ~{n(g['t'])} t")
    m += ["📝 _Observación: el tonelaje no entra al P&L hasta concretar la venta._", ""]
sin_precio = [g for g in vend if not g["con_precio"]]
m.append(f"✍️ *Registrada / Vendida: {len(vend)} gándolas ({pct(len(vend), tot_n)}) | {n(sum(g['t'] for g in vend))} t*"
         + (f" · {len(sin_precio)} sin precio" if sin_precio else ""))
por_comp = defaultdict(list)
for g in vend:
    por_comp[comprador(g["comprador"])].append(g)
for comp, gs in sorted(por_comp.items(), key=lambda x: -sum(g["t"] for g in x[1])):
    ups_c = sorted({g["up"] for g in gs})
    m.append(f"• {comp}: {len(gs)} {'gándola' if len(gs) == 1 else 'gándolas'} ({n(sum(g['t'] for g in gs))} t) – {', '.join(ups_c)}")
m += ["", "🧪 *3. Motivos de Rechazo*", ""]
for titulo, gs in [("General", G)] + [(r, [g for g in G if g["region"] == r]) for r in ("Oriente", "Occidente")]:
    if not gs:
        continue
    t = sum(g["t"] for g in gs)
    m.append(f"*{titulo}: {len(gs)} gándolas | {n(t)} t*")
    mot = defaultdict(list)
    for g in gs:
        mot[g["motivo"]].append(g)
    for mo, x in sorted(mot.items(), key=lambda x: (x[0] == "Por confirmar", -len(x[1]))):
        tt = sum(g["t"] for g in x)
        m.append(f"• {mo}: {len(x)} {'gándola' if len(x) == 1 else 'gándolas'} ({pct(len(x), len(gs))}) | {n(tt)} t ({pct(tt, t)})")
    m.append("")
texto = "\n".join(m).rstrip()

os.makedirs(OUT, exist_ok=True)
ruta = os.path.join(OUT, f"reporte_rechazos_{HOY:%Y-%m-%d}.txt")
with open(ruta, "w", encoding="utf-8") as f:
    f.write(texto + "\n")
print(texto)
print(f"\nArchivo: {ruta}")
