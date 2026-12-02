# Preguntas abiertas

> Actualizado el 21/11/2026 (Fase 1).

## Resueltas por Luis
- ✅ D1 Python + matplotlib, D2 Supabase propio, D3 cron 8:30 a. m. Caracas.
- ✅ Regiones; "ha cerradas" con 2 decimales; parámetros de R02 configurables.
- ✅ R03: motivo por UP; fusionadas/quitadas excluidas; pendientes con peso de Saturno sin corregir.
- ✅ R04: desvío grande > 20% del estimado; aporte = rendimiento × ha del lote / ha totales.
- ✅ R05: formato del mensaje del 16/11; sin casos se envía el mensaje "✅ No hay…".
- ✅ R05/R06: fecha límite = hoy + 2 días hábiles (sin sábados ni domingos).
- ✅ Lotes `fuera_programa` excluidos. Clave renombrada a `GRAIN_API_KEY`.
- ✅ `SUPABASE_*` y `BUCKET_*` actuales son de otros proyectos: Luis los elimina.

## Pendientes
1. **BD auxiliar**: Luis creó el proyecto Supabase y corrió `db/migraciones/` en el SQL Editor
   (02/12). Falta confirmar con `select count(*) from portal.motivos_rechazo;` (debe dar 10).
   El entorno de Claude Code no puede conectarse a Postgres (solo HTTPS); `APP_DB_URL` se usará
   desde Vercel (Fase 2).
2. **R02 sin lo financiero** (Luis la revisa más adelante): implementada con los mismos emojis y la fecha de corte del P&L.
   Confirmar al verla.
3. **R06**: formato propuesto (no hay mensaje real); Luis lo revisa más adelante.
4. **R03 motivo por UP + solo agregar**: una UP con motivo no se puede cambiar desde el portal
   (la BD lo impide). Si hiciera falta corregir uno, sería un procedimiento manual con registro.
6. **Gerencia**: OK para enviar nombres y pérdidas a la API de IA en el chat (Fase 3).
