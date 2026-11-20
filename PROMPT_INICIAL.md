# Prompt para arrancar la sesión de Claude Code

Pegar esto como primer mensaje, con `CLAUDE.md`, `docs/`, `.env.example` y `legacy/` ya en
la raíz del repo.

---

Vamos a construir el Portal de Reportes Saturno. Lee primero `CLAUDE.md`,
`docs/PROYECTO.md` y `docs/REPORTES.md`, y revisa todo lo que hay en `legacy/` (scripts,
prompts y ejemplos de reportes de la sesión anterior).

Hoy solo trabajamos la **Fase 0 — Descubrimiento**. No escribas código de producto todavía.

1. Haz un inventario de lo que hacía la sesión anterior: qué reportes generaba, con qué
   lógica, qué variables de entorno usaba y qué formato tenía cada salida.
2. Con `SATURNO_DB_URL` (de `.env.local`), conéctate en solo lectura e inspecciona el
   esquema: tablas, columnas, relaciones, conteo de filas. Marca las columnas con datos
   personales (cédula, teléfono, correo, documentos).
3. Cruza ambos: para cada reporte de `docs/REPORTES.md`, propone qué tablas usa y redacta
   las definiciones de negocio que infieras. Lista como **pregunta para Luis** todo lo que
   sea ambiguo, en vez de asumirlo.
4. Verifica si la credencial es realmente de solo lectura (intenta listar privilegios, NO
   intentes escribir) y dime si conviene pedir a Avilatek un rol dedicado con vistas.
5. Entrégame: (a) `docs/REPORTES.md` actualizado, (b) `docs/ESQUEMA.md` con el mapa de
   tablas y PII, (c) tu lista de preguntas abiertas, y (d) propuesta de vistas sin PII
   para el chat.

Cuando yo valide eso, pasamos a la Fase 1.
