# Catálogo de reportes estándar — grAIn ciclo 2026

> Fuente: `legacy/CONTEXTO_GRAIN.md` y `legacy/scripts/`. Revisado en Fase 0 (20–21/11/2026)
> leyendo el código línea a línea, reproduciendo cálculos con el snapshot del 16/11 y
> ejecutando los scripts contra la API real (ver `docs/API_GRAIN.md`).
> Preguntas abiertas: `docs/PREGUNTAS_ABIERTAS.md`.
> ✅ = decidido por Luis (21/11). ⚠️ = diferencia entre el script legacy y los datos reales.

## Reglas comunes
- Ciclo por defecto `742cb71b`. Hora de Venezuela (UTC-4, sin horario de verano).
- **La fecha del encabezado es la fecha de hoy en Caracas** (no la de los datos), salvo R02,
  que usa la fecha de corte del P&L.
- Los bloques de formato de este documento usan **valores ilustrativos**, no datos reales.
- Números venezolanos `2.687,11`; negrita WhatsApp `*texto*`. Cada script tiene su propia
  función `n()` con **distinto número de decimales por defecto** (R01: 1, R02: 0, R03: 2).
- **Rendimiento de lotes cerrados** (t/ha) = Σ `ton_sap_a_pagar` / Σ (`ton_sap_a_pagar` · 1000 /
  `rendimiento_sap_kg_ha`), solo lotes con `lote_cerrado` **y** `rendimiento_sap_kg_ha` **y**
  `ton_sap_a_pagar` no nulos ni cero.
  - Hallazgo: el denominador (ha "usadas por grAIn") coincide con `ha_sembradas` del lote en el
    snapshot (Oriente 2.232,98 = 2.232,98; Occidente 2.341,23 ≈ 2.341,24).
- **Punto de equilibrio** (t/ha) = `costo_total_real` / `ha_sembradas` (del P&L) / precio
  (340 USD/t por defecto).
- **UP terminada** = la UP tiene al menos un lote en `fn_cosecha_por_lote_interna` y todos
  tienen `lote_cerrado = true`, **sin contar los lotes `fuera_programa`** ✅. (Mismo criterio en
  R01 y R02.)
- **Regiones** ✅: vienen de `gr_v_bot_up.region_cosecha` (por UP). Oriente = Guárico + Sur
  de Aragua; Occidente = Portuguesa, Yaracuy, Lara, Barinas, Cojedes. Con esa agrupación se
  reproducen exactamente 3,34 y 5,41 t/ha del 16/11.
- **Parámetros configurables** ✅: precio USD/t, umbral rojo, umbral para mostrar nombre de
  finca y menciones de R02 pasan a ser configurables en el portal (con los valores actuales
  por defecto).
- **Lotes `fuera_programa`** ✅ se excluyen de avance, rendimiento y "UP terminada" (y de
  R04/R06). Campo nuevo de `fn_cosecha_por_lote_interna`; viene de
  `public.gr_lote_fuera_programa` (decisión del 18/11, caso G10). grAIn ya les pone 0 ha, así
  que en la práctica solo cambia el criterio de "UP terminada": **G10 pasa a finalizada** (sus 5
  lotes del programa están cerrados) y en R02 su etiqueta pasa de `(5/10)` a `(5/5)`. El lote
  `parcial` (L06-G10, 18 de 48,78 ha) no viene marcado: la función ya lo ajusta.
- **Paridad (importante para D1)**: los scripts usan `round()` de Python (redondeo bancario:
  `round(88.5) = 88`) y el formateo `f"{x:,.2f}"`. Portar a JS exige replicar ambos.
- Los scripts leen `motivos_rechazo.json` y `notas_up.json` **junto al script**
  (`legacy/scripts/`), pero en el repo están en `legacy/datos/`. Para correr los scripts tal
  cual hay que copiarlos allí; si no, R03 sale todo "Por confirmar" y R02 sin notas.

### Diferencias aprobadas respecto a los scripts legacy (21/11)
Las pruebas de paridad comparan contra el texto legacy **con estas correcciones aplicadas**
(cada una con su propio caso de prueba):
1. R01: dos líneas nuevas de rendimiento por región con "ha cerradas".
2. R01/R02: lotes `fuera_programa` excluidos de "UP terminada".
3. R02: `fecha_referencia <= hoy Caracas` en el P&L.
4. R03: registros absorbidos por fusión o quitados excluidos; su ticket SAP pasa al grupo que
   los absorbió.
