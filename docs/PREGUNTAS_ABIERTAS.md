# Preguntas abiertas — cierre de Fase 0

> Actualizado el 21/11/2026, después de validar la API con la clave y ejecutar los scripts
> legacy contra datos reales.

## Resueltas por Luis (21/11)
- ✅ Regiones: Oriente = Guárico + Sur de Aragua; Occidente = el resto (`region_cosecha`).
- ✅ R01 "N ha cerradas" = ha de lotes cuyo rendimiento ya es definitivo y cuenta para el
  rendimiento; 2 decimales.
- ✅ R02: precio, umbrales y menciones configurables.
- ✅ R03: el motivo se asigna por UP.
- ✅ R04: "desvío grande" = rendimiento real que se aparta más de 20% del estimado.
- ✅ Clave de la API cargada en el entorno (ver punto 6).

## Pendientes
1. **D1, D2, D3**: validar las propuestas de `docs/PROYECTO.md` §4 (Python + matplotlib,
   Supabase propio, cron 8:30 a. m.). Es lo que falta para pasar a la Fase 1.
2. **R03 — gándolas fusionadas** ⚠️: el script suma también los registros fusionados
   (`gr_fusionada_en`), con lo que cuenta dos veces ≈ 185 t (5 registros en G20, G04, G22,
   G15, G07). ¿Los excluimos (y también los `gr_quitada_at`)? Recomiendo **sí**, aunque rompe
   la paridad exacta con el script: se documentaría como corrección aprobada.
3. **R03 — peso de pendientes** ⚠️: SAP registra todos los rechazos con `peso_neto = 0`, así
   que la regla "si Saturno > 80 t usar peso SAP" deja la gándola en 0 t. ¿Qué peso usamos en
   ese caso: tope de 80 t, `ton_saturno` sin corregir, o mostrar "s/d"?
4. **Lotes `fuera_programa`** (campo nuevo; 5 lotes de G10): ¿se excluyen de avance,
   rendimiento y "fincas terminadas"?
5. **Pregunta 7 de ayer** ("probablemente, aunque hasta ahora solo se sabe de 4"): ¿a qué se
   refieren los 4? ¿Hay un mensaje real ya enviado de R05 (guías SAP sin Saturno) y de R06
   (ha cosechadas > efectivas) para copiar el formato?
6. **Variables del entorno**:
   - La clave quedó como `api_key`; los scripts y el portal esperan `GRAIN_API_KEY`.
     Renombrarla (y borrar `recurso`, que no hace falta).
   - `BUCKET_URL`/`BUCKET_SECRET` apuntan al **mismo proyecto Supabase de grAIn**. El portal es
     de solo lectura sobre grAIn: ¿para qué son? Si no hacen falta, mejor quitarlas.
   - `SUPABASE_URL` / `SUPABASE_SERVICE_ROLE_KEY` son de otro proyecto: ¿es la BD auxiliar
     (D2)? `NEXT_PUBLIC_SUPABASE_URL` está vacía. Para usarla desde aquí habrá que permitir
     ese host en la red del entorno (Fase 1).
7. **R03 motivo por UP + solo agregar**: si una UP ya tiene motivo y aparece un rechazo por
   otra causa, el motivo existente no se puede cambiar. ¿Está bien así?
8. **R02 sin lo financiero**: ¿título exacto con emojis? ¿Mantiene "Fecha de corte" del P&L o
   la fecha de hoy?
9. **R04 "aporte de cada lote al promedio"**: propuesta = rendimiento total con el lote menos
   rendimiento total sin el lote. ¿Coincide con lo que se hacía a mano?
10. **Gerencia**: OK para enviar nombres de productores y pérdidas a la API de IA en el chat
    (los reportes fijos no usan IA).
