# API de lectura de grAIn — recursos y campos

> Validado con la clave el 20/11/2026 (≈ 23:00 Caracas). Columnas y tipos tomados de
> `recurso=catalogo`; conteos y nulos, de la descarga completa del ciclo `742cb71b`.
> Las citas en *cursiva* son descripciones del propio catálogo.

## Conexión
- URL: `GRAIN_API_URL` = `https://nwouogywyofnvxsgjttd.supabase.co/functions/v1/estimaciones-export`
  (Supabase Edge Function `estimaciones-export`).
- Método `GET`, header `x-api-key` (solo en el servidor). Sin header: `HTTP 401
  {"error":"missing_api_key","mensaje":"Falta el header x-api-key."}`.
- ⚠️ En el entorno de Claude Code la clave está guardada como **`api_key`**, pero los scripts
  y `.env.example` esperan **`GRAIN_API_KEY`**. Renombrarla en la configuración del entorno.
- Parámetros:
  | Parámetro | Uso |
  |---|---|
  | `recurso` | `tabla` · `funcion` · `catalogo` |
  | `nombre` | tabla o vista con esquema (`public.gr_v_bot_up`) o función (`fn_cosecha_por_lote_interna`) |
  | `eq_<campo>` | igualdad |
  | `gte_<campo>` | mayor o igual (fechas ISO) |
  | `ciclo` | argumento de la función (`p_ciclo text`) |
  | `limit` | máx. 2000 · `offset` para paginar |
- Respuesta de `tabla`: `ok`, `recurso`, `nombre`, `total`, `limit`, `offset`, `hay_mas`, `orden`
  (columna por la que ordena), `reglas_saturno_aplicadas`, `data`. La de `funcion` no trae
  `orden` ni `reglas_saturno_aplicadas`.
- **`reglas_saturno_aplicadas: true`** en tablas `saturno.*`: la API ya filtra las filas
  borradas (`saturno.lote_cosecha`: 2.204 filas servidas vs. ~2.241 en el catálogo, 0 con
  `gr_source_deleted_at`).
- `recurso=catalogo`: `{total_tablas: 307, total_funciones: 1, tablas: [{tipo, nombre,
  columnas: [{nombre, tipo}], descripcion, filas_aprox}], funciones: [...]}`. Esquemas:
  `public` (177), `saturno` (60), `clima` (37), `funnel` (20), `lab` (13). Útil para la tool
  del chat: las descripciones traen reglas de uso.
- Tiempos medidos: cada fuente completa del ciclo responde en **0,3 – 1,0 s** (la más
  grande, `saturno.lote_cosecha`, 2 páginas en 1,0 s).
- ⚠️ El filtro de ciclo **no es uniforme**: `eq_ciclo_id` (`gr_v_bot_up`, `gr_v_estimacion_up`,
  `gr_pnl_up_resumen`), `eq_ciclo_cosecha_id` (`v_sap_guias`, `gr_gandola_rechazada`,
  `sap_entregas`, `saturno.cosecha`, `gr_incidencias`), `ciclo` (función).
  `saturno.lote_cosecha` no tiene ciclo: se filtra por el sufijo de `unidad_produccion_v`
  (1.651 de 2.204 filas son del ciclo actual).

## Recursos usados por los reportes

### `fn_cosecha_por_lote_interna` (funcion, `ciclo`) — R01, R02, R04, R06
*Cosecha por lote con estado de cierre y rendimiento SAP: los mismos números del módulo de
Cosecha de grAIn.* 265 lotes, 35 UP.

| Campo | Tipo | Notas |
|---|---|---|
| `lote_id` | texto | `L01-B01-742cb71b`; clave para R04 |
| `up_code`, `up_estado` | texto | |
| `codigo_lote`, `nombre_lote`, `nombre_finca`, `nombre_agricultor` | texto | datos personales |
| `ha_lote`, `numero_ha`, `ha_sembradas`, `ha_perdidas`, `ha_efectivas`, `ha_cosechadas` | número | efectivas = sembradas − perdidas |
| `avance_ha_pct` (nulos), `avance_efectivo_pct` | número | |
| `lote_cerrado`, `cosecha_completa`, `cierre_manual` | bool | |
| `cierre_manual_at`, `gr_reabierto_at` | timestamptz | |
| `gr_reabierto` | bool | |
| `estado_lote` | texto | `conciliado`, `conciliado_parcial`, `por_cosechar`, `cosechado_sin_conciliar` |
| `motivo_no_cerrado`, `motivo_sin_rendimiento_sap` | texto | |
| `ton_sap_a_pagar`, `ton_saturno` | número | |
| `rendimiento_sap_kg_ha`, `rendimiento_kg_ha` | entero | SAP = t SAP·1000 / ha sembradas |
| `guias`, `guias_conciliadas`, `gandolas` | entero | |
| `guias_rechazadas_pendientes` | lista | |
| `destinos`, `fecha_primera`, `fecha_ultima` | texto / fecha | |
| **`fuera_programa`** | bool | **Nuevo** (no está en el snapshot del 16/11). Hoy: 5 lotes de G10 en `true`, abiertos. Los scripts no lo usan. |

