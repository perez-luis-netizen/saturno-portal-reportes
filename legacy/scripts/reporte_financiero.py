"""Reporte agrícola y financiero (grAIn) para WhatsApp.

1. Estado de cosecha por UP: finalizadas (todos los lotes cerrados), en proceso y por iniciar.
2. Productores en riesgo de pérdida: costo real del P&L vs. producción proyectada x precio de coqueo.
   Rendimiento: SAP de lotes cerrados (t SAP / ha usadas por grAIn); si la UP no tiene lotes
   cerrados, el estimado. Notas opcionales por UP en notas_up.json ({"G03": "texto"}).

Uso: python3 reporte_financiero.py [carpeta_salida] [ciclo] [precio_usd_t]
"""
import json, os, sys, urllib.parse, urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone

BASE = os.environ.get("GRAIN_API_URL",
                      "https://nwouogywyofnvxsgjttd.supabase.co/functions/v1/estimaciones-export")
KEY = os.environ["GRAIN_API_KEY"]
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
CICLO = sys.argv[2] if len(sys.argv) > 2 else "742cb71b"
PRECIO = float(sys.argv[3]) if len(sys.argv) > 3 else 340.0  # USD/t coqueo
UMBRAL_ROJO = 10000  # pérdida proyectada (USD) a partir de la cual se marca en rojo
UMBRAL_NOMBRE = 70   # % de avance a partir del cual se muestra el nombre de la finca
MENCIONES = "@Ma Valentina Rodriguez EP @Wladimir Manrique EP"
HOY = datetime.now(timezone(timedelta(hours=-4))).date()  # hora de Venezuela
NOTAS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notas_up.json")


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


def n(x, d=0):
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


notas = json.load(open(NOTAS_PATH, encoding="utf-8")) if os.path.exists(NOTAS_PATH) else {}
ups = {u["codigo_up"]: u for u in api(recurso="tabla", nombre="public.gr_v_bot_up", eq_ciclo_id=CICLO)}
lotes = api(recurso="funcion", nombre="fn_cosecha_por_lote_interna", ciclo=CICLO)
estim = {e["unidad_produccion_id"].split("-")[0]: e
         for e in api(recurso="tabla", nombre="public.gr_v_estimacion_up", eq_ciclo_id=CICLO)}
desde = (HOY - timedelta(days=7)).isoformat()
pnl = {}
for r in api(recurso="tabla", nombre="public.gr_pnl_up_resumen", eq_ciclo_id=CICLO, gte_fecha_referencia=desde):
    if r["codigo_up"] not in pnl or r["fecha_referencia"] > pnl[r["codigo_up"]]["fecha_referencia"]:
        pnl[r["codigo_up"]] = r
corte = max(r["fecha_referencia"] for r in pnl.values())

por_up = defaultdict(list)
for l in lotes:
    por_up[l["up_code"]].append(l)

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
    equilibrio = costo / ha / PRECIO
    resultado = (rend - equilibrio) * ha * PRECIO
    if resultado < 0:
        riesgo.append((resultado, code, u, rend, equilibrio, etiqueta))
riesgo.sort(key=lambda t: t[0])

m = ["📊 *REPORTE AGRÍCOLA Y FINANCIERO - CICLO 2026* 📅", f"Fecha de corte: {datetime.fromisoformat(corte):%d/%m/%Y}", "",
     f"🌾 *1. ESTADO DE COSECHA DE UP ({len(ups)} FINCAS)*", "",
     f"✅ *Finalizaron cosecha ({len(fin)} UP):*"] + [f"• {x}" for x in fin] + ["",
     f"🚜 *En proceso de cosecha ({len(proceso)} UP):*",
     " · ".join(f"{c} {f} {p}%" if p >= UMBRAL_NOMBRE else f"{c} {p}%" for c, f, p in proceso), ""]
if iniciar:
    m += [f"⏳ *Por iniciar cosecha ({len(iniciar)} UP):*", " · ".join(iniciar), ""]
else:
    m += ["✅ *Todas las UP ya iniciaron cosecha*", ""]
m += [f"⚠️ *2. PRODUCTORES EN RIESGO DE PÉRDIDA* (Cálculo sobre costo real P&L vs. proyección por coqueo a "
      f"${n(PRECIO)}/t; rendimiento SAP de lotes cerrados o, si no hay, estimado) {MENCIONES}", ""]
for resultado, code, u, rend, eq, etiqueta in riesgo:
    icono = "🔴" if -resultado >= UMBRAL_ROJO else "🟠"
    m += [f"{icono} *{u['productor']}* | {u['finca']} ({code})",
          f"• {etiqueta}: {n(rend, 2)} t/ha vs. Pto. equilibrio: {n(eq, 2)} t/ha",
          f"• Pérdida proyectada: *-${n(-resultado)} USD*"]
    if notas.get(code):
        m.append(f"• _{notas[code]}_")
    m.append("")
if not riesgo:
    m.append("Ningún productor con pérdida proyectada. ✅")
texto = "\n".join(m).rstrip()

os.makedirs(OUT, exist_ok=True)
ruta = os.path.join(OUT, f"reporte_financiero_{HOY:%Y-%m-%d}.txt")
with open(ruta, "w", encoding="utf-8") as f:
    f.write(texto + "\n")
print(texto)
print(f"\nArchivo: {ruta}")
