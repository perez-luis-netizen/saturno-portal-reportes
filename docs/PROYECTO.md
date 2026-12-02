# PROYECTO — Portal de Reportes grAIn

## 1. Ending mind
Cualquier persona del equipo entra al portal a las 8:45 a. m., abre "Reporte del día" y
encuentra listos el estatus de cosecha (texto + gráfico), el reporte financiero y el de
gándolas rechazadas, con las alertas de lo raro respecto al día anterior. Copia cada mensaje
a WhatsApp con un clic. Para preguntas fuera del catálogo, usa el chat. Nadie necesita abrir
Claude ni conocer la clave de la API.

**Métricas de éxito**
- Los 3 reportes diarios + recordatorios frecuentes están en el catálogo
- Paridad: texto idéntico al de los scripts legacy con los mismos datos
- Reporte del día listo antes de las 8:45 a. m. sin intervención manual
- Chat: ≥ 80% de un set de preguntas reales respondidas correctamente

## 2. Alcance
**Dentro**: catálogo de reportes, chat IA híbrido, gestión de motivos de rechazo y notas por
UP, snapshots diarios y comparativo lote a lote, login por lista blanca, log de auditoría.

**Fuera (por ahora)**: escribir en grAIn/Saturno, envío automático por WhatsApp (el portal
deja el texto listo para copiar), roles con permisos distintos.

## 3. Arquitectura
```
[Usuario] → Next.js en Vercel (login) ─┬─ /reportes → Motor de reportes ─┐
                                        └─ /chat     → Anthropic API      │
                                             ├ generar_reporte(id, params)┤
                                             └ consultar_grain(lista blanca)
                                                                          ▼
                                    API grAIn (solo lectura, x-api-key en el servidor)
            BD auxiliar propia: motivos_rechazo · notas_up · snapshots_lotes · log
            Vercel Cron ~8:30 a. m. Caracas: snapshot + reporte del día precalculado
```

## 4. Decisiones abiertas (cerrar en Fase 0 con Luis)

**D1 — Motor de reportes**
| Opción | Pro | Contra |
|---|---|---|
| **A. Python reutilizado (recomendada)**: refactorizar los 3 scripts a funciones que devuelven texto/PNG y exponerlos como funciones Python de Vercel | Lógica ya validada, menor riesgo de diferencias | Dos lenguajes; verificar que matplotlib quepa en el límite de tamaño de Vercel |
| B. Portar todo a TypeScript | Un solo lenguaje | Reescribir lógica delicada (rechazos, pesos de tolva, rendimiento ponderado) con riesgo de errores |

Si matplotlib no cabe: gráfico en el frontend con exportación a PNG.

**D2 — BD auxiliar**: Supabase propio o Neon (plan gratis). Debe ser **distinta** de la de grAIn.

**D3 — Hora del reporte automático**: Saturno sincroniza ~6:47 a. m. (a veces ~12:48).
Propuesta: snapshot y precálculo 8:30 a. m., con aviso si `saturno_updated_at` es de ayer.

### Cierre (Fase 0) — ✅ D1, D2 y D3 aprobadas por Luis el 21/11/2026

**D1 → Opción A (Python reutilizado).** Comprobado:
- matplotlib + dependencias (numpy, pillow, fonttools, kiwisolver, contourpy…) ocupan
  **~139 MB descomprimidos** (medido con wheels manylinux, Python 3.12). La documentación de
  Vercel fija **500 MB** para bundles de funciones Python (250 MB el límite general de
  funciones): cabe con margen, incluso en el límite general.
- La paridad es más fácil en Python: los scripts dependen de `round()` bancario y del
  formateo de floats de Python; en TypeScript habría que replicarlos a mano.
- Forma: un paquete `motor/` con funciones puras `datos → texto/PNG` (sin red ni archivos),
  más una capa fina que llama a la API. Las mismas funciones las usan las pruebas de paridad,
  la función de Vercel y el cron. Next.js llama a la función Python por HTTP interno.
- Tiempo de ejecución medido con la clave (20/11): cada fuente completa responde en
  0,3–1,0 s y los tres scripts corren sin error contra la API → no es un riesgo. Si el
  arranque en frío con matplotlib molesta, generar el PNG en el precálculo del cron y
  guardarlo.

**D2 → Supabase propio (plan gratis), proyecto distinto del de grAIn.** Motivos: mismo
proveedor que el equipo ya conoce, Postgres + panel para revisar datos a mano, y Auth
disponible si luego hace falta. Neon es equivalente técnicamente; elegir Supabase salvo que
TI prefiera no tener dos proyectos Supabase. Tablas iniciales: `motivos_rechazo` (solo
insertar, con autor y fecha; el vigente es el más reciente por clave), `notas_up`,
`snapshots_lotes` (JSON por día), `snapshots_reportes`, `log`.

