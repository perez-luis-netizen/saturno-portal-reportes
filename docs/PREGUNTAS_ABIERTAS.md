# Preguntas abiertas

> Actualizado el 21/11/2026 (Fase 1).

## Resueltas por Luis
- ✅ D1 Python + matplotlib, D2 Supabase propio, D3 cron 8:30 a. m. Caracas.
- ✅ Regiones; "ha cerradas" con 2 decimales; parámetros de R02 configurables.
- ✅ R03: motivo por UP; fusionadas/quitadas excluidas; pendientes con peso de Saturno sin corregir.
- ✅ R04: desvío grande > 20% del estimado; aporte = rendimiento × ha del lote / ha totales.
- ✅ R05: formato del mensaje del 16/11; sin casos se envía el mensaje "✅ No hay…".
- ✅ Lotes `fuera_programa` excluidos. Clave renombrada a `GRAIN_API_KEY`.
- ✅ `SUPABASE_*` y `BUCKET_*` actuales son de otros proyectos: Luis los elimina.

## Pendientes
1. **BD auxiliar (bloquea la aceptación de la Fase 1)**: crear un proyecto Supabase nuevo
   (plan gratis) solo para el portal y pasar su cadena de conexión Postgres como `APP_DB_URL`
   en el entorno, y permitir su host en la red del entorno. Con eso aplico
   `db/migraciones/` y migro los motivos.
2. **R02 sin lo financiero**: implementada con los mismos emojis y la fecha de corte del P&L.
   Confirmar al verla.
3. **R06**: formato propuesto (no hay mensaje real); validar al verlo.
4. **R03 motivo por UP + solo agregar**: una UP con motivo no se puede cambiar desde el portal
   (la BD lo impide). Si hiciera falta corregir uno, sería un procedimiento manual con registro.
5. **Fecha límite de R05/R06**: por defecto hoy + 2 días, aunque caiga en fin de semana
   (hoy daría "domingo 22/11"). ¿Saltamos sábados y domingos?
6. **Gerencia**: OK para enviar nombres y pérdidas a la API de IA en el chat (Fase 3).
