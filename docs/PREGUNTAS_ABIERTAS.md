# Preguntas abiertas — cierre de Fase 0

> Actualizado el 21/11/2026.

## Resueltas por Luis (21/11)
- ✅ D1 Python + matplotlib, D2 Supabase propio, D3 cron 8:30 a. m. Caracas.
- ✅ Regiones: Oriente = Guárico + Sur de Aragua; Occidente = el resto (`region_cosecha`).
- ✅ R01 "N ha cerradas" = ha de lotes con rendimiento definitivo; 2 decimales.
- ✅ R02: precio, umbrales y menciones configurables.
- ✅ R03: motivo por UP; se excluyen registros fusionados/quitados; pendientes con peso de
  Saturno sin corregir.
- ✅ R04: "desvío grande" = rendimiento real que se aparta más de 20% del estimado.
- ✅ Lotes `fuera_programa` excluidos.
- ✅ R05: formato del mensaje real del 16/11.
- ✅ Variables `BUCKET_*` del proyecto grAIn: Luis las quita.

## Pendientes (no bloquean la Fase 1)
1. **Variable de la clave**: sigue como `api_key`; renombrarla a `GRAIN_API_KEY` (y borrar
   `recurso`). Mientras tanto el código puede aceptar ambas.
2. **R05 sin casos**: ¿se envía el mensaje "✅ No hay guías pendientes…" o no se envía nada?
3. **R05 nombre del técnico**: se abrevia a primer nombre + primer apellido, como en el
   mensaje real. ¿Correcto también para nombres de 3 palabras?
4. **R06**: formato propuesto en `docs/REPORTES.md` (no hay mensaje real); validarlo cuando se
   vea en el portal.
5. **R03 motivo por UP + solo agregar**: si una UP ya tiene motivo, no se puede cambiar desde el
   portal. ¿Está bien así?
6. **R02 sin lo financiero**: ¿título exacto con emojis? ¿Mantiene "Fecha de corte" del P&L o
   la fecha de hoy?
7. **R04 "aporte de cada lote al promedio"**: propuesta = rendimiento total con el lote menos
   rendimiento total sin el lote. ¿Coincide con lo que se hacía a mano?
8. **BD auxiliar**: `SUPABASE_URL` / `SUPABASE_SERVICE_ROLE_KEY` apuntan a otro proyecto:
   ¿es la BD auxiliar? Para usarla desde Claude Code hay que permitir ese host en la red del
   entorno.
9. **Gerencia**: OK para enviar nombres de productores y pérdidas a la API de IA en el chat
   (Fase 3; los reportes fijos no usan IA).
