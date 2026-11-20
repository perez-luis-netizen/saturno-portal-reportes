# Catálogo de reportes estándar — grAIn ciclo 2026

> Fuente: `legacy/CONTEXTO_GRAIN.md` y `legacy/scripts/`. Fase 0: confirmar campos reales y
> resolver las preguntas marcadas con ❓.

## Reglas comunes
- Ciclo por defecto `742cb71b`. Hora de Venezuela (UTC-4).
- Números venezolanos `2.687,11`; negrita WhatsApp `*texto*`.
- **Rendimiento de lotes cerrados** = Σ t SAP / Σ (t SAP · 1000 / rendimiento_sap_kg_ha),
  solo lotes con `lote_cerrado` y rendimiento SAP.
- **Punto de equilibrio** (t/ha) = costo real por ha / precio (340 USD/t por defecto).

---

## R01 — Estatus diario de cosecha
- **Script**: `estatus_cosecha.py` → TXT + PNG
- **Fuentes**: `public.gr_v_bot_up`, `fn_cosecha_por_lote_interna`
- **Contenido**: ha cosechadas y % total; avance Oriente/Occidente; rendimiento de lotes
  cerrados; fincas que terminaron con su rendimiento. PNG: rendimiento por finca agrupado
  por estado + % cosechado.
- **Agregado que hoy se hace a mano** (incorporarlo al reporte): bajo el rendimiento,
  `• *Oriente:* X ton/ha (N ha cerradas)` y lo mismo para Occidente.

## R02 — Reporte agrícola y financiero
- **Script**: `reporte_financiero.py`
- **Parámetros**: precio USD/t (340), umbral rojo (10.000 USD), umbral para mostrar nombre
  de finca (70%), menciones (hoy fijas en el código ❓ hacerlas configurables)
- **Fuentes**: `gr_v_bot_up`, `fn_cosecha_por_lote_interna`, `gr_v_estimacion_up`,
  `gr_pnl_up_resumen` (últimos 7 días, la fecha más reciente por UP)
- **Variante "sin lo financiero"**: solo sección 1, título `REPORTE AGRÍCOLA - CICLO 2026`
- **Usa** `notas_up` (nota opcional por UP)

## R03 — Gándolas rechazadas
- **Script**: `reporte_rechazos.py`
- **Fuentes**: `v_sap_guias` (situacion = RECHAZADO), `gr_gandola_rechazada`,
  `saturno.lote_cosecha`, `gr_v_bot_up`
- **Lógica sensible**: unión por ticket SAP; pendiente vs. vendida; si Saturno da > 80 t se
  usa el peso neto SAP; UP faltante se toma del contrato SAP; normalización de compradores
- **Usa** `motivos_rechazo` (por UP, por ticket, por defecto). Lo que falte = "Por confirmar"
- **En el portal**: pantalla para asignar motivo a los "Por confirmar" (solo agregar)
- **Pendientes al 16/11**: G03, P10, P16, Y04, S01, G19, P17, G04, G10

## R04 — Comparativo lote a lote vs. día anterior (alertas)
- **Hoy**: se hacía a mano guardando `snapshots/lotes_AAAA-MM-DD.json`
- **Contenido**: cambio por lote y aporte de cada lote al promedio de rendimiento
- **Señalar solo lo raro**: total cosechado que baja; finca al 100% que no sale terminada;
  entradas/salidas de la lista de riesgo o cambios grandes de pérdida; gándolas rechazadas
  nuevas o "Por confirmar"; lotes reabiertos (`gr_reabierto_at`)
- ❓ Definir umbral de "cambio grande de pérdida"

## R05 — Recordatorio de guías SAP que faltan en Saturno
- Todas las edades; "(1 día)" en singular
- ❓ Definir cruce exacto (guías de `v_sap_guias` / `sap_entregas` sin match en
  `saturno.lote_cosecha`) y formato del mensaje

## R06 — Recordatorio de hectáreas cosechadas mayores a las efectivas
- Condición: `ha_cosechadas - ha_efectivas >= 0,5` (por lote)
- ❓ Formato del mensaje y destinatarios (técnico responsable)

## R07 — Motivos de bajo rendimiento (Fase 4)
- Base: `motivos_vs_incidencias_2026.xlsx` (no disponible aún) + `public.gr_incidencias`

---

## Preguntas para el chat (set de evaluación — completar con el equipo)
1. ¿Por qué cambió el rendimiento de Occidente desde ayer? ¿Qué lotes lo explican?
2. ¿Qué fincas de Guárico tienen menos de 50% cosechado?
3. ¿Cuántas toneladas rechazadas por aflatoxina van en Oriente?
4. ...
