# 📌 02_MEMORIA_CONTEXTO.md — Estado Activo de Proyectos

**Última actualización:** 06 de Octubre de 2026

---

## 1. Contrato de Movilidad Cali
* **Número:** `4152.010.26.1.946-2026`
* **Contratista:** Jimmy Opayome (C.C. 94.381.543)
* **Supervisor:** Gustavo Racines
* **Foco actual:** Supervisión de la red semafórica, revisión de actas mensuales, preparación del informe de la cuota activa y análisis del inventario SSI (3.917 elementos).
* **War Room ENRUTA:** Oficio de 32 páginas blindado. Puntos clave: Honorarios 7.38% sin desglose, plazo de 92 días inviable (exige 9 cruces/día), omisión de monitor de conflictos MMU, falta de aval DATIC y exigencia de protocolo abierto OCIT (Decreto 0662 de 2021).

---

## 2. Homelab y Familia
* **Placa H10:** Allwinner H616 en Cali, conectada por Tailscale a `100.75.71.10:8085`.
* **Usuarios controlados:** Samu, Santi, Switch, Todos.
* **Salud Jimmy:** Seguimiento a sueño profundo, RHR, SpO2 y recuperación física registrada en `salud_lifestyle.db`.

---

## 3. Infraestructura Digital
* **VPS:** Contabo EU (185.182.187.128), demonio systemd `hermes-gateway.service`.
* **Mac Mini M4:** Estación de trabajo principal con Antigravity IDE (arquitecto del sistema).
* **Tablet TCL Tab A1 Plus 12.2" (9445X):** Pantalla móvil de consulta y lectura 1:1 para el Segundo Cerebro de Jimmy (licencia a la Lenovo P11).

---

## 4. Antigravity Engine en VPS (Hito v2.0 — Octubre 2026)
* **Runtime:** Antigravity CLI `agy` 1.3.0 (`/root/.local/bin/agy`) y ejecutable de delegación `/usr/local/bin/anti`.
* **Autenticación:** Enlace OAuth directo con la cuenta de Jimmy (misma cuota y cartera de modelos que en Mac: Claude Opus 5.5, Claude Sonnet 5.5, Gemini 3.8 Flash, Gemini 3.1 Pro).
* **Integración Telegram:** Interceptor prioritario en `despachador_atajos.py`, lista blanca Fast-Path en `jev_tool_guard.py` y Regla 15 en `AGENTS.md`.
* **Persistencia y Entregas:** Multiturno automático (<2h), límite de 3.800 chars en Telegram y guardado de entregas completas en `05_Entregas_Hermes/` con git sync.


- **Cierre 2026-10-06:** 29 tareas concluidas, 26 abiertas. Sistema operativo al 100%.

- **Cierre 2026-10-07:** 29 tareas concluidas, 26 abiertas. Sistema operativo al 100%.

## Proyecto Verificación en Campo SSI y Actas (desde 20-Oct-2026)
* **Contexto completo:** `obsidian_vault/02_Movilidad/03_Cruces_e_Infraestructura/Verificacion_Campo_SSI_y_Actas_2026.md` (LEER ANTES de responder sobre este tema).
* **Estado:** Jornada 1 (20-Oct) = 7 cruces verificados (Ítems 1-7). Acta piloto Ítem 01 (C16 K105) hecha; las demás actas esperan aprobación de Jimmy.
* **Reglas clave:** fotos validan presencia (no seriales); firma Ing. Eduardo Londoño (Líder de Semaforización Electrónica), técnicos no firman; CCD fue inventario base de un tercero, NO interventoría; postes de cruces repotenciados son de Movilidad y no están en el inventario de la UT; UT = UT-SCC-SITS-2023.

* **Oficio Rector No. 202641520200032371 (28-Sep-2026):** Acto rector de entrega de activos en campo y liquidación bilateral. Ubicación Drive: https://drive.google.com/file/d/1fZFCF30kJUsnGdXzJLCsrKjF149Ksrkb/view (ID `1fZFCF30kJUsnGdXzJLCsrKjF149Ksrkb`). Copia binaria VPS: `/root/hermes-agent/entregables_binarios/Oficio_202641520200032371_Recepcion_Campo.pdf`. Mandatos: plazo máximo Nov-2026, coordinación Ing. Eduardo Londoño, base CCD, reserva legal sin recibo a satisfacción.

* **Acta Consolidada No. 4152.010.14.12.086 (Corredor 1 - 10 Intersecciones):**
  - **Ubicación Google Drive (PDF Oficial 38 págs):** https://drive.google.com/file/d/1OeoraxqVHszxvTSxf9XD9bIkGgo7Fhs6/view?usp=drivesdk (ID: `1OeoraxqVHszxvTSxf9XD9bIkGgo7Fhs6`)
  - **Ubicación Google Doc Editable:** https://docs.google.com/document/d/1n7HBHNU2lyDjdsDRtf_OYZy2nHEbmnjkC9kh5nQbLUY/edit (ID: `1n7HBHNU2lyDjdsDRtf_OYZy2nHEbmnjkC9kh5nQbLUY`)
  - **Carpeta Oficial de Actas Drive:** https://drive.google.com/drive/folders/1FHgNwNYF0B-hGRWN-hDyJ7ssefPNhM3B (ID: `1FHgNwNYF0B-hGRWN-hDyJ7ssefPNhM3B`)
  - **Subcarpeta Archivo Actas Individuales:** https://drive.google.com/drive/folders/1O7iwA5HwVem8k-WCPhx3ippjxyLcoRh3 (10 Docs y 10 PDFs `086` a `095`)
  - **Binario local en VPS:** `/root/hermes-agent/entregables_binarios/Acta_Consolidada_086_Corredor_1_10_Intersecciones.pdf`
  - **Binario local en Mac:** `/Users/jimmyopayome/Documents/ia/entregables_binarios/Acta_Consolidada_086_Corredor_1_10_Intersecciones.pdf`
  - **Alcance consolidado:** 10 intersecciones operativas verificadas (Ítems 01, 02, 03, 04, 05, 08, 09, 10, 11 y 12; excluyendo C16 K85C y C16 K83). 398 de 401 insumos presentes en campo (99,25%).

* **Acta Consolidada No. 4152.010.14.12.087 (Corredor 2 - Calle 13 Pasoancho y Remanentes):**
  - **Ubicación Google Drive (PDF Oficial 44 págs):** https://drive.google.com/file/d/15In-CDUMcGkD8DQMb70Gw0HSG9tuRLYL/view?usp=drivesdk (ID: `15In-CDUMcGkD8DQMb70Gw0HSG9tuRLYL`)
  - **Ubicación Google Doc Editable:** https://docs.google.com/document/d/1izcy7WPmCJdBAtzEmEmBOY9xTSaFT3PP9KDkHO-iEHs/edit?usp=drivesdk (ID: `1izcy7WPmCJdBAtzEmEmBOY9xTSaFT3PP9KDkHO-iEHs`)
  - **Alcance consolidado:** 14 Fichas Técnicas de inspección en sitio (27 y 28 de octubre de 2026), abarcando 15 intersecciones. Balance: 681 insumos auditados y 192 requerimientos de mantenimiento detallados cruce a cruce.

