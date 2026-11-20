# Prompt para arrancar la sesión de Claude Code

Pegar esto como primer mensaje.

---

Vamos a construir el Portal de Reportes grAIn. Lee primero `CLAUDE.md`, `docs/PROYECTO.md`,
`docs/REPORTES.md` y todo `legacy/` (empieza por `legacy/CONTEXTO_GRAIN.md`).

Hoy solo trabajamos la **Fase 0 — Descubrimiento**. No escribas código de producto.

1. Revisa si existe la variable `GRAIN_API_KEY` **sin imprimir su valor** (solo dime si
   existe y si es distinta de "pendiente").
   - Si existe: haz una llamada de prueba a `public.gr_v_bot_up` con `limit=5` y lista los
     campos reales de cada tabla/función que usan los scripts.
   - Si no existe: trabaja con el código y con `legacy/datos/lotes_2026-11-16.json`, y
     marca lo que queda pendiente de validar con la clave.
2. Documenta la lógica de cada script de `legacy/scripts/` (entradas, cálculos, salida) y
   verifica que coincide con `docs/REPORTES.md`. Corrige el doc donde no coincida.
3. Propón cómo cerrar las decisiones D1, D2 y D3 de `docs/PROYECTO.md`. Para D1, comprueba
   si matplotlib cabe en las funciones Python de Vercel.
4. Entrégame: `docs/REPORTES.md` actualizado, `docs/API_GRAIN.md` con recursos y campos, y
   una lista corta de preguntas abiertas (las marcadas con ❓ y las que encuentres).

No avances a la Fase 1 hasta que yo valide.
