"""Cada corrección aprobada por Luis (21/11/2026) cambia el texto legacy solo en lo esperado.

Se activa una corrección a la vez sobre `Opciones.legacy()` y se compara contra el modo legacy.
"""
import datetime as dt
import difflib
import json

import pytest

from motor import fuentes, r01_estatus, r02_financiero, r03_rechazos
from motor.api import ClienteFixture
from motor.opciones import Opciones
from tests.paridad import sintetico

HOY = dt.date(2026, 11, 20)
LEG = Opciones.legacy()


@pytest.fixture(scope="module")
def real():
    c = sintetico.caso_real()
    return {"cliente": ClienteFixture(c["fixture"]), "motivos": json.load(open(c["motivos"], encoding="utf-8"))}


def _cambios(viejo: str, nuevo: str) -> tuple[list[str], list[str]]:
    """Líneas quitadas y agregadas entre dos textos."""
    d = list(difflib.ndiff(viejo.splitlines(), nuevo.splitlines()))
    return [l[2:] for l in d if l.startswith("- ")], [l[2:] for l in d if l.startswith("+ ")]


def test_r01_rendimiento_por_region(real):
    datos = fuentes.cargar_r01(real["cliente"], LEG)
    viejo = r01_estatus.texto(datos, HOY, LEG)
    nuevo = r01_estatus.texto(datos, HOY, Opciones.legacy(r01_rendimiento_por_region=True))
    quitadas, agregadas = _cambios(viejo, nuevo)
    assert quitadas == []
    assert agregadas == ["• *Oriente:* 3,04 ton/ha (3.715,25 ha cerradas)",
                         "• *Occidente:* 5,19 ton/ha (2.816,72 ha cerradas)"]
    lineas = nuevo.splitlines()
    i = lineas.index("Rendimiento Actual de lotes cerrados: *3,97 ton/ha*")
    assert lineas[i + 1].startswith("• *Oriente:*") and lineas[i + 2].startswith("• *Occidente:*")


def test_fuera_programa_r01(real):
    datos = fuentes.cargar_r01(real["cliente"], LEG)
    viejo = r01_estatus.texto(datos, HOY, LEG)
    nuevo = r01_estatus.texto(datos, HOY, Opciones.legacy(excluir_fuera_programa=True))
    quitadas, agregadas = _cambios(viejo, nuevo)
    assert quitadas == ["📌*Nota:* Ya 26 fincas terminaron de cosechar todos sus lotes al 100%"]
    assert agregadas == ["📌*Nota:* Ya 27 fincas terminaron de cosechar todos sus lotes al 100%",
                         "• *Chaguaramitas:* Rendimiento *2,63* en 244 ha"]


def test_fuera_programa_r02(real):
    datos = fuentes.cargar_r02(real["cliente"], LEG, HOY)
    viejo = r02_financiero.texto(datos, HOY, LEG)
    nuevo = r02_financiero.texto(datos, HOY, Opciones.legacy(excluir_fuera_programa=True))
    assert "✅ *Finalizaron cosecha (27 UP):*" in nuevo
    assert any(l.startswith("• G10 - Chaguaramitas (") for l in nuevo.splitlines())
    assert "G10 Chaguaramitas 100%" in viejo and "G10 Chaguaramitas 100%" not in nuevo
    assert "• Rend. lotes cerrados (5/10): 2,63 t/ha" in viejo
    assert "• Rend. lotes cerrados (5/5): 2,63 t/ha" in nuevo


def test_pnl_hasta_hoy(real):
    datos = fuentes.cargar_r02(real["cliente"], LEG, HOY)
    assert "Fecha de corte: 21/11/2026" in r02_financiero.texto(datos, HOY, LEG)
    assert "Fecha de corte: 20/11/2026" in r02_financiero.texto(datos, HOY, Opciones.legacy(pnl_hasta_hoy=True))


def test_r03_excluir_fusionadas(real):
    datos = fuentes.cargar_r03(real["cliente"], LEG)
    viejo = r03_rechazos.texto(datos, HOY, LEG, real["motivos"])
    nuevo = r03_rechazos.texto(datos, HOY, Opciones.legacy(r03_excluir_fusionadas=True), real["motivos"])
    assert "🔹 *Total: 144 gándolas | 5.054,46 t*" in viejo
    # 5 registros absorbidos por fusión eran gándolas duplicadas: 144 -> 139 y 185,38 t menos.
    # Sus tickets SAP (G04, G22) pasan al grupo que los absorbió: no quedan como pendientes.
    assert "🔹 *Total: 139 gándolas | 4.869,08 t* (139 vendidas / 0 pendientes por registro)" in nuevo


