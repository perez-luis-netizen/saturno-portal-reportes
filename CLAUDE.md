# Portal de Reportes grAIn — Contexto para Claude Code

## Qué es
Portal web interno para que el equipo del programa **grAIn** (Empresas Polar, cosecha de maíz,
ciclo 2026, Venezuela) genere sus reportes **sin tener que abrir Claude**. Reemplaza el flujo
anterior: una sesión de Claude con `GRAIN_API_KEY` que corría 3 scripts de Python
(`legacy/scripts/`) y redactaba mensajes de WhatsApp para técnicos, coordinadores
(Ciro = Oriente, Brixson = Occidente) y gerencia.

## Fuente de datos: API de SOLO LECTURA (no hay BD directa)
- URL: `GRAIN_API_URL` (Supabase Edge Function `estimaciones-export`)
- Header: `x-api-key: $GRAIN_API_KEY`
- Parámetros: `recurso` (tabla | funcion | catalogo), `nombre`, filtros `eq_<campo>` /
  `gte_<campo>`, `limit` (máx. 2000), `offset`. La respuesta trae `ok`, `data`, `hay_mas`.
- Ciclo actual: `742cb71b`
- El detalle de tablas/funciones y reglas de negocio está en `legacy/CONTEXTO_GRAIN.md`.

## Modelo de interacción: HÍBRIDO
1. **Catálogo de reportes fijos** (camino principal): el usuario elige reporte + parámetros →
   se ejecuta la lógica validada de los scripts → sale el mensaje de WhatsApp (y PNG si aplica)
   en el formato estándar, con botón de copiar. Sin IA. Es el 80% del uso.
2. **Chat con IA** (camino secundario): preguntas libres ("¿por qué bajó el rendimiento de
   Occidente?"). La IA **primero usa un reporte del catálogo** (tool `generar_reporte`) y solo
   si no aplica consulta la API con la tool `consultar_grain`, limitada a una lista blanca de
   tablas/funciones.

## Stack
- UI: Next.js (App Router) + TypeScript + Tailwind + shadcn/ui, desplegado en Vercel
- Motor de reportes (D1 ✅): lógica Python de `legacy/scripts/` refactorizada en funciones
  puras, expuesta como funciones Python de Vercel; PNG con matplotlib.
- BD auxiliar propia (D2 ✅): Supabase propio, distinto del de grAIn: motivos de rechazo, notas
  por UP, snapshots diarios, usuarios y log. **grAIn y Saturno nunca se escriben.**
- Reporte del día (D3 ✅): Vercel Cron `30 12 * * *` UTC (8:30 a. m. Caracas).
- IA: Anthropic API (`@anthropic-ai/sdk`) con tool use
- Auth: login con lista blanca de correos del equipo

## Reglas no negociables
- **Nunca** mostrar, imprimir, loguear ni commitear `GRAIN_API_KEY` ni ninguna otra clave.
  Solo vive en variables de entorno del servidor (nunca `NEXT_PUBLIC_*`).
- La API es de solo lectura: el portal no modifica grAIn ni Saturno. Las correcciones las
  hacen el equipo o los técnicos.
- Si la API falla, decirlo claramente en la UI. **Nunca inventar cifras ni rellenar con
  datos viejos sin avisarlo.**
- Formato de números venezolano: `2.687,11`. Negrita de WhatsApp = `*texto*`.
- `motivos_rechazo` es de **solo agregar**: nunca sobrescribir ni borrar un motivo existente.
- Paridad: los reportes del portal deben dar exactamente el mismo texto que los scripts de
  `legacy/scripts/` con los mismos datos (pruebas en `tests/paridad/`), salvo las diferencias
  aprobadas por Luis listadas en `docs/REPORTES.md` ("Diferencias aprobadas").
- Los datos incluyen nombres de productores y pérdidas proyectadas: todo detrás de login.

## Forma de trabajar
- Trabajar por fases (`docs/PROYECTO.md`). No avanzar sin cerrar los criterios de aceptación.
- Si una regla de negocio es ambigua, **preguntar a Luis** en vez de asumir.
- Textos de UI y respuestas en español.

## Archivos clave
- `docs/PROYECTO.md` — alcance, arquitectura, decisiones, fases
- `docs/REPORTES.md` — catálogo de reportes estándar
- `legacy/CONTEXTO_GRAIN.md` — instrucciones originales de la sesión anterior
- `legacy/scripts/` — `estatus_cosecha.py`, `reporte_financiero.py`, `reporte_rechazos.py`
- `legacy/datos/` — `motivos_rechazo.json`, `notas_up.json`, snapshot `lotes_2026-11-16.json`
- `motor/` — motor de reportes (Python): `fuentes.py` (API), `rXX_*.py` (funciones puras),
  `opciones.py` (parámetros y correcciones aprobadas), `almacen.py` (motivos/notas/parámetros)
- `tests/paridad/` — fixtures y arnés que corre los scripts legacy sin modificarlos
- `db/migraciones/` — esquema de la BD auxiliar