### `public.gr_v_bot_up` (vista, `eq_ciclo_id`) — R01, R02, R03
*FUENTE LIMPIA: maestro de UP. Una fila por (ciclo_id, codigo_up) productiva: excluye el
espejo de pruebas ffff0001, las filas borradas en Saturno y las 9 UP fijas del portal (T01,
P24, G21, G06, B02, B03, EP, G13, L02).* 35 filas en el ciclo (55 sin filtro).

`ciclo_id`, `codigo_up`, `unidad_produccion_id` (`P11-742cb71b`), `finca`, `productor`,
`estado`, `region`, `region_cosecha`, `ha_polar_efec`, `ha_totales_finca`, `lotes_vivos`,
`lotes_con_cosecha`, `ha_sembradas`, `ha_cosechadas`, `toneladas_saturno`,
`inicio_cosecha` (**bool**), `tecnico_responsable`, `tecnico_jerarquia`, `tecnicos_apoyo`,
`coordinador`, `gerente`, `es_ciclo_activo`.
- `region_cosecha` (la que usan los scripts) = Oriente: Guárico + Sur de Aragua; Occidente:
  Portuguesa, Yaracuy, Lara, Barinas, Cojedes. ✅ confirmado por Luis y por los datos. (`region`
  según el catálogo pone Cojedes en Oriente, pero hoy coincide con `region_cosecha`.)
- `ha_sembradas` sin nulos en 2026 (en 2025 puede ser NULL).
- Técnicos, coordinador y gerente son nombres y solo valen para el ciclo activo.

### `public.gr_v_estimacion_up` (vista, `eq_ciclo_id`) — R02, R04
*Estimación de cosecha (coqueo) por UP.* 35 filas.
`ciclo_id`, `unidad_produccion_id`, `lotes_evaluados`, `lotes_sin_superficie`,
`superficie_evaluada_ha`, `rendimiento_ponderado_kg_ha` (sin nulos), `produccion_estimada_t`,
`ultima_carga_at`.

### `public.gr_pnl_up_resumen` (tabla, `eq_ciclo_id`, `gte_fecha_referencia`) — R02
*Serie diaria: una fila por (ciclo_id, codigo_up, fecha_referencia). Filtrar fecha_referencia
= la máxima del ciclo (<= hoy en Caracas). costo_total_real es PROYECTADO en las UP que no
están cosechando.* 35 filas por día.
`ciclo_id`, `unidad_produccion_id`, `codigo_up`, `fecha_referencia` (date, llega como texto
ISO), `is_cosechando`, `ha_sembradas`, `costo_{insumos,mecanizacion,financiamiento,total}_{plan,real}`,
`pct_desviacion`, `calculado_at`, `calculo_version`, `desglose_insumos` (jsonb).
- ⚠️ A las 23:09 del 20/11 (Caracas) ya existía la fila del **21/11**: el script tomó
  "Fecha de corte: 21/11/2026". El portal debe aplicar `fecha_referencia <= hoy Caracas`
  (a las 8:45 a. m. no cambia el resultado).

### `public.v_sap_guias` (vista) — R03, R05
*CRUDO — repite cada ticket SAP una vez por guía INSAI: NO sumar peso aquí.* 1.300 filas en
el ciclo (1.203 `PESADA SALIDA`, 97 `RECHAZADO` = 54 tickets).
`entrega_id`, `ciclo_cosecha_id`, `up_code`, `contrato_sap`, `ticket_sap`, `fecha_entrega`
(date `AAAA-MM-DD`), `situacion`, `peso_neto`, `peso_a_pagar`, `precio_pagar`, `centro`,
`origen_saturno`, `recepcion`, `guia_insai`.
- ⚠️ **`peso_neto = 0` en los 97 rechazados** (*SAP registra el rechazo con peso 0*). La regla
  de R03 "si Saturno > 80 t usar peso neto SAP" deja esas gándolas en 0 t.
