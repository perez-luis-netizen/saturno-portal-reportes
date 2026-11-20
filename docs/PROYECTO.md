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

## 5. Fases

### Fase 0 — Descubrimiento (sin código de producto)
- Leer `legacy/` completo y documentar la lógica de cada reporte
- Si hay `GRAIN_API_KEY`: probar la API y listar campos reales de cada tabla/función.
  Si no hay: trabajar con el snapshot y el código, y listar qué queda pendiente de la clave
- Completar `docs/REPORTES.md` y la lista de preguntas abiertas
- Proponer resolución de D1–D3
- **Aceptación**: Luis valida catálogo y decisiones

### Fase 1 — Motor + catálogo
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
