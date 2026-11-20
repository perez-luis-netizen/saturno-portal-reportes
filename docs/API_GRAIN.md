# API de lectura de grAIn — recursos y campos

> Estado Fase 0 (20/11/2026): **sin `GRAIN_API_KEY`** en el entorno. Lo que sigue sale del
> código de `legacy/scripts/`, de `legacy/CONTEXTO_GRAIN.md` y del snapshot
> `legacy/datos/lotes_2026-11-16.json`. 🔑 = pendiente de validar con la clave.
> Verificado: el host responde; sin clave devuelve `HTTP 401
> {"error":"missing_api_key","mensaje":"Falta el header x-api-key."}`.

## Conexión
- URL: `GRAIN_API_URL` = `https://nwouogywyofnvxsgjttd.supabase.co/functions/v1/estimaciones-export`
  (Supabase Edge Function).
- Método `GET`, header `x-api-key: $GRAIN_API_KEY` (solo en el servidor).
- Parámetros de consulta:
  | Parámetro | Uso |
  |---|---|
  | `recurso` | `tabla` · `funcion` · `catalogo` |
  | `nombre` | tabla con esquema (`public.gr_v_bot_up`, `saturno.lote_cosecha`) o nombre de función |
  | `eq_<campo>` | filtro de igualdad |
  | `gte_<campo>` | filtro mayor o igual (usado con fechas ISO) |
  | `ciclo` | argumento de las funciones (no lleva prefijo `eq_`) |
  | `limit` | máx. 2000 |
  | `offset` | paginación |
- Respuesta: `{"ok": true, "data": [...], "hay_mas": bool}`. Los scripts paginan mientras
  `hay_mas` sea verdadero, de 2000 en 2000. Con `ok = false` abortan mostrando la respuesta.
- 🔑 Pendiente: formato de error con clave inválida, qué devuelve `recurso=catalogo`, si hay
  límite de tasa, otros operadores (`lte_`, `in_`, orden), tiempos de respuesta de tablas
  grandes (`saturno.lote_cosecha`).
- ⚠️ El nombre del filtro de ciclo **no es uniforme**: `eq_ciclo_id` en `gr_v_bot_up`,
  `gr_v_estimacion_up`, `gr_pnl_up_resumen`; `eq_ciclo_cosecha_id` en `v_sap_guias`,
  `gr_gandola_rechazada`; `ciclo` en la función; `saturno.lote_cosecha` no se filtra (se usa
  el sufijo de `unidad_produccion_v`). Ciclo actual: `742cb71b` (¿es el id completo o un
  prefijo? 🔑).

## Recursos

### `fn_cosecha_por_lote_interna` (funcion, `ciclo=742cb71b`) — ✅ campos confirmados por snapshot
Una fila por lote (265 al 16/11, 35 UP). Usado por R01, R02, R04, R06.

| Campo | Tipo | Nulos | Notas |
|---|---|---|---|
| `lote_id` | texto | 0 | `L01-B01-742cb71b` (lote-UP-ciclo); clave para R04 |
| `up_code` | texto | 0 | `B01` |
| `up_estado` | texto | 0 | estado (Guárico, Portuguesa, …) |
| `codigo_lote`, `nombre_lote` | texto | 0 | `L01 El Guasimo` / `El Guasimo` |
| `nombre_finca`, `nombre_agricultor` | texto | 0 | datos personales: no exponer fuera de login |
| `ha_lote`, `numero_ha`, `ha_sembradas` | número | 0 | casi siempre iguales (5 lotes difieren `ha_lote`≠`ha_sembradas`) |
| `ha_perdidas` | número | 0 | |
| `ha_efectivas` | número | 0 | = sembradas − perdidas |
| `ha_cosechadas` | número | 0 | R06 compara contra `ha_efectivas` |
| `avance_ha_pct` | número | 5 | |
| `avance_efectivo_pct` | número | 0 | |
| `lote_cerrado` | bool | 0 | 178 cerrados / 87 abiertos |
| `cierre_manual`, `cierre_manual_at` | bool, timestamptz | — | 16 con cierre manual |
| `cosecha_completa` | bool | 0 | |
| `estado_lote` | texto | 0 | `conciliado`, `conciliado_parcial`, `por_cosechar`, `cosechado_sin_conciliar` |
| `motivo_no_cerrado` | texto | 178 | "falta cosechar (117 de 123 ha efectivas)", "por cosechar", "reabierto", "hay guías sin par en SAP", "gándola rechazada sin recolocar" |
| `gr_reabierto` | bool | 0 | 15 en true |
| `gr_reabierto_at` | timestamptz | 237 | 28 con fecha (también lotes que ya no están reabiertos) |
| `ton_sap_a_pagar` | número | 21 | t SAP; base del rendimiento |
| `rendimiento_sap_kg_ha` | entero | 87 | todos los cerrados lo tienen; = t SAP·1000 / ha sembradas |
| `rendimiento_kg_ha` | entero | 17 | rendimiento Saturno (no se usa en los scripts) |
| `motivo_sin_rendimiento_sap` | texto | 265 | siempre nulo al 16/11 |
| `ton_saturno` | número | 0 | |
| `guias`, `guias_conciliadas`, `gandolas` | entero | 0 | |
| `guias_rechazadas_pendientes` | lista de texto | 0 | ej. `PS11-202611071311500453`; 4 lotes con datos |
| `destinos` | texto | 17 | planta (ej. Chivacoa) |
| `fecha_primera`, `fecha_ultima` | fecha | 17 | |