**D3 → Cron a las 8:30 a. m. Caracas = `30 12 * * *` UTC** (Venezuela no cambia de hora).
- Antes de calcular, leer `saturno.cosecha.saturno_updated_at`: si es anterior a hoy, el
  reporte se genera igual pero con aviso visible "Saturno no ha sincronizado hoy (última:
  …)", y botón "Recalcular" para después de la sincronización de ~12:48.
- Margen: Vercel puede retrasar unos minutos la ejecución; a las 8:30 queda tiempo antes
  de las 8:45. Si el cron falla, el portal calcula al abrir "Reporte del día".

## 5. Fases

### Fase 0 — Descubrimiento (sin código de producto)
- Leer `legacy/` completo y documentar la lógica de cada reporte
- Si hay `GRAIN_API_KEY`: probar la API y listar campos reales de cada tabla/función.
  Si no hay: trabajar con el snapshot y el código, y listar qué queda pendiente de la clave
- Completar `docs/REPORTES.md` y la lista de preguntas abiertas
- Proponer resolución de D1–D3
- **Aceptación**: Luis valida catálogo y decisiones

### Fase 1 — Motor + catálogo (✅ aceptada el 02/12/2026, ver "Estado de la Fase 1")
- Refactorizar los scripts en funciones puras (datos → texto/PNG) con pruebas de paridad
- Implementar R01–R03 y sus variantes; luego R05 y R06
- BD auxiliar con motivos (solo agregar) y notas por UP, migrando los JSON de `legacy/datos/`
- **Aceptación**: paridad 100% contra los scripts legacy

### Fase 2 — Portal
- Scaffold Next.js + login lista blanca + pantallas: Reporte del día, Catálogo, Motivos/Notas
- Botón "copiar para WhatsApp" por mensaje; descarga PNG
- Snapshots diarios + comparativo lote a lote (R04) + Vercel Cron
- **Aceptación**: el equipo genera los reportes desde el portal una semana seguida

### Fase 3 — Chat IA
- `/api/chat` con tools `generar_reporte` y `consultar_grain` (lista blanca, paginación,
  límite de filas)
- Set de evaluación con 20–30 preguntas reales
- Límite diario por usuario y log de costo
- **Aceptación**: ≥ 80% del set correcto; la clave nunca aparece en respuestas ni logs

### Fase 4 — Extensiones (opcional)
- R07 motivos de bajo rendimiento (requiere `motivos_vs_incidencias_2026.xlsx`)
- Envío por correo; multi-ciclo (cuando arranque el ciclo 2027)

## 6. Riesgos
| Riesgo | Mitigación |
|---|---|
| La IA inventa cifras | Catálogo primero; la IA solo redacta sobre datos devueltos |
| Fuga de la API key | Solo en servidor; revisar que no esté en logs, respuestas ni bundle del cliente |
| Diferencias con los scripts validados | Pruebas de paridad con snapshot fijo |
| Saturno no sincronizó | Mostrar hora de `saturno_updated_at` y avisar si es vieja |
| Datos sensibles (pérdidas por productor) enviados a IA externa | Confirmar con gerencia; login obligatorio |
| Lotes reabiertos en grAIn sin sincronización | Señalarlo en el comparativo (`gr_reabierto_at`) |

## 7. Estado de la Fase 1 (21/11/2026)
- **Motor** (`motor/`, Python puro): R01 (texto + PNG), R02 (+ variante agrícola), R03, R05,
  R06. Cada reporte = `cargar_rXX(cliente, opciones)` (API) + `texto(datos, hoy, opciones)`
  (función pura). CLI: `python -m motor todos`.
- **Paridad 100%**: con `Opciones.legacy()` el motor da el mismo texto y el mismo PNG (bytes
  idénticos) que los scripts de `legacy/scripts/`, ejecutados sin modificar sobre el mismo
  fixture: datos reales del 20/11 y dos fixtures sintéticos que cubren las ramas que el día no
  toca (pendientes, > 80 t, UP por contrato, "Sin región", por iniciar, "Rend. estimado",
  fincas en palabras, sin riesgo, motivo por ticket y por defecto).
- **Correcciones aprobadas**: activas por defecto, cada una con su prueba (`tests/test_correcciones.py`).
- **R05** reproduce idéntico el mensaje real del 16/11 (`tests/datos/r05_mensaje_2026-11-16.txt`).
- **BD auxiliar**: `db/migraciones/` (esquema `portal`; motivos de solo agregar forzados por
  trigger; RLS) probado contra Postgres 16 local. `AlmacenPostgres` listo; mientras no exista la
  BD, el motor lee `legacy/datos/` (`AlmacenJSON`).
- **BD auxiliar** ✅ creada en Supabase (proyecto propio, distinto de grAIn) y migrada desde el
  SQL Editor el 02/12: `portal.motivos_rechazo` con los 10 motivos legacy.
- **Fase 1 aceptada el 02/12/2026.** R04 pasa a la Fase 2 (requiere snapshots).
