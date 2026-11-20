# legacy/ — Material de la sesión anterior

Referencia de lógica y formatos ya validados. **No modificar**: el portal debe reproducir
exactamente lo que hacen estos scripts.

| Ruta | Qué es |
|---|---|
| `CONTEXTO_GRAIN.md` | Instrucciones originales de la sesión de reportes (reglas, API, tarea diaria, pedidos frecuentes, pendientes al 16/11) |
| `scripts/estatus_cosecha.py` | R01 — Estatus diario de cosecha (TXT + PNG) |
| `scripts/reporte_financiero.py` | R02 — Reporte agrícola y financiero |
| `scripts/reporte_rechazos.py` | R03 — Gándolas rechazadas |
| `datos/motivos_rechazo.json` | Motivos de rechazo por UP/ticket (solo agregar, nunca sobrescribir) |
| `datos/notas_up.json` | Notas opcionales por UP para R02 (vacío al 16/11) |
| `datos/lotes_2026-11-16.json` | Snapshot de `fn_cosecha_por_lote_interna` (265 lotes) para pruebas de paridad y R04 |

Los scripts leen la clave de `GRAIN_API_KEY`; no contienen credenciales.
