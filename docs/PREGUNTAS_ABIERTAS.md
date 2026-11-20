# Preguntas abiertas — cierre de Fase 0

> Para Luis (y Angelli donde aplique). 🔑 = se resuelve con `GRAIN_API_KEY`, sin preguntar a nadie.

## Bloqueantes
1. **`GRAIN_API_KEY`**: no está en el entorno de Claude Code. Sin ella no se pueden confirmar
   campos (`docs/API_GRAIN.md`) ni capturar fixtures de paridad de R02 y R03.
2. **D1, D2, D3**: validar las propuestas de `docs/PROYECTO.md` §4.

## Reglas de negocio
3. **R01 agregado por región**: en `• *Oriente:* X ton/ha (N ha cerradas)`, ¿N son las ha
   sembradas de los lotes cerrados (2.233 / 2.341 al 16/11) u otra medida? ¿Cuántos decimales?
4. **Regiones**: ¿Oriente = Guárico + Sur de Aragua (G07, S01) y Occidente = el resto? Con esa
   agrupación salen exactos 3,34 y 5,41. 🔑 confirmar `region_cosecha`.
5. **R02 configurables**: ¿hacemos editables en el portal el precio (340), el umbral rojo
   (10.000 USD), el umbral de nombre (70%) y las menciones fijas a dos personas?
6. **R02 sin lo financiero**: ¿título exacto con emojis? ¿mantiene "Fecha de corte" del P&L o
   la fecha de hoy?
7. **R03 pendiente sin guía en Saturno**: hoy sale con 0 t (no usa el peso neto SAP). ¿Es
   intencional?
8. **R03 motivo por UP**: un motivo por UP se aplica a **todas** las gándolas de esa UP,
   incluso las nuevas. ¿En el portal se asigna por UP o por ticket? (Recomiendo por ticket,
   y por UP solo como valor por defecto.)
9. **R04**: umbral de "cambio grande de pérdida" (¿USD absolutos, % o ambos?) y definición de
   "aporte de cada lote al promedio".
10. **R05**: ¿hay un mensaje real ya enviado para usar como plantilla? ¿Incluye guías
    rechazadas? ¿Va agrupado por técnico?
11. **R06**: formato y destinatario (¿técnico responsable?). Ojo: G05 tiene ha cosechadas ≈ 2×
    ha efectivas en 4 lotes; ¿es un error conocido de datos?

## Datos / API 🔑
12. Qué devuelve `recurso=catalogo`; operadores de filtro disponibles además de `eq_`/`gte_`.
13. `v_sap_guias.peso_neto`: ¿toneladas o kg? `fecha_entrega`: ¿fecha o timestamp?
14. `gr_gandola_rechazada.registrado_at`: ¿UTC? (la fecha se corta a 10 caracteres y podría
    caer en el día siguiente después de las 8 p. m. de Caracas).
15. Tamaño y tiempo de `saturno.lote_cosecha` completa (R03 la descarga entera).

## Producto / gerencia
16. OK de gerencia para enviar nombres de productores y pérdidas a la API de IA en el chat
    (los reportes fijos no usan IA).
17. Las rutas de `motivos_rechazo.json` / `notas_up.json`: los scripts las buscan junto al
    script, pero están en `legacy/datos/`. Para las pruebas de paridad se copiarán; ¿la última
    versión de `motivos_rechazo.json` es la del repo (10 UP)?