5. R03: peso de pendientes = Saturno sin corregir (sin el cambio a SAP por > 80 t).
6. R02: precio, umbrales y menciones salen de la configuración (mismos valores por defecto).

### Comprobación con el snapshot del 16/11
| Cifra | Reportada 16/11 | Recalculada con snapshot |
|---|---|---|
| Rendimiento lotes cerrados | 4,40 | 4,40 (178 lotes, 4.574,21 ha) |
| Oriente / Occidente | 3,34 / 5,41 | 3,34 (64 lotes) / 5,41 (114 lotes) |
| Ha cosechadas | 6.942 (91,3%) | 6.942,35 de 7.607,86 sembradas (91,3%)\* |
| Fincas terminadas | 20 | 20 |

\* Suma de lotes; R01 usa `gr_v_bot_up`. El 20/11 ambas fuentes coinciden (ver abajo).

---

## R01 — Estatus diario de cosecha
- **Script**: `estatus_cosecha.py [carpeta_salida] [ciclo]` → `estatus_cosecha_AAAA-MM-DD.txt` + `.png`
- **Entradas**
  - `public.gr_v_bot_up` (`eq_ciclo_id`): `codigo_up`, `finca`, `estado`, `region_cosecha`,
    `ha_sembradas`, `ha_cosechadas`
  - `fn_cosecha_por_lote_interna` (`ciclo`): `up_code`, `lote_cerrado`, `ton_sap_a_pagar`,
    `rendimiento_sap_kg_ha`
- **Cálculos**
  - Total cosechado = Σ `ha_cosechadas` / Σ `ha_sembradas` de las UP (nulos = 0).
  - Por región: Σ cosechadas, % = `round(100·c/s)` (redondeo bancario). Solo se imprimen
    Oriente y Occidente (si existen); "Sin región" se ignora en el texto.
  - Rendimiento total = regla común sobre **todos** los lotes.
  - Fincas terminadas: rendimiento de sus lotes y `ha_sembradas` de la UP; orden por
    rendimiento descendente (s/d al final).