- Hoy ningún rechazado viene sin `up_code` → la búsqueda por contrato no se dispara.

### `public.gr_gandola_rechazada` (tabla, `eq_ciclo_cosecha_id`) — R03
*Venta a terceros de gándolas rechazadas. Única fuente del tonelaje rechazado.* 197 filas.
`id`, `ciclo_cosecha_id`, `ticket_sap` (142 nulos), `up_code`, `peso_rechazado_t`, `comprador`,
`precio_usd_t` (180 nulos), `comprobante_path`, `nota`, `estado` (hoy todas `registrada`),
`registrado_por`, `registrado_por_email`, `registrado_at` (timestamptz UTC),
`gr_created_at`, `gr_updated_at`, `guia_cosecha`, `gr_grupo_id` (49 nulos; 91 grupos),
**`gr_fusionada_en`, `gr_fusionada_por`, `gr_fusionada_por_email`, `gr_fusionada_at`,
`gr_fusion_id`** (5 filas fusionadas), **`gr_quitada_at`, `gr_quitada_por`,
`gr_quitada_por_email`** (0 hoy).
- ⚠️ Los scripts no miran fusión ni "quitada". Al fusionar, el registro absorbido queda en el
  `gr_grupo_id` del principal y el peso final lo suman los registros no fusionados del grupo
  (historial en `public.gr_gandola_rechazada_fusion`: `principal_id`, `absorbida_id`,
  `valores_finales`). El legacy contaba cada absorbido como otra gándola (5 duplicadas,
  185,38 t). ✅ El portal los excluye y une su ticket SAP, si lo traía, a la gándola del grupo.
- `registrado_at[:10]` es fecha UTC (después de las 8 p. m. de Caracas cae en el día siguiente).

### `saturno.lote_cosecha` (tabla, sin filtro de ciclo) — R03, R05
*CRUDO — registros de cosecha por lote y guía. Filtrar gr_source_deleted_at IS NULL* (la API ya
lo hace). 2.204 filas.
`lote_cosecha_id`, `lote_id` (`L13-S01-742cb71b`), `cosecha_id`, `_raw` (jsonb),
`saturno_updated_at`, `gr_source_deleted_at`, `guia_cosecha`, `lote_cosecha_guia`,
`cosechadora`, `costo_cosechadora`, `ha_cosechada`, `ton_superficie_cosechada`,
`humedad_cosecha`, `tolva_capacidad`, `tolva_numero`, `observaciones`, `unidad_produccion_v`
(`S01-742cb71b`), `ha_sembrada`, `numero_ha`.
- Todos los numéricos son **texto** (`tolva_*`: 142 nulos); el script hace `float(x or 0)`.
- ⚠️ `_raw` es jsonb grande: no exponerlo en el chat.

### `public.gr_v_fuente_cosecha` (vista, `eq_ciclo_id`) — R05
Una fila por gándola SAP del ciclo (742 filas), con su estado de conciliación contra Saturno.
Sin descripción en el catálogo; es la base de "Casos pendientes" del portal grAIn.
`referencia_id` (= `ticket_sap`), `ciclo_id`, `codigo_up`, `lote_id` y `codigo_lote` (siempre
nulos), `etiqueta` (`la gandola`), `ubicacion` (`G10, gandola 0000950420`), `llegada_at`,
`fecha_entrega`, `fecha_envio_saturno`, **`sin_registro_saturno`** (bool; 5 en `true` el
21/11), `guias_insai` (texto con `, ` si son varias; solo en los pendientes),
`dias_sin_conciliar` (solo en los pendientes), `ton_saturno`, `peso_a_pagar_sap`.
- Para R05 el peso se toma de `v_sap_guias.peso_neto`, que es el que usa el mensaje real.

### `public.gr_lote_fuera_programa` (tabla, `eq_ciclo_cosecha_id`) — referencia
*Lotes fuera del programa por ciclo. fuera: el lote entero no suma ha, rendimiento, cierre de
la UP, cosechadora ni proyección. parcial: cuenta least(ha, ha_programa) y solo sus
guias_programa.* 6 filas (G10: 5 `fuera`, 1 `parcial`). `fn_cosecha_por_lote_interna.fuera_programa`
marca solo los `fuera`.

