# Finanzas Staging Buffer — Flujo de Revisión y Confirmación

**BLUF:** Las transacciones crudas (Gmail Bancolombia + OCR de capturas Nu) caen en `buffer/buffer.db` ANTES de tocar `finanzas.db`. Hermes consolida con la **Regla de Idempotencia Triple** (Monto + ventana ±5 min + Cuenta/Comercio), descarta duplicados automáticamente y solo pide confirmación a Jimmy para lo nuevo.

## Arquitectura

| Capa | Ubicación | Rol |
| :--- | :--- | :--- |
| Recolector | cron `finanzas_buffer_ingest` (cada 15 min) | `buffer.py ingest-gmail --max 50` → Gmail (dominios `an./ayn.notificacionesbancolombia.com`, ventana 2 días) → parsea con `parsers/bancolombia_alertas.py` → inserta en staging |
| Buffer | `/root/hermes-agent/finanzas/buffer/buffer.db` (tabla `staging_transacciones`) | Datos crudos aislados de la fuente de verdad; idempotente por `gmail_msg_id` |
| Consolidación | `buffer.py consolidate` (también corre en `sync-gmail` / `sync-all` de las 9/13/17) | RIT vs `finanzas.db` → marca `duplicado` / `listo` / `posible_duplicado` |
| Confirmación | `buffer.py confirmar --ids N,N | --todas` | Inserta en `finanzas.db` vía `insertar_movimiento` (hash_unico + auto-categoría por reglas) |

## Ciclo de vida de una fila

| Estado | Significado | Acción de Hermes |
| :--- | :--- | :--- |
| `pendiente` | Recién llegada (o posible duplicado en revisión) | Consolidar |
| `listo` | Sin duplicado firme: candidata a insertar | Confirmar con Jimmy |
| `duplicado` | RIT (monto+ventana+cuenta/comercio) o `hash_unico` la descartó | Ninguna (se purga a los 30 días) |
| `posible_duplicado` | Mismo monto/cuenta/ventana pero comercio distinto | Mostrar a Jimmy: ¿otra compra real o duplicado con OCR mal leído? |
| `confirmado` | Insertada en `finanzas.db` | Ninguna |
| `rechazado` | Jimmy la descartó | Ninguna |
| `error` | Parse fallido (monto=0) o fallo al insertar | Reparar: el siguiente `ingest-gmail` re-parsea filas `error` automáticamente; si persiste, revisar `raw_snippet` |

## Cómo Hermes revisa el buffer (paso a paso)

1. **Detectar pendientes** (en `sync-all` de las 9/13/17, en el cierre de las 18:00, o cuando Jimmy pregunte):
   ```
   cd /root/hermes-agent/finanzas && python3 buffer/buffer.py stats --json
   python3 buffer/buffer.py list --json          # o --estado listo / --estado error
   ```
2. **Consolidar** (idempotente; no escribe en finanzas.db sin `--auto`):
   ```
   python3 buffer/buffer.py consolidate
   ```
3. **Armar el mensaje a Jimmy** (tabla nativa Markdown, máx. 300–400 palabras):
   ```
   💳 Tengo N movimientos nuevos del buffer (Bancolombia Gmail + OCR):
   | # | Fecha | Tipo | Monto | Cuenta | Comercio |
   | :--- | :--- | :--- | ---: | :--- | :--- |
   | 10 | 10/12 09:16 | gasto | $12.900 | Bancolombia | QR Bancolombia |
   ...
   ¿Los registro? (responde: registra / registra solo los pares / descarta #X)
   ```
   Incluir SIEMPRE las filas `posible_duplicado` con su `match_info` (contra qué movimiento de finanzas.db chocan) y las `error` sin parsear.
4. **Confirmar según la respuesta de Jimmy**:
   ```
   python3 buffer/buffer.py confirmar --ids 9,10,11,12        # solo los aprobados
   python3 buffer/buffer.py confirmar --todas                  # todos los 'listo'
   python3 buffer/buffer.py confirmar --ids 3 --dry-run        # simular antes
   python3 buffer/buffer.py rechazar --ids 3,7                 # descartar
   ```
5. **Cerrar el ciclo**: si quedaron `por_clasificar`, `finanzas.py reglas aplicar` (o `reglas aprender`); actualizar saldos si aplica; el `publish-obsidian` reflejará todo.

## Regla de Idempotencia Triple (RIT)

Un movimiento del staging es **duplicado firme** si existe en `finanzas.db` (misma cuenta):
- **Monto** igual (tolerancia 0.005) +
- **Ventana de tiempo** ±5 min (si ambos tienen hora; si uno es solo fecha, se compara por día) +
- **Cuenta/Comercio**: cuenta coincide Y comercio normalizado coincide (o falta en alguno).

Si monto+cuenta+ventana coinciden pero el comercio difiere → `posible_duplicado` (revisión humana; típico cuando OCR lee mal el comercio). Adicionalmente, `insertar_movimiento` blinda con `hash_unico` (fecha exacta+monto+tipo+cuenta+comercio) → exit code 2 / `MovimientoDuplicado`.

## Disparadores (cronjobs)

| Cron | Hora | Comando |
| :--- | :--- | :--- |
| `finanzas_buffer_ingest` | `*/15 * * * *` | `ingest-gmail --max 50 && consolidate` (alimenta + consolida) |
| `finanzas_sync` | `0 9,13,17 * * *` | `finanzas.py sync-all` → `sync-gmail` hace ingesta + consolidación y reporta resumen |

## Mantenimiento

```bash
# Estado del buffer
python3 buffer/buffer.py stats
# Limpiar filas procesadas (confirmado/duplicado/rechazado) con > N días
python3 buffer/buffer.py purge --dias 30
# Ingesta manual desde JSON con formato gmail search (google_api.py) — pruebas
python3 buffer/buffer.py ingest --input msgs.json
# Ingesta OCR (JSON estilo add-batch, salida de vision_analyze)
python3 buffer/buffer.py ingest-ocr --input movs.json
```

## Reglas de oro

- **Nunca** insertar a mano en `finanzas.db` ni en el buffer: siempre vía CLI (`insertar_movimiento` genera `hash_unico`).
- El buffer es **descartable**: borrar `buffer.db` no afecta `finanzas.db`; el siguiente cron lo re-puebla desde Gmail (idempotente por `gmail_msg_id`).
- Las filas `error` se reparan solas en el siguiente `ingest-gmail` (re-parse con parser mejorado); solo intervenir si persisten > 2 ciclos.
- No confirmar filas con `monto=0` ni `estado=error`: revisar `raw_snippet` primero.