### `public.gr_v_bot_up` (tabla, `eq_ciclo_id`) — 🔑
Una fila por UP. R01, R02, R03 (y propuesto para R05/R06).
| Campo | Usado en | Notas |
|---|---|---|
| `codigo_up` | todos | clave de unión con `up_code` |
| `finca`, `productor` | R01, R02, R03 | |
| `estado` | R01 (PNG) | |
| `region_cosecha` | R01, R03 | `Oriente` / `Occidente` / nulo |
| `ha_sembradas`, `ha_cosechadas` | R01, R02 | pueden ser nulos (se toman como 0) |
| `inicio_cosecha` | R02 | fecha o nulo |
| `tecnico_responsable` | (R05, R06 propuestos) | según `CONTEXTO_GRAIN.md` |

### `public.gr_v_estimacion_up` (tabla, `eq_ciclo_id`) — 🔑
R02. `unidad_produccion_id` (código UP = parte antes del primer `-`), `rendimiento_ponderado_kg_ha`.

### `public.gr_pnl_up_resumen` (tabla, `eq_ciclo_id`, `gte_fecha_referencia`) — 🔑
R02. Varias filas por UP (una por fecha). `codigo_up`, `fecha_referencia` (fecha ISO),
`ha_sembradas`, `costo_total_real` (USD).

### `public.v_sap_guias` (tabla) — 🔑
R03 (y R05 propuesto). Filtros usados: `eq_ciclo_cosecha_id` + `eq_situacion=RECHAZADO`;
`eq_contrato_sap` (sin ciclo).
`ticket_sap` (texto con ceros a la izquierda, ej. `0000937755`), `up_code` (nulo si la guía
no está en Saturno), `fecha_entrega` (¿fecha o timestamp? 🔑), `peso_neto` (¿t o kg? 🔑 —
el script lo trata como t), `guia_insai`, `contrato_sap`, `situacion`.
Puede haber varias filas por ticket (una por guía) 🔑.

### `public.gr_gandola_rechazada` (tabla, `eq_ciclo_cosecha_id`) — 🔑
R03. `id`, `gr_grupo_id`, `ticket_sap` (nulo si no se registró), `up_code`, `registrado_at`
(timestamp; se toma `[:10]` → ¿UTC? 🔑), `guia_cosecha`, `peso_rechazado_t`, `comprador`,
`precio_usd_t`.

### `saturno.lote_cosecha` (tabla, sin filtro) — 🔑
R03. Una fila por carga de tolva. `guia_cosecha`, `unidad_produccion_v` (termina en el
ciclo), `tolva_numero`, `tolva_capacidad` (t = número × capacidad), `lote_id` (3 primeros
caracteres = código de lote). ⚠️ Se descarga entera: medir tamaño y tiempo.

### Otros recursos citados en `CONTEXTO_GRAIN.md` (no usados por los scripts) — 🔑
| Recurso | Para qué |
|---|---|
| `saturno.cosecha` | `saturno_updated_at` = hora de la última sincronización (aviso de datos viejos, D3) |
| `public.sap_entregas` | posible fuente de R05 |
| `public.gr_incidencias` | R07 (Fase 4) |

## Lista blanca propuesta para la tool `consultar_grain` (Fase 3)
`fn_cosecha_por_lote_interna`, `public.gr_v_bot_up`, `public.gr_v_estimacion_up`,
`public.gr_pnl_up_resumen`, `public.gr_gandola_rechazada`, `public.v_sap_guias`,
`saturno.cosecha`, `public.gr_incidencias`. Excluir `saturno.lote_cosecha` del chat (tabla
grande sin filtro de ciclo) salvo que se confirme un filtro eficiente.

## Validación pendiente con la clave (checklist)
1. `recurso=catalogo` → lista real de tablas/funciones disponibles.
2. `public.gr_v_bot_up` con `limit=5` → campos reales; confirmar `region_cosecha` de cada UP
   (¿G07 y S01 de Sur de Aragua = Oriente?).
3. Una fila de cada tabla de la sección anterior (`limit=1`) para confirmar nombres y tipos.
4. Conteo y tiempo de `saturno.lote_cosecha` completo.
5. Capturar en un mismo momento **todas** las fuentes de R01–R03 como fixtures de paridad
   (hoy solo existe el snapshot de lotes).
