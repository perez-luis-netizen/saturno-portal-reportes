# Portal de Reportes Saturno — Contexto para Claude Code

## Qué es
Portal web interno para que el equipo de Proyecto Saturno (Polar) genere los reportes del
programa de referidos **sin tener que abrir Claude**. Reemplaza el flujo anterior, en el que
una sesión de Claude Code con variables de entorno y acceso de solo lectura a la BD generaba
los reportes en formatos estandarizados.

## Modelo de interacción: HÍBRIDO
1. **Catálogo de reportes fijos** (camino principal): el usuario elige un reporte + filtros →
   se ejecuta una consulta SQL versionada y probada → se renderiza en el formato estándar.
   Sin IA. Cero alucinaciones. Este es el 80% del uso.
2. **Chat con IA** (camino secundario): preguntas libres en lenguaje natural. La IA
   **primero intenta resolver con un reporte del catálogo** (tool `run_report`); solo si no
   existe uno que aplique, usa SQL de solo lectura con guardrails (tool `query_db`).

## Stack (no cambiar sin preguntar)
- Next.js (App Router) + TypeScript + Tailwind + shadcn/ui
- Despliegue: Vercel
- BD del programa: **solo lectura** (motor por confirmar en Fase 0 — probablemente Postgres)
- Auth: login con lista blanca de correos del equipo (Auth.js o Supabase Auth — decidir en F1)
- IA: Anthropic API (SDK oficial `@anthropic-ai/sdk`) con tool use
- Export: Excel (`exceljs`) y texto listo para WhatsApp/correo

## Reglas no negociables
- **Nunca** commitear secretos. Todo en `.env.local` (local) y Variables de Entorno de Vercel.
- La credencial de BD es **solo lectura**. Aun así, el código valida: solo `SELECT`/`WITH`,
  `statement_timeout`, `LIMIT` forzado, lista blanca de tablas/vistas.
- **Datos personales**: el funnel guarda cédulas, documentos y datos de contacto. El chat con
  IA NO puede ver columnas de PII (cédula, teléfono, correo, documentos). Se expone a la IA
  solo un conjunto de vistas sin PII. Los reportes fijos pueden mostrar PII solo si el
  formato estándar lo requiere y el usuario está autenticado.
- Cada pregunta al chat queda registrada (usuario, pregunta, SQL ejecutado, filas, costo).
- Los números de un reporte del portal deben coincidir con los del pipeline Python anterior
  (pruebas de paridad en `tests/paridad/`).
- No romper nada en la BD ni en los proyectos de Lovable/Avilatek: este portal solo lee.

## Forma de trabajar
- Trabajar por fases (ver `docs/PROYECTO.md`). No saltar a la siguiente sin cerrar los
  criterios de aceptación de la actual.
- Antes de escribir SQL de un reporte, inspeccionar el esquema real y confirmar definiciones
  de negocio en `docs/REPORTES.md`. Si una definición es ambigua, **preguntar a Luis**.
- Respuestas y textos de UI en español.

## Archivos clave
- `docs/PROYECTO.md` — alcance, arquitectura, fases y criterios de aceptación
- `docs/REPORTES.md` — catálogo de reportes estándar (definiciones de negocio + formato)
- `.env.example` — variables necesarias
- `legacy/` — scripts y prompts de la sesión anterior (referencia de lógica y formatos)