def test_r03_peso_saturno_sin_corregir():
    c = sintetico.caso_a()
    cli, mot = ClienteFixture(c["fixture"]), json.load(open(c["motivos"], encoding="utf-8"))
    datos = fuentes.cargar_r03(cli, LEG)
    viejo = r03_rechazos.texto(datos, HOY, LEG, mot)
    nuevo = r03_rechazos.texto(datos, HOY, Opciones.legacy(r03_peso_saturno_sin_corregir=True), mot)
    pend_viejo = [g for g in r03_rechazos.gandolas(datos, LEG, mot) if g["estado"] == "pendiente"]
    mayor = [g for g in r03_rechazos.gandolas(datos, Opciones.legacy(r03_peso_saturno_sin_corregir=True), mot)
             if g["estado"] == "pendiente" and g["t"] > 80]
    assert len(mayor) == 1 and any(g["t"] == 31.5 for g in pend_viejo)
    assert "~31,50 t" in viejo and "~31,50 t" not in nuevo


def test_r02_parametros(real):
    datos = fuentes.cargar_r02(real["cliente"], LEG, HOY)
    op = Opciones.legacy(precio_usd_t=300, umbral_rojo_usd=10**9, umbral_nombre_pct=101, menciones="@Equipo")
    t = r02_financiero.texto(datos, HOY, op)
    assert "coqueo a $300/t;" in t and t.splitlines()[t.splitlines().index("") - 0] == ""
    assert "@Equipo" in t and "@Ma Valentina" not in t
    assert "🔴" not in t and "🟠" in t
    proceso = t.splitlines()[t.splitlines().index("🚜 *En proceso de cosecha (9 UP):*") + 1]
    assert "Chaguaramitas" not in proceso and "G10 100%" in proceso


def test_r02_solo_agricola(real):
    datos = fuentes.cargar_r02(real["cliente"], LEG, HOY)
    completo = r02_financiero.texto(datos, HOY, LEG)
    agricola = r02_financiero.texto(datos, HOY, LEG, solo_agricola=True)
    assert agricola.splitlines()[0] == "📊 *REPORTE AGRÍCOLA - CICLO 2026* 📅"
    assert "RIESGO" not in agricola and "$" not in agricola
    seccion1 = completo.split("⚠️ *2.")[0].rstrip()
    assert agricola == seccion1.replace("REPORTE AGRÍCOLA Y FINANCIERO", "REPORTE AGRÍCOLA")


def test_opciones_por_defecto_aplican_todo(real):
    op = Opciones()
    r01 = r01_estatus.texto(fuentes.cargar_r01(real["cliente"], op), HOY, op)
    r02 = r02_financiero.texto(fuentes.cargar_r02(real["cliente"], op, HOY), HOY, op)
    r03 = r03_rechazos.texto(fuentes.cargar_r03(real["cliente"], op), HOY, op, real["motivos"])
    assert "ha cerradas)" in r01 and "Ya 27 fincas" in r01
    assert "Fecha de corte: 20/11/2026" in r02 and "(27 UP)" in r02
    assert "🔹 *Total: 139 gándolas | 4.869,08 t*" in r03


def test_r03_fusion_por_grupo(real):
    """Cada fusión deja una sola gándola con el peso final del grupo y el ticket SAP del absorbido."""
    datos = fuentes.cargar_r03(real["cliente"], LEG)
    gs = r03_rechazos.gandolas(datos, Opciones.legacy(r03_excluir_fusionadas=True), real["motivos"])
    por_ticket = {g["ticket"]: g for g in gs}
    assert round(por_ticket["0000941952"]["t"], 3) == 44.021  # G22: 23,704 + 20,317 del grupo
    assert round(por_ticket["0000943331"]["t"], 3) == 38.939  # G04: 16,3 + 22,639 del grupo
    assert por_ticket["0000941952"]["estado"] == por_ticket["0000943331"]["estado"] == "vendida"
    assert "0000936516" not in por_ticket  # G15: el ticket absorbido no es otra gándola
