"""Almacén de motivos/notas/parámetros.

Las pruebas de Postgres necesitan `TEST_DB_URL` (un servidor donde se pueda crear una base
temporal); si no está, se omiten. Ver README → Pruebas.
"""
import glob
import json
import os
import re
import uuid

import pytest

from motor.almacen import AlmacenJSON, AlmacenPostgres, MotivoExistente
from motor.opciones import CICLO

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIGRACIONES = sorted(glob.glob(os.path.join(RAIZ, "db/migraciones/*.sql")))
LEGACY = json.load(open(os.path.join(RAIZ, "legacy/datos/motivos_rechazo.json"), encoding="utf-8"))


def test_json_lee_legacy():
    a = AlmacenJSON()
    assert a.motivos(CICLO) == {"por_up": LEGACY["por_up"], "por_ticket": {}, "por_defecto": None}
    assert a.notas(CICLO) == {}
    with pytest.raises(PermissionError):
        a.agregar_motivo_up(CICLO, "G03", "Aflatoxina", "prueba")


def test_seed_coincide_con_json_legacy():
    sql = open(os.path.join(RAIZ, "db/migraciones/002_datos_legacy.sql"), encoding="utf-8").read()
    filas = dict(re.findall(r"\('742cb71b', '(\w+)', '([^']+)'", sql))
    assert filas == LEGACY["por_up"]


@pytest.fixture
def bd():
    url = os.environ.get("TEST_DB_URL")
    if not url:
        pytest.skip("TEST_DB_URL no definido")
    psycopg = pytest.importorskip("psycopg")
    nombre = f"portal_test_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(url, autocommit=True) as c:
        c.execute(f'create database "{nombre}"')
    url_bd = re.sub(r"/[^/?]*(\?|$)", f"/{nombre}\\1", url, count=1) if url.count("/") > 2 else f"{url}/{nombre}"
    try:
        with psycopg.connect(url_bd, autocommit=True) as c:
            for m in MIGRACIONES:
                c.execute(open(m, encoding="utf-8").read())
        yield AlmacenPostgres(url_bd), psycopg, url_bd
    finally:
        with psycopg.connect(url, autocommit=True) as c:
            c.execute(f'drop database "{nombre}" with (force)')


def test_pg_motivos_migrados_igual_que_json(bd):
    alm, *_ = bd
    assert alm.motivos(CICLO) == AlmacenJSON().motivos(CICLO)


def test_pg_motivos_solo_agregar(bd):
    alm, psycopg, url = bd
    alm.agregar_motivo_up(CICLO, "G03", "Aflatoxina", "luis@test")
    assert alm.motivos(CICLO)["por_up"]["G03"] == "Aflatoxina"
    with pytest.raises(MotivoExistente):
        alm.agregar_motivo_up(CICLO, "G03", "Granos dañados totales", "otro@test")
    assert alm.motivos(CICLO)["por_up"]["G03"] == "Aflatoxina"
    with psycopg.connect(url, autocommit=True) as c:
        for sql in ("update portal.motivos_rechazo set motivo = 'x'", "delete from portal.motivos_rechazo",
                    "truncate portal.motivos_rechazo"):
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                c.execute(sql)
        log = c.execute("select usuario, accion from portal.log_auditoria").fetchall()
    assert log == [("luis@test", "agregar_motivo")]


def test_pg_notas_y_parametros(bd):
    alm, *_ = bd
    alm.guardar_nota(CICLO, "G03", "Primera", "a@test")
    alm.guardar_nota(CICLO, "G03", "Corregida", "a@test")
    alm.guardar_nota(CICLO, "P02", "Temporal", "a@test")
    alm.guardar_nota(CICLO, "P02", "", "a@test")  # vacía = sin nota
    assert alm.notas(CICLO) == {"G03": "Corregida"}
    alm.guardar_parametro("r02.precio_usd_t", 350, "a@test")
    alm.guardar_parametro("r03.motivo_por_defecto", "Aflatoxina", "a@test")
    assert alm.opciones().precio_usd_t == 350
    assert alm.motivos(CICLO)["por_defecto"] == "Aflatoxina"


def test_pg_sin_conexion_da_error_claro_sin_contrasena():
    pytest.importorskip("psycopg")
    from motor.almacen import ErrorAlmacen

    alm = AlmacenPostgres("postgresql://usuario:secreto123@host-inexistente.invalid:6543/postgres")
    with pytest.raises(ErrorAlmacen) as e:
        alm.motivos(CICLO)
    assert "host-inexistente.invalid" in str(e.value) and "secreto123" not in str(e.value)
