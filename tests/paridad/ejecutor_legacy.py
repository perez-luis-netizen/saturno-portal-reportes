"""Ejecuta un script de `legacy/scripts/` SIN modificarlo, con la fecha congelada y la API
sustituida por un fixture (modo `reproducir`) o grabando las respuestas reales (modo `grabar`).

Uso (siempre en un proceso aparte, porque parchea módulos globales):
  python ejecutor_legacy.py reproducir <script.py> <fixture.json.gz> <AAAA-MM-DD> <carpeta> [motivos.json] [notas.json]
  python ejecutor_legacy.py grabar     <script.py> <fixture.json.gz> <AAAA-MM-DD> <carpeta> [motivos.json] [notas.json]

El script se copia a <carpeta> junto con motivos/notas (los busca al lado de sí mismo) y
escribe ahí su .txt/.png.
"""
import datetime as _dt
import gzip
import io
import json
import os
import runpy
import shutil
import sys
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)
from motor.api import clave_consulta  # noqa: E402

CARACAS = _dt.timezone(_dt.timedelta(hours=-4))


def congelar_fecha(hoy: _dt.date):
    base = _dt.datetime(hoy.year, hoy.month, hoy.day, 8, 45, tzinfo=CARACAS)

    class Congelado(_dt.datetime):
        @classmethod
        def now(cls, tz=None):
            d = base.astimezone(tz) if tz else base.replace(tzinfo=None)
            return cls(d.year, d.month, d.day, d.hour, d.minute, d.second, d.microsecond, d.tzinfo)

    _dt.datetime = Congelado


def leer_fixture(ruta):
    if not os.path.exists(ruta):
        return {"llamadas": []}
    with gzip.open(ruta, "rt", encoding="utf-8") as f:
        return json.load(f)


def escribir_fixture(ruta, fx):
    with gzip.open(ruta, "wt", encoding="utf-8") as f:
        json.dump(fx, f, ensure_ascii=False)


def sin_raw(filas):
    """Los scripts no usan `_raw` (jsonb crudo de Saturno): no se guarda en el fixture."""
    return [{k: v for k, v in r.items() if k != "_raw"} for r in filas]


def main():
    modo, script, ruta_fx, hoy, carpeta = sys.argv[1:6]
    motivos = sys.argv[6] if len(sys.argv) > 6 else os.path.join(RAIZ, "legacy/datos/motivos_rechazo.json")
    notas = sys.argv[7] if len(sys.argv) > 7 else os.path.join(RAIZ, "legacy/datos/notas_up.json")
    os.makedirs(carpeta, exist_ok=True)
    copia = os.path.join(carpeta, os.path.basename(script))
    shutil.copy(script, copia)
    shutil.copy(motivos, os.path.join(carpeta, "motivos_rechazo.json"))
    shutil.copy(notas, os.path.join(carpeta, "notas_up.json"))
    congelar_fecha(_dt.date.fromisoformat(hoy))

    fx = leer_fixture(ruta_fx)
    datos = {c["clave"]: c["data"] for c in fx["llamadas"]}
    urlopen_real = urllib.request.urlopen
    grabado = {}

    def falso_urlopen(req, timeout=None):
        params = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(req.full_url).query))
        k = clave_consulta(params)
        if modo == "reproducir":
            if k not in datos:
                raise SystemExit(f"Consulta fuera del fixture: {k}")
            cuerpo = {"ok": True, "data": datos[k], "hay_mas": False}
            return io.BytesIO(json.dumps(cuerpo).encode())
        with urlopen_real(req, timeout=timeout) as r:
            p = json.load(r)
        if p.get("ok"):
            if params.get("offset", "0") == "0":
                grabado[k] = []  # una consulta repetida no duplica filas
            grabado[k].extend(sin_raw(p["data"]))
        return io.BytesIO(json.dumps(p).encode())

    urllib.request.urlopen = falso_urlopen
    if modo == "reproducir":
        os.environ["GRAIN_API_KEY"] = "fixture"
    else:
        os.environ["GRAIN_API_KEY"] = os.environ.get("GRAIN_API_KEY") or os.environ["api_key"]
    sys.argv = [copia, carpeta]
    salida = io.StringIO()
    stdout, sys.stdout = sys.stdout, salida
    try:
        runpy.run_path(copia, run_name="__main__")
    finally:
        sys.stdout = stdout
    if modo == "grabar":
        for k, filas in grabado.items():
            if k not in datos:
                fx["llamadas"].append({"clave": k, "data": filas})
        escribir_fixture(ruta_fx, fx)


if __name__ == "__main__":
    main()
