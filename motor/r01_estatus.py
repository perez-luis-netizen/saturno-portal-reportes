"""R01 — Estatus diario de cosecha (texto + PNG). Port de `legacy/scripts/estatus_cosecha.py`."""
from __future__ import annotations

import datetime as dt
import io
from collections import defaultdict

from .formato import NUMEROS, n
from .opciones import Opciones
from .reglas import DatosInsuficientes, lotes_por_up, lotes_programa, rend_sap

ORDEN_ESTADOS = ["Guárico", "Portuguesa", "Yaracuy", "Sur de Aragua", "Lara", "Barinas", "Cojedes"]
COLORES = {"Guárico": "#2a78d6", "Portuguesa": "#eb6834", "Yaracuy": "#1baf7a", "Sur de Aragua": "#eba300",
           "Lara": "#e87ca0", "Barinas": "#008a00", "Cojedes": "#6750d6"}


def _rend_txt(r: float | None) -> str:
    return n(r, 2) if r else "s/d"


def texto(datos: dict, hoy: dt.date, op: Opciones = Opciones()) -> str:
    ups, lotes = datos["ups"], datos["lotes"]
    prog = lotes_programa(lotes, op)
    por_up = lotes_por_up(lotes, op)

    sem = sum(u["ha_sembradas"] or 0 for u in ups)
    cos = sum(u["ha_cosechadas"] or 0 for u in ups)
    if not sem:
        raise DatosInsuficientes("Las UP del ciclo no tienen hectáreas sembradas: no se puede calcular el avance.")
    reg = defaultdict(lambda: [0.0, 0.0])
    for u in ups:
        r = reg[u["region_cosecha"] or "Sin región"]
        r[0] += u["ha_cosechadas"] or 0
        r[1] += u["ha_sembradas"] or 0
    rend_total, _ = rend_sap(prog)

    terminadas = []
    for u in ups:
        ls = por_up.get(u["codigo_up"], [])
        if ls and all(l["lote_cerrado"] for l in ls):
            rt, _ = rend_sap(ls)
            terminadas.append((u["finca"], rt, u["ha_sembradas"] or 0))
    terminadas.sort(key=lambda t: -(t[1] or 0))

    m = ["*ESTATUS DIARIO DE COSECHA* 🗓️", f"Fecha: {hoy:%d/%m/%Y}", "", "🌾 *Cosecha y Avance*", "",
         f"Total cosechado: {n(cos, 2)} ha, {n(100 * cos / sem, 1)}%", ""]
    for nombre in ("Oriente", "Occidente"):
        if nombre in reg:
            c, s = reg[nombre]
            m.append(f"• *{nombre}:* {n(c, 1)} ha ({round(100 * c / s)}%)")
    m += ["", f"Rendimiento Actual de lotes cerrados: *{_rend_txt(rend_total)} ton/ha*"]
    if op.r01_rendimiento_por_region:
        region = {u["codigo_up"]: u["region_cosecha"] for u in ups}
        for nombre in ("Oriente", "Occidente"):
            r, ha = rend_sap([l for l in prog if region.get(l["up_code"]) == nombre])
            if r:
                m.append(f"• *{nombre}:* {n(r, 2)} ton/ha ({n(ha, 2)} ha cerradas)")
    if terminadas:
        k = len(terminadas)
        cuantas = NUMEROS.get(k, str(k))
        m += ["", f"📌*Nota:* {'Ya ' + cuantas + ' fincas terminaron' if k > 1 else 'Ya una finca terminó'} "
                  f"de cosechar todos sus lotes al 100%", ""]
        for finca, rt, ha in terminadas:
            m.append(f"• *{finca}:* Rendimiento *{_rend_txt(rt)}* en {n(ha, 0)} ha")
    return "\n".join(m)


def png(datos: dict, hoy: dt.date, op: Opciones = Opciones()) -> bytes:
    """Gráfico de rendimiento SAP por finca agrupado por estado, con % cosechado."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    ups = datos["ups"]
    por_up = lotes_por_up(datos["lotes"], op)
    rend_total, _ = rend_sap(lotes_programa(datos["lotes"], op))

    por_estado = defaultdict(list)
    for u in ups:
        por_estado[u["estado"] or "Sin estado"].append(u)
    estados = [e for e in ORDEN_ESTADOS if e in por_estado] + sorted(e for e in por_estado if e not in ORDEN_ESTADOS)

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
    try:
        fig.patch.set_facecolor("#faf8f2")
        ax.set_facecolor("#faf8f2")
        x = range(len(filas))
        vals = [f[2] or 0 for f in filas]
        ax.bar(x, vals, color=[COLORES.get(f[0], "#888") for f in filas], width=0.8)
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
            c = COLORES.get(e, "#888")
            ax.plot([a - 0.4, b + 0.4], [yb, yb], color=c, lw=2.5, solid_capstyle="round")
            if k >= 4:
                ax.text((a + b) / 2, yb + top * 0.015, f"{e} · {_rend_txt(re_)} t/ha ({k} UP)",
                        ha="center", va="bottom", fontsize=7, fontweight="bold")
            if b < len(filas) - 1:
                ax.axvline(b + 0.5, color="#ccc8b8", lw=0.8, zorder=0)
        ax.set_xticks(list(x))
        ax.set_xticklabels([f[1] for f in filas], rotation=90, fontsize=7)
        ax.set_ylabel("Rendimiento SAP lotes cerrados (t/ha)", fontsize=8)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.tick_params(axis="y", labelsize=7)
        fig.legend(handles=[Patch(color=COLORES.get(e, "#888"), label=f"{e} · {_rend_txt(re_)} t/ha ({k} UP)")
                            for e, a, b, re_, k in grupos],
                   fontsize=7, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 0.005), ncol=4)
        ax.set_title(f"Rendimiento y avance de cosecha por finca · {hoy:%d/%m/%Y}  ·  Total {_rend_txt(rend_total)} t/ha",
                     fontsize=9, loc="left", pad=22)
        fig.subplots_adjust(left=0.06, right=0.99, top=0.86, bottom=0.36)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", facecolor=fig.get_facecolor(), bbox_inches="tight")
        return buf.getvalue()
    finally:
        plt.close(fig)
