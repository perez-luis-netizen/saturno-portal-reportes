"""Estatus diario de cosecha (grAIn) para enviar por WhatsApp.

Lee la API de lectura de grAIn (GRAIN_API_KEY y, si existe, GRAIN_API_URL) y genera:
  - estatus_cosecha_<fecha>.txt  : mensaje con formato de WhatsApp
  - estatus_cosecha_<fecha>.png  : gráfico de rendimiento y avance por finca, agrupado por estado

Uso: python3 estatus_cosecha.py [carpeta_salida] [ciclo]
"""
import json, os, sys, urllib.parse, urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone

BASE = os.environ.get("GRAIN_API_URL",
                      "https://nwouogywyofnvxsgjttd.supabase.co/functions/v1/estimaciones-export")
KEY = os.environ["GRAIN_API_KEY"]
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
CICLO = sys.argv[2] if len(sys.argv) > 2 else "742cb71b"
HOY = datetime.now(timezone(timedelta(hours=-4))).date()  # hora de Venezuela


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


def n(x, d=1):
    """Número con formato venezolano: 2.687,11"""
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def rend_sap(lotes):
    """t/ha ponderado: t SAP / ha usadas por grAIn, en lotes cerrados con rendimiento SAP."""
    ls = [l for l in lotes if l["lote_cerrado"] and l.get("rendimiento_sap_kg_ha") and l.get("ton_sap_a_pagar")]
    if not ls:
        return None, 0
    ton = sum(l["ton_sap_a_pagar"] for l in ls)
    ha = sum(l["ton_sap_a_pagar"] * 1000 / l["rendimiento_sap_kg_ha"] for l in ls)
    return ton / ha, ha


ups = api(recurso="tabla", nombre="public.gr_v_bot_up", eq_ciclo_id=CICLO)
lotes = api(recurso="funcion", nombre="fn_cosecha_por_lote_interna", ciclo=CICLO)
por_up = defaultdict(list)
for l in lotes:
    por_up[l["up_code"]].append(l)

sem = sum(u["ha_sembradas"] or 0 for u in ups)
cos = sum(u["ha_cosechadas"] or 0 for u in ups)
reg = defaultdict(lambda: [0.0, 0.0])
for u in ups:
    r = reg[u["region_cosecha"] or "Sin región"]
    r[0] += u["ha_cosechadas"] or 0
    r[1] += u["ha_sembradas"] or 0
rend_total, _ = rend_sap(lotes)

terminadas = []
for u in ups:
    ls = por_up.get(u["codigo_up"], [])
    if ls and all(l["lote_cerrado"] for l in ls):
        rt, _ = rend_sap(ls)
        terminadas.append((u["finca"], rt, u["ha_sembradas"] or 0))
terminadas.sort(key=lambda t: -(t[1] or 0))

NUM = {1: "una", 2: "dos", 3: "tres", 4: "cuatro", 5: "cinco", 6: "seis", 7: "siete", 8: "ocho", 9: "nueve", 10: "diez"}
m = ["*ESTATUS DIARIO DE COSECHA* 🗓️", f"Fecha: {HOY:%d/%m/%Y}", "", "🌾 *Cosecha y Avance*", "",
     f"Total cosechado: {n(cos, 2)} ha, {n(100 * cos / sem, 1)}%", ""]
for nombre in ("Oriente", "Occidente"):
    if nombre in reg:
        c, s = reg[nombre]
        m.append(f"• *{nombre}:* {n(c)} ha ({round(100 * c / s)}%)")
m += ["", f"Rendimiento Actual de lotes cerrados: *{n(rend_total, 2)} ton/ha*"]
if terminadas:
    k = len(terminadas)
    cuantas = NUM.get(k, str(k))
    m += ["", f"📌*Nota:* {'Ya ' + cuantas + ' fincas terminaron' if k > 1 else 'Ya una finca terminó'} "
              f"de cosechar todos sus lotes al 100%", ""]
    for finca, rt, ha in terminadas:
        m.append(f"• *{finca}:* Rendimiento *{n(rt, 2) if rt else 's/d'}* en {n(ha, 0)} ha")
texto = "\n".join(m)

os.makedirs(OUT, exist_ok=True)
base = os.path.join(OUT, f"estatus_cosecha_{HOY:%Y-%m-%d}")
with open(base + ".txt", "w", encoding="utf-8") as f:
    f.write(texto + "\n")

