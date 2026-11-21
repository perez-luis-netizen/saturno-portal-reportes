"""Paridad: con `Opciones.legacy()`, el motor da exactamente el mismo texto (y PNG) que los
scripts de `legacy/scripts/` ejecutados sin modificar sobre el mismo fixture."""
import datetime as dt
import io
import json

import pytest
from PIL import Image

from motor import fuentes, r01_estatus, r02_financiero, r03_rechazos
from motor.api import ClienteFixture
from motor.opciones import Opciones

from . import sintetico
from .legacy import ejecutar

CASOS = {"real_2026-11-20": sintetico.caso_real, "sintetico_a": sintetico.caso_a, "sintetico_b": sintetico.caso_b}
LEGACY = Opciones.legacy()


@pytest.fixture(params=list(CASOS), scope="module")
def caso(request):
    c = CASOS[request.param]()
    return {**c, "cliente": ClienteFixture(c["fixture"]), "fecha": dt.date.fromisoformat(c["hoy"]),
            "mot": json.load(open(c["motivos"], encoding="utf-8")),
            "not": json.load(open(c["notas"], encoding="utf-8"))}


def _legacy(script, c):
    return ejecutar(script, c["fixture"], c["hoy"], c["motivos"], c["notas"])


def test_r01_texto(caso):
    datos = fuentes.cargar_r01(caso["cliente"], LEGACY)
    assert r01_estatus.texto(datos, caso["fecha"], LEGACY) == _legacy("estatus_cosecha.py", caso)["texto"]


def test_r01_png(caso):
    datos = fuentes.cargar_r01(caso["cliente"], LEGACY)
    nuevo = Image.open(io.BytesIO(r01_estatus.png(datos, caso["fecha"], LEGACY)))
    viejo = Image.open(io.BytesIO(_legacy("estatus_cosecha.py", caso)["png"]))
    assert nuevo.size == viejo.size
    assert nuevo.tobytes() == viejo.tobytes()


def test_r02_texto(caso):
    datos = fuentes.cargar_r02(caso["cliente"], LEGACY, caso["fecha"])
    nuevo = r02_financiero.texto(datos, caso["fecha"], LEGACY, notas=caso["not"])
    assert nuevo == _legacy("reporte_financiero.py", caso)["texto"]


def test_r03_texto(caso):
    datos = fuentes.cargar_r03(caso["cliente"], LEGACY)
    nuevo = r03_rechazos.texto(datos, caso["fecha"], LEGACY, motivos=caso["mot"])
    assert nuevo == _legacy("reporte_rechazos.py", caso)["texto"]


def test_sinteticos_cubren_las_ramas():
    """Los fixtures sintéticos realmente ejercitan las ramas que dicen cubrir."""
    a, b = sintetico.caso_a(), sintetico.caso_b()
    r01a = _legacy("estatus_cosecha.py", a)["texto"]
    r02a = _legacy("reporte_financiero.py", a)["texto"]
    r03a = _legacy("reporte_rechazos.py", a)["texto"]
    assert "Ya seis fincas terminaron" in r01a
    assert "⏳ *Por iniciar cosecha (2 UP):*" in r02a
    assert "Rend. estimado" in r02a and "_Nota de prueba_" in r02a
    assert "⏳ *Pendiente por Registrar: 3 gándolas" in r03a
    assert "~31,50 t" in r03a and "~0,00 t" in r03a  # > 80 t → peso SAP; sin guía → 0 t
    assert "*Sin región:" in r03a and "Humedad" in r03a
    assert "Ya una finca terminó" in _legacy("estatus_cosecha.py", b)["texto"]
    assert "Ningún productor con pérdida proyectada. ✅" in _legacy("reporte_financiero.py", b)["texto"]
    assert "Granos partidos" in _legacy("reporte_rechazos.py", b)["texto"]
