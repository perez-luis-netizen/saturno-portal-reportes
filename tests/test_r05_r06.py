import copy
import datetime as dt
import os

import pytest

from motor import fuentes, r05_guias_insai, r06_ha_excedidas
from motor.api import ClienteFixture
from motor.opciones import Opciones
from tests.paridad import sintetico

DATOS = os.path.join(os.path.dirname(__file__), "datos")
HOY = dt.date(2026, 11, 20)

# Los 11 casos del mensaje real del 16/11 (hoy conciliados en grAIn): ticket, UP, fecha, guías.
CASOS_16_11 = [
    ("0000948581", "P10", "2026-11-11", "061011590317"),
    ("0000949864", "P10", "2026-11-15", "130911040118"),
    ("0000949865", "P10", "2026-11-15", "130911570119"),
    ("0000949863", "P10", "2026-11-15", "130911010116, 130911340115"),
    ("0000949747", "P25", "2026-11-14", "131511160519, 131511510513"),
    ("0000946151", "G01", "2026-11-04", "280910360362"),
    ("0000946154", "G01", "2026-11-04", "281010350380, 281110450484"),
    ("0000946820", "G01", "2026-11-05", "517111010648, 609111570178"),
    ("0000949515", "P16", "2026-11-13", "130811540547"),
    ("0000949742", "P16", "2026-11-14", "141111351070"),
    ("0000949369", "P18", "2026-11-13", "061111291448, 161111561409"),
]


@pytest.fixture(scope="module")
def cliente():
    return ClienteFixture(sintetico.caso_real()["fixture"])


def test_r05_reproduce_mensaje_real_del_16_11(cliente):
    """Con el estado del 16/11 (los 11 casos pendientes), el texto es idéntico al enviado."""
    datos = fuentes.cargar_r05(cliente, Opciones())
    tickets = {t for t, *_ in CASOS_16_11}
    datos["fuente_cosecha"] = [
        {"referencia_id": t, "codigo_up": up, "fecha_entrega": f, "guias_insai": g, "sin_registro_saturno": True}
        for t, up, f, g in CASOS_16_11
    ] + [f for f in datos["fuente_cosecha"] if f["referencia_id"] not in tickets and not f["sin_registro_saturno"]]
    esperado = open(os.path.join(DATOS, "r05_mensaje_2026-11-16.txt"), encoding="utf-8").read().rstrip("\n")
    assert r05_guias_insai.texto(datos, dt.date(2026, 11, 16)) == esperado


def test_r05_datos_reales(cliente):
    t = r05_guias_insai.texto(fuentes.cargar_r05(cliente, Opciones()), HOY)
    assert "Tenemos 5 gándolas (~158 t)" in t
    assert "Fecha límite: martes 24/11 ⏰" in t  # viernes 20/11 + 2 días hábiles
    assert "👤 Domingo Miliani (3 gándolas)" in t and "👤 Sajida Zamora (2 gándolas)" in t
    assert "* Ticket 0000951049 · 18/11 (2 días) · Guía INSAI 71411260334 / 71411330337 · 46,38 t" in t
    assert "(1 día)" in t


def test_r05_fecha_limite_configurable(cliente):
    t = r05_guias_insai.texto(fuentes.cargar_r05(cliente, Opciones()), HOY, fecha_limite=dt.date(2026, 11, 23))
    assert "Fecha límite: lunes 23/11 ⏰" in t


def test_r05_sin_casos(cliente):
    datos = fuentes.cargar_r05(cliente, Opciones())
    datos["fuente_cosecha"] = [f for f in datos["fuente_cosecha"] if not f["sin_registro_saturno"]]
    assert r05_guias_insai.texto(datos, HOY) == \
        "✅ No hay guías INSAI de SAP pendientes por cargar en Saturno (Corte grAIn 20/11/2026)."


def test_r06_sin_casos_con_datos_reales(cliente):
    t = r06_ha_excedidas.texto(fuentes.cargar_r06(cliente, Opciones()), HOY)
    assert t == "✅ No hay lotes con hectáreas cosechadas mayores a las efectivas (Corte grAIn 20/11/2026)."


def test_r06_con_lotes_excedidos(cliente):
    datos = copy.deepcopy(fuentes.cargar_r06(cliente, Opciones()))
    g05 = [l for l in datos["lotes"] if l["up_code"] == "G05"][:2]
    g05[0]["ha_cosechadas"] = g05[0]["ha_efectivas"] + 0.5    # justo en la tolerancia: entra
    g05[1]["ha_cosechadas"] = g05[1]["ha_efectivas"] + 0.49   # por debajo: no entra
    fuera = next(l for l in datos["lotes"] if l.get("fuera_programa"))
    fuera["ha_cosechadas"] = fuera["ha_efectivas"] + 10        # fuera del programa: no entra
    t = r06_ha_excedidas.texto(datos, HOY)
    assert "Tenemos 1 lote donde" in t
    assert "👤 Daniel Rodriguez (1 lote)" in t and "🌽 G05 – El Apamate" in t
    assert f"* {g05[0]['codigo_lote']} · cosechadas" in t and "(+0,50 ha)" in t
    assert g05[1]["codigo_lote"] not in t
