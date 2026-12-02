import datetime as dt

from motor.formato import n, nombre_corto, pct, plural, sumar_dias_habiles


def test_numeros_venezolanos():
    assert n(2687.111, 2) == "2.687,11"
    assert n(7196.36, 1) == "7.196,4"
    assert n(340, 0) == "340"
    assert n(1234567.5, 2) == "1.234.567,50"
    assert pct(1, 3) == "33,3%" and pct(1, 0) == "0%"


def test_plural():
    assert plural(1, "día", "días") == "1 día"
    assert plural(5, "día", "días") == "5 días"


def test_nombre_corto():
    assert nombre_corto("Sajida Sarali Zamora Heredia") == "Sajida Zamora"
    assert nombre_corto("Brixson Jose Conde Lozada") == "Brixson Conde"
    assert nombre_corto("Donis Palma") == "Donis Palma"
    assert nombre_corto("Juan Hernández Díaz") == "Juan Hernández"
    assert nombre_corto(None) == nombre_corto("  ") == "Sin técnico asignado"


def test_dias_habiles():
    d = dt.date
    assert sumar_dias_habiles(d(2026, 11, 16), 2) == d(2026, 11, 18)  # lunes -> miércoles (mensaje real)
    assert sumar_dias_habiles(d(2026, 11, 20), 2) == d(2026, 11, 24)  # viernes -> martes
    assert sumar_dias_habiles(d(2026, 11, 21), 2) == d(2026, 11, 24)  # sábado -> martes
    assert sumar_dias_habiles(d(2026, 11, 19), 1) == d(2026, 11, 20)  # jueves -> viernes
