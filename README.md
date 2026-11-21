# Portal de Reportes grAIn

Portal web interno para generar los reportes del programa grAIn (cosecha de maíz, ciclo 2026)
sin abrir Claude: catálogo de reportes estándar + chat con IA sobre la API de solo lectura.

- Contexto para Claude Code: `CLAUDE.md`
- Alcance, decisiones y fases: `docs/PROYECTO.md`
- Catálogo de reportes: `docs/REPORTES.md` · API: `docs/API_GRAIN.md` · Preguntas: `docs/PREGUNTAS_ABIERTAS.md`
- Material de la sesión anterior (no modificar): `legacy/`

## Motor de reportes (Fase 1)
```bash
pip install -r requirements-dev.txt
```
Generar reportes contra la API (necesita `GRAIN_API_KEY` en el entorno):
```bash
python -m motor todos
```
```bash
python -m motor r01 --png estatus.png
```
```bash
python -m motor r02 --agricola
```
Reportes: `r01` estatus de cosecha (+ PNG) · `r02` agrícola y financiero · `r03` gándolas
rechazadas · `r05` guías INSAI en SAP que faltan en Saturno · `r06` ha cosechadas mayores a
las efectivas. `--legacy` reproduce los scripts originales sin las correcciones aprobadas.

## Pruebas
```bash
python -m pytest
```
- `tests/paridad/`: ejecuta los scripts de `legacy/scripts/` **sin modificarlos** sobre
  fixtures y exige el mismo texto y PNG que el motor en modo legacy.
- `tests/test_correcciones.py`: una prueba por cada corrección aprobada.
- Las pruebas de la BD auxiliar se omiten salvo que exista `TEST_DB_URL` (un Postgres donde
  se pueda crear una base temporal).

Grabar un fixture nuevo con datos reales (no sobrescribe los existentes):
```bash
python tests/paridad/grabar_fixture.py 2026-11-21
```
