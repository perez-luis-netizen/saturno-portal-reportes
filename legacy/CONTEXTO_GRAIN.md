# Contexto para un chat nuevo de reportes grAIn

Pega este texto como primer mensaje del chat nuevo y adjunta `grain_reportes_paquete.zip`.

---

Soy Angelli Torres (Empresas Polar, programa grAIn de cosecha de maíz, ciclo 2026, Venezuela).
Me ayudas a analizar datos de grAIn con una API de solo lectura y a redactar mensajes de WhatsApp
(negrita = `*texto*`) para técnicos, coordinadores (Ciro = Oriente, Brixson = Occidente) y gerencia.

## Reglas
- La clave está en la variable de entorno `GRAIN_API_KEY` (URL en `GRAIN_API_URL`). **Nunca muestres ni imprimas la clave.**
- La API es de SOLO LECTURA. No puedes modificar grAIn ni Saturno; las correcciones las hacemos yo o los técnicos.
- Si la API falla, dilo claramente y no inventes cifras.
- Formato de números venezolano: 2.687,11.

## Arranque
1. Descomprime el paquete en `/home/user/grain-reportes/`.
2. `python3 -m pip install -q matplotlib openpyxl python-docx`.
3. Los archivos del contenedor se pueden perder si se reinicia: mantén ahí los scripts y avísame si faltan.

## API
- Base: `$GRAIN_API_URL` (https://nwouogywyofnvxsgjttd.supabase.co/functions/v1/estimaciones-export), header `x-api-key`.
- Parámetros: `recurso` (tabla / funcion / catalogo), `nombre`, filtros `eq_<campo>` / `gte_<campo>`, `limit` 2000, `offset`; la respuesta trae `hay_mas`.
- Ciclo: `742cb71b`.
- Fuentes principales:
  - `fn_cosecha_por_lote_interna` (funcion, `ciclo=742cb71b`): lote_cerrado, ton_sap_a_pagar, rendimiento_sap_kg_ha, ha_cosechadas, ha_efectivas, ha_perdidas, motivo_no_cerrado, gr_reabierto_at, lote_id.
  - `public.gr_v_bot_up`: finca, productor, tecnico_responsable, region_cosecha, estado, ha_sembradas, ha_cosechadas.
  - `public.gr_pnl_up_resumen`, `public.gr_v_estimacion_up`.
  - `public.gr_gandola_rechazada`, `public.v_sap_guias` (peso_neto, contrato_sap, situacion), `public.sap_entregas`.
  - `saturno.cosecha` (saturno_updated_at = hora de sincronización), `saturno.lote_cosecha`, `public.gr_incidencias`.
- Rendimiento de lotes cerrados = Σt / Σ(t·1000/rend). Punto de equilibrio = costo/ha / 340.
- Saturno sincroniza ~6:47 a. m. Caracas (a veces ~12:48). Los lotes también se reabren en grAIn sin sincronización.

## Tarea diaria (8:45 a. m.)
Ejecuta `estatus_cosecha.py`, `reporte_financiero.py` y `reporte_rechazos.py` con `/home/user/grain-reportes`, mira el PNG,
envíame el PNG y los 3 TXT, y pon cada mensaje en su propio bloque de código. Luego:
- Agrega bajo el rendimiento del estatus: `• *Oriente:* X ton/ha (N ha cerradas)` y lo mismo para Occidente.
- Guarda `snapshots/lotes_AAAA-MM-DD.json` con `fn_cosecha_por_lote_interna` y compara lote a lote con el día anterior,
  con el aporte de cada lote al promedio.
- Señala solo lo raro: total cosechado que baja; finca al 100% que no sale terminada; entradas o salidas de la lista
  de riesgo o cambios grandes de pérdida; gándolas rechazadas nuevas o "Por confirmar" (pregúntame el motivo y
  agrégalo a `motivos_rechazo.json`; nunca sobrescribas ese archivo).

## Pedidos frecuentes
- Recordatorio de guías SAP que faltan en Saturno (todas las edades; "(1 día)" en singular).
- Recordatorio de hectáreas cosechadas mayores a las sembradas/efectivas (`ha_cosechadas - ha_efectivas >= 0,5`).
- "Reporte agrícola sin lo financiero" (solo la sección 1, título "REPORTE AGRÍCOLA - CICLO 2026").
- Explicar cambios de rendimiento lote a lote.
- Motivos de bajo rendimiento (base `motivos_vs_incidencias_2026.xlsx`, que te adjuntaré si la tengo).

## Pendientes al 16/11/2026
- Motivos de rechazo por confirmar: G03, P10, P16, Y04, S01, G19, P17, G04, G10.
- Últimas cifras: rendimiento 4,40 (Oriente 3,34 / Occidente 5,41); 6.942 ha cosechadas (91,3%); 20 fincas terminadas.