# ---- Gráfico: rendimiento SAP de lotes cerrados por finca, agrupado y coloreado por estado
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    ORDEN = ["Guárico", "Portuguesa", "Yaracuy", "Sur de Aragua", "Lara", "Barinas", "Cojedes"]
    COL = {"Guárico": "#2a78d6", "Portuguesa": "#eb6834", "Yaracuy": "#1baf7a", "Sur de Aragua": "#eba300",
           "Lara": "#e87ca0", "Barinas": "#008a00", "Cojedes": "#6750d6"}
    por_estado = defaultdict(list)
    for u in ups:
        por_estado[u["estado"] or "Sin estado"].append(u)
    estados = [e for e in ORDEN if e in por_estado] + sorted(e for e in por_estado if e not in ORDEN)

    filas, grupos = [], []
    for e in estados:
        ini = len(filas)
        for u in sorted(por_estado[e], key=lambda u: (u["finca"] or u["codigo_up"]).lower()):
            rt, _ = rend_sap(por_up.get(u["codigo_up"], []))
            pct = 100 * (u["ha_cosechadas"] or 0) / u["ha_sembradas"] if u["ha_sembradas"] else 0
            filas.append((e, u["finca"] or u["codigo_up"], rt, min(pct, 100)))
        re_, _ = rend_sap([l for u in por_estado[e] for l in por_up.get(u["codigo_up"], [])])
        grupos.append((e, ini, len(filas) - 1, re_, len(por_estado[e])))

    fig, ax = plt.subplots(figsize=(14, 6.2), dpi=150)
    fig.patch.set_facecolor("#faf8f2"); ax.set_facecolor("#faf8f2")
    x = range(len(filas))
    vals = [f[2] or 0 for f in filas]
    ax.bar(x, vals, color=[COL.get(f[0], "#888") for f in filas], width=0.8)
    for i, f in enumerate(filas):
        if f[2]:
            ax.text(i, f[2] + 0.08, n(f[2], 2), ha="center", va="bottom", fontsize=6.5, fontweight="bold")
    top = max(vals + [1]) * 1.3
    ax.set_ylim(0, top)
    ax.set_xlim(-1.5, len(filas) - 0.5)
    for i, f in enumerate(filas):
        ax.text(i, top * 1.04, f"{f[3]:.0f}%", ha="center", va="bottom", fontsize=6.5, color="#333")
    ax.text(-1.5, top * 1.04, "% cosechado", ha="right", va="bottom", fontsize=7, color="#333")
    yb = top * 0.95
    for e, a, b, re_, k in grupos:
        c = COL.get(e, "#888")
        ax.plot([a - 0.4, b + 0.4], [yb, yb], color=c, lw=2.5, solid_capstyle="round")
        if k >= 4:
            ax.text((a + b) / 2, yb + top * 0.015, f"{e} · {n(re_, 2) if re_ else 's/d'} t/ha ({k} UP)",
                    ha="center", va="bottom", fontsize=7, fontweight="bold")
        if b < len(filas) - 1:
            ax.axvline(b + 0.5, color="#ccc8b8", lw=0.8, zorder=0)
    ax.set_xticks(list(x)); ax.set_xticklabels([f[1] for f in filas], rotation=90, fontsize=7)
    ax.set_ylabel("Rendimiento SAP lotes cerrados (t/ha)", fontsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", labelsize=7)
    fig.legend(handles=[Patch(color=COL.get(e, "#888"), label=f"{e} · {n(re_, 2) if re_ else 's/d'} t/ha ({k} UP)")
                       for e, a, b, re_, k in grupos],
              fontsize=7, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 0.005), ncol=4)
    ax.set_title(f"Rendimiento y avance de cosecha por finca · {HOY:%d/%m/%Y}  ·  Total {n(rend_total, 2)} t/ha",
                 fontsize=9, loc="left", pad=22)
    fig.subplots_adjust(left=0.06, right=0.99, top=0.86, bottom=0.36)
    fig.savefig(base + ".png", facecolor=fig.get_facecolor(), bbox_inches="tight")
except ImportError:
    print("matplotlib no está instalado: se generó solo el texto.", file=sys.stderr)

print(texto)
print(f"\nArchivos: {base}.txt / {base}.png")
