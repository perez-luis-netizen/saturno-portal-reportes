"""Ejecuta los scripts legacy contra un fixture (en un subproceso) y devuelve su salida."""
import functools
import glob
import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
FIXTURES = os.path.join(AQUI, "fixtures")
SCRIPTS = os.path.join(RAIZ, "legacy", "scripts")


@functools.lru_cache(maxsize=None)
def ejecutar(script: str, fixture: str, hoy: str, motivos: str | None = None, notas: str | None = None) -> dict:
    """Devuelve {"texto": str, "png": bytes | None} de `legacy/scripts/<script>`."""
    tmp = tempfile.mkdtemp(prefix="legacy_")
    args = [sys.executable, "-I", os.path.join(AQUI, "ejecutor_legacy.py"), "reproducir",
            os.path.join(SCRIPTS, script), fixture, hoy, tmp]
    if motivos or notas:
        args += [motivos or os.path.join(RAIZ, "legacy/datos/motivos_rechazo.json"),
                 notas or os.path.join(RAIZ, "legacy/datos/notas_up.json")]
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"El script legacy {script} falló:\n{r.stderr[-3000:]}")
    txt = glob.glob(os.path.join(tmp, "*.txt"))
    png = glob.glob(os.path.join(tmp, "*.png"))
    with open(txt[0], encoding="utf-8") as f:
        texto = f.read()
    datos_png = open(png[0], "rb").read() if png else None
    return {"texto": texto.removesuffix("\n"), "png": datos_png}