### `saturno.cosecha` (tabla, `eq_ciclo_cosecha_id`) — aviso de sincronización (D3)
958 filas. `cosecha_id`, `unidad_produccion_id`, `ciclo_cosecha_id`, `_raw`,
`saturno_updated_at`, `gr_source_deleted_at`, `fecha_inspeccion`, `correo_electronico`,
`related_vehiculos`, `nombre_tecnico`, `nombre_up`, `agropecuaria_v`, `codigo_sap`,
`numerototal_ha`, `ha_cosechadas_total_ton`, `ha_perdidas_acumulada`, `ha_efectivas`.
- Última sincronización vista: `2026-11-20T22:53Z` (18:53 Caracas), todas las filas con la
  misma hora → la sincronización reescribe todo. Indicador para el aviso de datos viejos:
  `max(saturno_updated_at)`.

### `public.sap_entregas` (tabla, `eq_ciclo_cosecha_id`) — posible R05
*Entregas registradas en SAP. Para USD NUNCA usar precio_pagar de aquí.* 775 filas
(`PESADA SALIDA` 711, `RECHAZADO` 55, `PESO SIN ANALISIS` 6, `ANALIZADO` 3).
`id`, `ciclo_cosecha_id`, `up_code`, `contrato_sap`, `fecha_entrega`, `peso_neto`,
`peso_a_pagar`, `precio_pagar`, `situacion`, `ticket_sap`, `centro`, `uploaded_at`,
`guia_insai_1..3`, `origen_saturno`, `codigo_proveedor_sap`, `nombre_proveedor_sap`,
`ind_borrado` (79 true), `gr_excluida` (32 true), `gr_fusionado_en`.
- Preferir `v_sap_guias` (ya una fila por guía; excluye los tickets absorbidos por fusión
  `gr_fusionado_en`). Ojo: 47 de los 55 rechazados tienen `ind_borrado = true` y aun así
  siguen en `v_sap_guias`; todos tienen registro de venta en grAIn, así que son gándolas
  reales (no filtrarlos en R03).

### `public.gr_incidencias` (tabla, `eq_ciclo_cosecha_id`) — R07 (Fase 4)
429 filas aprox. `id`, `lote_id`, `up_code`, `titulo`, `descripcion`, `tipo`, `estado`,
`severidad_plagas`, `incidencia_malezas`, `ha_perdidas`, `razon_perdida_ha`, `acuerdos`,
`tecnico_asignado`, `fecha_deteccion`, `fecha_resolucion`, …, `historial` (jsonb).

### Otras vistas "limpias" que el catálogo recomienda (no usadas por los scripts)
`public.gr_v_cosecha_lote` y `public.gr_v_cosecha_entregas` (toneladas y USD pagables),
`public.gr_v_sap_precio_efectivo`. Útiles para el chat (Fase 3).

## Lista blanca propuesta para `consultar_grain` (Fase 3)
`fn_cosecha_por_lote_interna`, `public.gr_v_bot_up`, `public.gr_v_estimacion_up`,
`public.gr_pnl_up_resumen` (forzando filtro de fecha), `public.gr_gandola_rechazada`,
`public.gr_v_fuente_cosecha`, `public.gr_lote_fuera_programa`,
`public.v_sap_guias`, `public.gr_v_cosecha_lote`, `public.gr_v_cosecha_entregas`,
`public.gr_incidencias`, `saturno.cosecha` (sin `_raw`). Pasar al modelo las descripciones del
catálogo de esas tablas.

## Ejecución de los scripts legacy contra la API (20/11, 23:08 Caracas)
Los tres corren sin error (copiando `motivos_rechazo.json` y `notas_up.json` junto a los
scripts y con `GRAIN_API_KEY` tomada de `api_key`). Resultado resumido:
- R01: 7.196,36 ha (94,6%); Oriente 95%, Occidente 94%; rendimiento 3,97 t/ha; 26 fincas
  terminadas. PNG generado (200 KB).
- R02: 26 UP finalizadas, 9 en proceso, 20 productores en riesgo (19 🔴, 1 🟠).
- R03: 144 gándolas, 5.054,46 t, 0 pendientes, 127 sin precio; 28 "Por confirmar" de las
  mismas 9 UP del 16/11.
