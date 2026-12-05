# 🛠️ 01_PROCEDIMIENTOS_OPERATIVOS.md — Recetas de Ejecución Validadas

**Regla de Oro:** NUNCA improvises flags en la terminal ni busques scripts inexistentes en `/tmp`. Si tienes dudas de cómo ejecutar una tarea, consulta este manual.

---

## 1. Evidencias Fotográficas de Campo
* **Comando oficial:**
  `python3 /root/hermes-agent/subir_evidencias.py "<Obligación o Título descriptivo>" [--folder "<ID_O_URL_DE_DRIVE>"]`
* **Qué hace:** Renombra, optimiza, sube a Google Drive, anota en `01_Diario/YYYY-MM-DD.md`, sincroniza con Git y limpia el caché.

---

## 2. Escribir en el Diario de Jimmy
* **Comando oficial:**
  `python3 /root/hermes-agent/registrar_diario.py "Título de la Tarea" "Detalle conciso de lo realizado"`
* **Qué hace:** Escribe con marca de tiempo en `/root/hermes-agent/obsidian_vault/01_Diario/YYYY-MM-DD.md` y hace commit a GitHub.

---

## 3. Consultas al Inventario Semafórico (3.917 elementos)
* **Comando oficial:**
  `python3 /root/hermes-agent/consultar_inventario.py "SELECT ... FROM inventario_ssi WHERE ..." [--json]`
* **Tablas y Columnas clave:**
  `código`, `item`, `ubicación`, `descripción`, `marca`, `modelo`, `serial_del_insumo`, `estado_funcional_del_insumo`.

---

## 4. Consultas a Google NotebookLM (30 Cuadernos)
* **Comando oficial:**
  `notebooklm query "<cuaderno_id_o_nombre>" "<pregunta>"`
* **Cuadernos frecuentes:**
  * `centrales de trafico` (ID: `db39d3bc-532e-46b7-bbf1-fdb403b7ec87`)
  * `señalización` (ID: `3bba3393-544b-47a8-9f4b-a8dae2e6b698`)
  * `enruta` (ID: `25ebfca2-2c79-4543-95be-e4a6cdd1e8a6`)
  * `modo bot` (ID: `f4f56c00-d9ee-458c-9d7a-7324395406b5`)

---

## 5. Control Parental y Hardware H10
* **Comandos oficiales:**
  * Estado: `castigo status`
  * Bloquear: `castigo <samu|santi|switch|todos> on [minutos]`
  * Restaurar: `castigo <samu|santi|switch|todos> off`

---

## 6. Antigravity Engine (Anti) — Músculo de Ingeniería Autónoma
* **Comandos oficiales:**
  * Invocar tarea de ingeniería: `ejecutar_seguro "anti '<solicitud de Jimmy>'"`
  * Continuar conversación anterior: `ejecutar_seguro "anti --continue '<solicitud de Jimmy>'"`
  * Modo solo plan / lectura: `ejecutar_seguro "anti --plan '<consulta de Jimmy>'"`
* **Qué hace:** Ejecuta el runtime de Antigravity CLI `agy` con Claude/Gemini, gestiona contexto multiturno y archiva entregas extensas en `05_Entregas_Hermes/` de Obsidian.


---

## 7. Actas de Verificación SSI por Intersección
* Metodología: depurar un acta piloto a satisfacción de Jimmy y solo entonces duplicar. Fuentes: ficha de inspección escaneada (Drive 1xIxmzFMT4IeyD8d9KC_tqwqEF-A2RQz5), fotos por cruce (Drive 1GCDNpc0WlA-FBa8C4WKMnv9A6AJpVcSf), marco jurídico del Informe de Supervisión.
* Entrega: Google Doc + PDF en carpeta de actas (Drive 1FHgNwNYF0B-hGRWN-hDyJ7ssefPNhM3B). Formato: plantilla oficial, párrafos justificados, fotos centradas.
* Scripts piloto: `/root/hermes-agent/actas_ssi_piloto/`. Detalle y reglas en la nota del vault `Verificacion_Campo_SSI_y_Actas_2026.md`.
