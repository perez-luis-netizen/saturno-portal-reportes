"""Formato de textos para WhatsApp (números venezolanos, plurales, fechas)."""
from __future__ import annotations

import datetime as dt

CARACAS = dt.timezone(dt.timedelta(hours=-4))  # Venezuela no tiene horario de verano
DIAS_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
NUMEROS = {1: "una", 2: "dos", 3: "tres", 4: "cuatro", 5: "cinco", 6: "seis", 7: "siete",
           8: "ocho", 9: "nueve", 10: "diez"}


def hoy_caracas() -> dt.date:
    return dt.datetime.now(CARACAS).date()


def n(x: float, d: int) -> str:
    """Número con formato venezolano (2.687,11). Mismo redondeo que los scripts legacy."""
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(a: float, b: float) -> str:
    """Porcentaje con 1 decimal, como `reporte_rechazos.py`."""
    return n(100 * a / b, 1) + "%" if b else "0%"


def plural(k: int, singular: str, plural_: str) -> str:
    return f"{k} {singular if k == 1 else plural_}"


def sumar_dias_habiles(fecha: dt.date, dias: int) -> dt.date:
    """Suma días hábiles saltando sábados y domingos (viernes + 2 = martes)."""
    while dias > 0:
        fecha += dt.timedelta(days=1)
        if fecha.weekday() < 5:
            dias -= 1
    return fecha


def nombre_corto(nombre: str | None) -> str:
    """Primer nombre + primer apellido: 'Sajida Sarali Zamora Heredia' -> 'Sajida Zamora'.

    4 o más palabras: 1.ª y 3.ª; 2 o 3 palabras: 1.ª y 2.ª.
    """
    if not nombre or not nombre.strip():
        return "Sin técnico asignado"
    p = nombre.split()
    return " ".join([p[0], p[2]] if len(p) >= 4 else p[:2])
