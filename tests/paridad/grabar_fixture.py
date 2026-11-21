"""Graba un fixture de paridad con datos reales de la API de grAIn (solo lectura).

Uso: python tests/paridad/grabar_fixture.py <AAAA-MM-DD>
Crea tests/paridad/fixtures/<fecha>.json.gz con:
  - todas las consultas que hacen los 3 scripts legacy con la fecha congelada en <fecha>;
  - las consultas extra que usan los reportes nuevos (R05, R06).
Requiere GRAIN_API_KEY (o api_key) en el entorno. No guarda la clave ni el campo `_raw`.
"""
import datetime as dt
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, RAIZ)
from motor.api import ClienteGrain, clave_consulta  # noqa: E402
from motor.fuentes import consultas_extra  # noqa: E402
from tests.paridad.ejecutor_legacy import escribir_fixture, leer_fixture, sin_raw  # noqa: E402

SCRIPTS = ["estatus_cosecha.py", "reporte_financiero.py", "reporte_rechazos.py"]


def main():
    hoy = sys.argv[1]
    ruta = os.path.join(AQUI, "fixtures", f"{hoy}.json.gz")
    if os.path.exists(ruta):
        raise SystemExit(f"Ya existe {ruta}: los fixtures no se sobrescriben.")
    with tempfile.TemporaryDirectory() as tmp:
        for s in SCRIPTS:
            subprocess.run([sys.executable, "-I", os.path.join(AQUI, "ejecutor_legacy.py"), "grabar",
                            os.path.join(RAIZ, "legacy/scripts", s), ruta, hoy, os.path.join(tmp, s)],
                           check=True)
    fx = leer_fixture(ruta)
    ya = {c["clave"] for c in fx["llamadas"]}
    cliente = ClienteGrain()
    for params in consultas_extra(dt.date.fromisoformat(hoy)):
        k = clave_consulta(params)
        if k not in ya:
            fx["llamadas"].append({"clave": k, "data": sin_raw(cliente.consultar(**params))})
            ya.add(k)
    fx["hoy"] = hoy
    fx["grabado_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    escribir_fixture(ruta, fx)
    print(f"Fixture: {ruta} ({len(fx['llamadas'])} consultas)")


if __name__ == "__main__":
    main()