- **Formato del texto**
  ```
  *ESTATUS DIARIO DE COSECHA* 🗓️
  Fecha: dd/mm/aaaa

  🌾 *Cosecha y Avance*

  Total cosechado: X.XXX,XX ha, NN,N%

  • *Oriente:* X.XXX,X ha (NN%)          ← 1 decimal en ha, % entero
  • *Occidente:* X.XXX,X ha (NN%)

  Rendimiento Actual de lotes cerrados: *X,XX ton/ha*

  📌*Nota:* Ya 20 fincas terminaron de cosechar todos sus lotes al 100%

  • *Finca X:* Rendimiento *X,XX* en NN ha     ← ha sin decimales
  ```
  - Número de fincas en palabras de 1 a 10 ("Ya una finca terminó", "Ya dos fincas
    terminaron"); de 11 en adelante en cifras ("Ya 20 fincas terminaron").
  - Si no hay fincas terminadas, se omite la nota completa.
- **PNG** (matplotlib, 14×6,2 in, 150 dpi, fondo `#faf8f2`): una barra por UP con el
  rendimiento SAP de lotes cerrados (0 si no tiene), etiqueta con 2 decimales; fila superior
  con % cosechado (tope 100%); UP agrupadas por estado en el orden Guárico, Portuguesa,
  Yaracuy, Sur de Aragua, Lara, Barinas, Cojedes (otros al final, alfabético) con colores
  fijos; dentro del estado, orden alfabético por finca; línea de grupo con rótulo
  `Estado · X t/ha (N UP)` solo si el estado tiene ≥ 4 UP; leyenda con todos los estados;
  título `Rendimiento y avance de cosecha por finca · dd/mm/aaaa · Total X t/ha`.
- **Agregado que hoy se hace a mano** ✅ (se incorpora al reporte, justo debajo de la línea
  de rendimiento total):
  ```
  • *Oriente:* X,XX ton/ha (X.XXX,XX ha cerradas)
  • *Occidente:* X,XX ton/ha (X.XXX,XX ha cerradas)
  ```
  - X = regla común sobre los lotes de las UP de esa `region_cosecha`.
  - N = **ha de los lotes cuyo rendimiento ya es definitivo y cuenta para el rendimiento**
    (lotes cerrados con rendimiento y t SAP) = denominador de la regla común. **2 decimales.**
  - Con datos del 20/11: Oriente 3,04 ton/ha (3.715,25 ha cerradas); Occidente 5,19 ton/ha
    (2.816,72 ha cerradas). Con el snapshot del 16/11: 3,34 (2.232,98) y 5,41 (2.341,23).
  - Es una **extensión** del texto legacy: la prueba de paridad de R01 compara el texto legacy
    más estas dos líneas.
- **Fallas del script legacy** (el portal debe mostrar error claro en vez de caerse):
  sin lotes cerrados (`rend_total = None`) o `ha_sembradas` total = 0 → excepción.

## R02 — Reporte agrícola y financiero
- **Script**: `reporte_financiero.py [carpeta_salida] [ciclo] [precio_usd_t]` →
  `reporte_financiero_AAAA-MM-DD.txt`
- **Parámetros** ✅ configurables en el portal: precio USD/t (340), umbral rojo (10.000 USD),
  umbral para mostrar nombre de finca (70%) y menciones (hoy fijas:
  `@Ma Valentina Rodriguez EP @Wladimir Manrique EP`).
- **Entradas**
  - `notas_up.json` (`{"G03": "texto"}`)
  - `public.gr_v_bot_up` (`eq_ciclo_id`): `codigo_up`, `finca`, `productor`, `ha_sembradas`,
    `ha_cosechadas`, `inicio_cosecha`
  - `fn_cosecha_por_lote_interna` (`ciclo`)
  - `public.gr_v_estimacion_up` (`eq_ciclo_id`): `unidad_produccion_id` (código UP = texto antes
    del primer `-`), `rendimiento_ponderado_kg_ha`
  - `public.gr_pnl_up_resumen` (`eq_ciclo_id`, `gte_fecha_referencia` = hoy − 7 días, es decir
    una ventana de 8 días incluyendo hoy): `codigo_up`, `fecha_referencia`, `ha_sembradas`,
    `costo_total_real`. Se queda con la fila más reciente por UP.
- **Fecha de corte** = la `fecha_referencia` más reciente entre todas las UP (no la de hoy).
  Si no hay P&L en la ventana, el script se cae.
  - ⚠️ La tabla ya trae la fila de **mañana** antes de medianoche de Caracas (a las 23:09 del
    20/11 había fila del 21/11). El portal filtrará `fecha_referencia <= hoy Caracas`, como
    indica el catálogo. A las 8:45 a. m. no cambia el resultado.
  - `costo_total_real` es **proyectado** en las UP con `is_cosechando = false`.
- **Sección 1 — Estado de cosecha** (UP ordenadas por código)
  - Finalizaron: UP terminada → `• G02 - Finca (Productor)`.
  - En proceso: no terminada y (`inicio_cosecha` no nulo o `ha_cosechadas` > 0). % =
    `min(100, round(100·cos/sem))`. Orden por % descendente. Una sola línea unida con ` · `:
    `G03 Finca 85%` si % ≥ 70, si no `G10 45%`.
  - Por iniciar: resto → `G01 Finca` unidos con ` · `. Si no hay, se imprime
    `✅ *Todas las UP ya iniciaron cosecha*`.
  - El total del título `(N FINCAS)` es el número de UP en `gr_v_bot_up`.
- **Sección 2 — Productores en riesgo de pérdida**: se recorren las UP de
  `gr_v_estimacion_up` que además tienen P&L, están en `gr_v_bot_up` y tienen rendimiento
  estimado y `ha_sembradas` de P&L > 0.
  - Rendimiento: regla común con los lotes cerrados de la UP → etiqueta
    `Rend. lotes cerrados (k/N)` (k lotes cerrados de N); si no tiene, el estimado
    (`rendimiento_ponderado_kg_ha / 1000`) → `Rend. estimado`.
  - Resultado = (rend − equilibrio) · ha_P&L · precio = rend · ha · precio − costo. Se listan
    solo los negativos, de mayor a menor pérdida; 🔴 si pérdida ≥ 10.000 USD, si no 🟠.
  - Ojo: el rendimiento de lotes cerrados se proyecta sobre **todas** las ha de la UP.
  - Si no hay ninguno: `Ningún productor con pérdida proyectada. ✅`
- **Formato**
  ```
  📊 *REPORTE AGRÍCOLA Y FINANCIERO - CICLO 2026* 📅
  Fecha de corte: dd/mm/aaaa

  🌾 *1. ESTADO DE COSECHA DE UP (35 FINCAS)*

  ✅ *Finalizaron cosecha (20 UP):*
  • B01 - Finca (Productor)

  🚜 *En proceso de cosecha (N UP):*
  G03 Finca 98% · G10 45%

  ✅ *Todas las UP ya iniciaron cosecha*

  ⚠️ *2. PRODUCTORES EN RIESGO DE PÉRDIDA* (Cálculo sobre costo real P&L vs. proyección por coqueo a $340/t; rendimiento SAP de lotes cerrados o, si no hay, estimado) @… @…

  🔴 *Productor* | Finca (G05)
  • Rend. lotes cerrados (3/7): 2,10 t/ha vs. Pto. equilibrio: 3,05 t/ha
  • Pérdida proyectada: *-$12.345 USD*
  • _nota opcional_
  ```
- **Variante "sin lo financiero"**: solo la sección 1, título `REPORTE AGRÍCOLA - CICLO 2026`
  (no existía en el código; se hacía a mano). Implementada en Fase 1 como la sección 1
  literal del reporte completo: mismos emojis (`📊 *REPORTE AGRÍCOLA - CICLO 2026* 📅`) y misma
  "Fecha de corte" del P&L. ❓ Confirmar al verla en el portal.

## R03 — Gándolas rechazadas
- **Script**: `reporte_rechazos.py [carpeta_salida] [ciclo]` → `reporte_rechazos_AAAA-MM-DD.txt`
- **Entradas**
  - `motivos_rechazo.json`
  - `public.gr_v_bot_up` (`eq_ciclo_id`): `codigo_up`, `finca`, `region_cosecha`
  - `public.v_sap_guias` (`eq_ciclo_cosecha_id`, `eq_situacion=RECHAZADO`): `ticket_sap`,
    `up_code`, `fecha_entrega`, `peso_neto`, `guia_insai`, `contrato_sap`
  - `public.v_sap_guias` (`eq_contrato_sap`, **sin filtro de ciclo**): una llamada por cada
    ticket sin UP, para deducir la UP del contrato
  - `public.gr_gandola_rechazada` (`eq_ciclo_cosecha_id`): `id`, `gr_grupo_id`, `ticket_sap`,
    `up_code`, `registrado_at`, `guia_cosecha`, `peso_rechazado_t`, `comprador`, `precio_usd_t`
  - `saturno.lote_cosecha` (**tabla completa, sin filtro**; se filtra en memoria por
    `unidad_produccion_v` que termine en el ciclo): `guia_cosecha`, `tolva_numero`,
    `tolva_capacidad`, `lote_id`
- **Cálculos**
  1. Toneladas Saturno por guía = Σ `tolva_numero · tolva_capacidad` de sus filas.
  2. Cruce de guía SAP/grAIn con Saturno: igualdad exacta o, si no, la primera guía de
     Saturno que **termina en** ese texto.
  3. Ticket SAP sin `up_code` → se consultan todas las guías del mismo `contrato_sap`; si
     tienen una sola UP, se usa esa.
  4. Una gándola = un `ticket_sap` (clave `T<ticket>`) o, para registros de grAIn sin ticket,
     un `gr_grupo_id` (o `id`). Los registros de grAIn con ticket se unen a la gándola SAP. La
     UP y la fecha las pone la primera fila que crea la gándola (SAP: `fecha_entrega`; grAIn
     sin ticket: `registrado_at[:10]`).
  5. **Vendida** (= registrada): tiene al menos un registro en `gr_gandola_rechazada`.
     t = Σ `peso_rechazado_t`; comprador = el del primer registro; "sin precio" si algún
     registro no tiene `precio_usd_t`.
     - ✅ **Fusiones**: se **excluyen** los registros con `gr_fusionada_en` o `gr_quitada_at`
       no nulos. Al fusionar, grAIn deja el registro absorbido en el mismo `gr_grupo_id` que el
       principal, y el peso final es la suma de los registros no fusionados del grupo. El
       legacy contaba cada absorbido como **otra gándola** (5 duplicadas, 185,38 t, en G20,
       G04, G22, G15, G07). Si el absorbido traía el ticket SAP (G04, G22), ese ticket se une a
       la gándola del grupo; si no, quedaría como "pendiente". Con datos del 20/11:
       144 → **139 gándolas** y 5.054,46 → **4.869,08 t**.
  6. **Pendiente por registrar**: solo SAP. t = toneladas Saturno de sus guías. Si ninguna
     guía cruza con Saturno, t = 0.
     - ✅ Se usa el **peso de Saturno sin corregir**, aunque pase de 80 t. El script legacy
       cambiaba a `peso_neto` de SAP, pero SAP registra todos los rechazos con peso 0, así que
       la gándola quedaba en 0 t. El 20/11 no había pendientes.
     - Los tickets rechazados con `ind_borrado = true` en `sap_entregas` (47) siguen
       apareciendo en `v_sap_guias` y todos tienen su registro de venta en grAIn: son gándolas
       reales y se cuentan (igual que el legacy).
  7. Región = `region_cosecha` de la UP, o "Sin región".
  8. **Motivo** (prioridad): `por_ticket[ticket]` → `por_up[UP]` → `por_defecto` →
     `"Por confirmar"`. Un motivo por UP aplica a **todas** las gándolas de esa UP.
     - ✅ En el portal **el motivo se asigna por UP**. Con la regla "solo agregar", solo se
       puede asignar a UP que aún no tienen motivo; `por_ticket` y `por_defecto` se conservan
       por compatibilidad pero sin pantalla.
  9. Normalización de comprador: mayúsculas, quita `. , -`, colapsa espacios, quita sufijo
     ` C A`/` CA`; `AGROPA` → `AGROPACA`, `AGROP` → `AGROP CA`.
  - Días sin venta = hoy − fecha de la gándola pendiente (promedio con 1 decimal).
  - Se calculan los lotes (3 primeros caracteres de `lote_id`) de cada gándola, pero **no se
    usan** en el texto.
- **Formato** (`n()` con 2 decimales; % con 1 decimal)
  ```
  🚛 *REPORTE DE GÁNDOLAS RECHAZADAS*
  (Actualizado al dd/mm/aaaa)

  📍 *1. Rechazos por Región y UP*

  *Oriente: 12 gándolas (60,0%) | 380,50 t*
  • UP G14 (Finca): 4 gándolas (120,00 t) · 2 por registrar     ← UP ordenadas por t desc
  (… Occidente, Sin región)

  🔹 *Total: 20 gándolas | 640,00 t* (15 vendidas / 5 pendientes por registro)

  📋 *2. Desglose por Estatus*

  ⏳ *Pendiente por Registrar: 5 gándolas (25,0%) | ~150,00 t estimadas (Saturno) | 6,4 días prom. sin venta*
  • G14 · ticket 0000937755 · 06/11 · ~30,00 t                 ← orden por fecha
  📝 _Observación: el tonelaje no entra al P&L hasta concretar la venta._

  ✍️ *Registrada / Vendida: 15 gándolas (75,0%) | 490,00 t* · 2 sin precio
  • SILOS EL SOCORRO: 3 gándolas (95,00 t) – G01, G05              ← orden por t desc

  🧪 *3. Motivos de Rechazo*

  *General: 20 gándolas | 640,00 t*
  • Aflatoxina: 12 gándolas (60,0%) | 400,00 t (62,5%)          ← orden por cantidad desc, "Por confirmar" al final
  (… Oriente, Occidente; "Sin región" no tiene bloque propio)
  ```
  - Singular/plural: "1 gándola" / "N gándolas".
- **En el portal**: pantalla para asignar motivo a los "Por confirmar" (solo agregar).
- **Pendientes al 16/11 y siguen al 20/11** (UP sin motivo): G03, G04, G10, G19, P10, P16,
  P17, S01, Y04 → 28 gándolas, 899,78 t "Por confirmar".
- **Rendimiento técnico**: medido el 20/11, `saturno.lote_cosecha` completa (2.204 filas)
  baja en 1,0 s; hoy ningún ticket rechazado viene sin UP (0 llamadas por contrato).
  `fecha_entrega` llega como `AAAA-MM-DD`. Una pendiente con `fecha` nula haría caer el
  script.

## R04 — Comparativo lote a lote vs. día anterior (alertas)
- **Hoy**: se hacía a mano guardando `snapshots/lotes_AAAA-MM-DD.json` (salida cruda de
  `fn_cosecha_por_lote_interna`; hay un ejemplo de 265 lotes del 16/11).
- **Contenido**: cambio por lote (clave `lote_id`) y aporte de cada lote al promedio de
  rendimiento.
  - ✅ **Aporte** de un lote = su rendimiento × su peso en el promedio ponderado, donde el peso
    es su tamaño entre el total: `aporte = rend_lote × ha_lote / Σ ha` (ha = denominador de la
    regla común; la suma de los aportes da el rendimiento total). El comparativo muestra el
    cambio de aporte de cada lote respecto al día anterior (lotes que se cierran, reabren o
    cambian de toneladas).
- **Señalar solo lo raro**:
  - Total cosechado que baja.
  - Finca al 100% que no sale terminada (pistas en `motivo_no_cerrado`: en el snapshot
    aparecen "falta cosechar", "por cosechar", "reabierto", "hay guías sin par en SAP",
    "gándola rechazada sin recolocar").
  - Entradas/salidas de la lista de riesgo de R02.
  - ✅ **Desvío grande** = rendimiento real de lotes cerrados que se aparta **más de 20%** del
    estimado de `gr_v_estimacion_up` (ej.: 2 t/ha real vs. 4 t/ha estimado). Como el 20/11 ya
    hay 23 UP por encima de ese umbral, la alerta diaria solo muestra las UP que **cruzan** el
    umbral respecto al día anterior (entran o salen); la lista completa queda en el detalle.
  - Gándolas rechazadas nuevas o "Por confirmar" (comparando con R03 del día anterior, que
    también hay que guardar).
  - Lotes reabiertos: `gr_reabierto = true` (15 en el snapshot) o `gr_reabierto_at` nuevo
    (28 lotes tienen fecha; 13 de ellos ya no están reabiertos).
- Requiere snapshots diarios en la BD auxiliar (Fase 2).

## R05 — Recordatorio de guías INSAI en SAP que faltan en Saturno ✅
- No existe script. Formato tomado del mensaje real del 16/11 enviado por Luis.
- **Fuente** (descubierta en Fase 0): `public.gr_v_fuente_cosecha` (`eq_ciclo_id`) con
  `sin_registro_saturno = true`. Es la misma base de "Casos pendientes" del portal grAIn.
  Los 11 tickets del mensaje del 16/11 están en esa vista (hoy ya conciliados) y coinciden en
  UP, fecha, guías, peso y técnico.
  - Ticket = `referencia_id`; UP = `codigo_up`; fecha = `fecha_entrega`; guías =
    `guias_insai` (separadas por `, `).
  - **Peso = `peso_neto` de `v_sap_guias`** del ticket (el mensaje usa 16,66 t = neto, no
    `peso_a_pagar_sap` = 15,923).
  - Técnico = `gr_v_bot_up.tecnico_responsable` de la UP, abreviado a **primer nombre + primer
    apellido** (4 palabras → 1.ª y 3.ª; 2–3 palabras → 1.ª y 2.ª, p. ej. "Juan Hernández").
    Sin técnico →
    "Sin técnico asignado". Finca = `gr_v_bot_up.finca`.
  - Días = hoy − `fecha_entrega` (= `dias_sin_conciliar`). Todas las edades.
- **Parámetro**: fecha límite, por defecto **hoy + 2 días hábiles** ✅ (salta sábados y domingos:
  lunes → miércoles, viernes → martes), con el día de la semana en minúsculas.
- **Orden**: técnicos por cantidad de gándolas desc. (empate: nombre); UP dentro del técnico
  por cantidad desc. (empate: código); tickets por fecha asc. y luego peso asc.
- **Formato** (texto fijo tal cual el mensaje real; valores ilustrativos):
  ```
  🚛 GUÍAS INSAI CARGADAS EN SAP QUE FALTAN EN SATURNO 📋
  (Corte grAIn dd/mm/aaaa)

  Buen día equipo 👋 Tenemos N gándolas (~T t) que ya entraron a planta y están en SAP, pero sus guías INSAI no están cargadas en Saturno (o el número no coincide). Mientras no se carguen, esas toneladas no concilian y los lotes no pueden cerrar.

  👉 Por favor, cada técnico revise sus casos, cargue la guía en Saturno (o corrija el número) y luego entre a su portal de grAIn → Casos pendientes para verificar y cerrarlos. Fecha límite: miércoles dd/mm ⏰

  👤 Nombre Apellido (N gándolas)
  🌽 P10 – Finca
  * Ticket 0000000000 · dd/mm (5 días) · Guía INSAI 000000000000 · 16,66 t
  * Ticket 0000000000 · dd/mm (1 día) · Guía INSAI 000000000000 / 000000000000 · 48,20 t

  👤 …

  Cualquier duda con algún caso me escriben. ¡Gracias! 🙌
  ```
  - T = Σ peso con 0 decimales; peso por ticket con 2 decimales; "1 gándola" / "N gándolas";
    "(1 día)" / "(N días)"; guías unidas con ` / `; viñeta `* `; guion largo `–` entre UP y
    finca; línea en blanco entre técnicos.
  - ✅ Sin casos se envía igual: `✅ No hay guías INSAI de SAP pendientes por cargar en Saturno
    (Corte grAIn dd/mm/aaaa).`
- Hoy (21/11) saldrían 5 gándolas (~158 t): 3 de G10 y 2 de P10.
- No confundir con `motivo_no_cerrado = "hay guías sin par en SAP"`, que es el caso inverso.

## R06 — Recordatorio de hectáreas cosechadas mayores a las efectivas
- No existe script. El 20/11 no sale ningún lote (G05 ya fue corregida).
- Condición: `ha_cosechadas - ha_efectivas >= 0,5` por lote
  (`fn_cosecha_por_lote_interna`, sin lotes `fuera_programa`). `CONTEXTO_GRAIN.md` dice
  "sembradas/efectivas"; la fórmula usa efectivas (efectivas = sembradas − perdidas).
- Con el snapshot del 16/11 salen 5 lotes: 4 de G05 (cosechadas ≈ 2× efectivas) y 1 de P25
  (22,74 vs 22,24).
- **Formato propuesto** (no hay mensaje real; sigue el estilo de R05, validar en Fase 1):
  ```
  🌾 LOTES CON HECTÁREAS COSECHADAS MAYORES A LAS EFECTIVAS 📋
  (Corte grAIn dd/mm/aaaa)

  Buen día equipo 👋 Tenemos N lotes donde las hectáreas cosechadas cargadas en Saturno superan a las efectivas en 0,5 ha o más. Mientras no se corrijan, el avance y el rendimiento de esos lotes salen distorsionados.

  👉 Por favor, cada técnico revise sus lotes y corrija las hectáreas en Saturno. Fecha límite: miércoles dd/mm ⏰

  👤 Nombre Apellido (N lotes)
  🌽 G05 – Finca
  * L01 Nombre del lote · cosechadas 67,22 ha vs. efectivas 33,61 ha (+33,61 ha)

  Cualquier duda con algún caso me escriben. ¡Gracias! 🙌
  ```

## R07 — Motivos de bajo rendimiento (Fase 4)
- Base: `motivos_vs_incidencias_2026.xlsx` (no disponible aún) + `public.gr_incidencias`.

---

## Preguntas para el chat (set de evaluación — completar con el equipo)
1. ¿Por qué cambió el rendimiento de Occidente desde ayer? ¿Qué lotes lo explican?
2. ¿Qué fincas de Guárico tienen menos de 50% cosechado?
3. ¿Cuántas toneladas rechazadas por aflatoxina van en Oriente?
4. ...
