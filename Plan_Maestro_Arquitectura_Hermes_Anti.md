# 🏗️ Plan Maestro: Arquitectura Híbrida Desacoplada — Hermes (Mesero) + Anti Engine (Antigravity Runtime en VPS)

> **Autor:** Jimmy Opayome & Antigravity (Anti)  
> **Fecha:** 2026-10-06 (v2.1 - Gobernanza de Cuotas y Modelo Optimizado gemini-3.8-flash-medium)  
> **Estado:** 🟢 ACTIVO Y OPERATIVO EN PRODUCCIÓN


---

## 🎯 Objetivo General

Construir un puente y motor de ingeniería 24/7 en el **VPS Contabo (`185.182.187.128`)** operado por el runtime de **Antigravity (`agy` / Gemini)** y filtrado por **JEV 1.13 (Enrutador Inteligente 3-Tier)** para:
1. **Atender tareas complejas de desarrollo e ingeniería** desde Telegram desde cualquier lugar sin depender de la Mac Mini M4 encendida.
2. **Auto-sanar fallos de Google Drive y Workspace** mediante filtro inteligente (distinguiendo entre errores de parámetros vs. credenciales) sin quemar cuota en bucles.
3. **Blindar la cuota de Antigravity** derivando solo el 5-10% del tráfico (Nivel 2) al motor pesado, manteniendo Nivel 0 (<100ms, 0 cuota) para consultas locales y Nivel 1 para interacción básica.

---

## 🏛️ Arquitectura de 3 Niveles (JEV 1.13 Smart Triage)

```mermaid
flowchart TD
    User(["📱 Jimmy en Telegram / Móvil"]):::jimmy --> GW["🚪 Hermes Gateway en VPS"]:::gateway
    GW --> JEV{{"⚡ JEV 1.13 Enrutador Inteligente<br/>(Filtro de Seguridad y Costo)"}}:::router
    
    JEV -->|"Nivel 0 (<100ms, 0 Cuota)"| N0(["⚡ Atajo Fast-Path Local"]):::n0
    JEV -->|"Nivel 1 (Consumo Mínimo)"| N1(["💬 Tarea Ligera Hermes"]):::n1
    JEV -->|"Nivel 2 (Cuota Optimizada)"| N2(["🧑‍🍳 Músculo Antigravity Engine"]):::n2
    
    N0 --> D0["• Despachador atajos<br/>• SQLite 523 cruces<br/>• Status H10 / castigo<br/>• Notas Obsidian"]:::desc
    N1 --> D1["• Consultas rápidas<br/>• Búsqueda web simple<br/>• Confirmaciones"]:::desc
    N2 --> D2["• Ingeniería y código<br/>• Auto-sanación Google Drive<br/>• Debug logs / scripts<br/>• Consultas NotebookLM"]:::desc

    classDef jimmy fill:#0284c7,stroke:#38bdf8,stroke-width:2px,color:#fff;
    classDef gateway fill:#1e293b,stroke:#64748b,stroke-width:2px,color:#f8fafc;
    classDef router fill:#6366f1,stroke:#a5b4fc,stroke-width:2px,color:#fff;
    classDef n0 fill:#059669,stroke:#34d399,stroke-width:2px,color:#fff;
    classDef n1 fill:#d97706,stroke:#fbbf24,stroke-width:2px,color:#fff;
    classDef n2 fill:#dc2626,stroke:#f87171,stroke-width:2px,color:#fff;
    classDef desc fill:#0f172a,stroke:#334155,stroke-width:1px,color:#cbd5e1;
```

---

## 🔒 Los 4 Candados de Blindaje Operativo (Ajustes de Tercera Opinión)

```mermaid
flowchart TD
    subgraph Candados["🛡️ BLINDAJES ARQUITECTÓNICOS CRÍTICOS"]
        direction TB
        C1["🔒 Candado A: drive_healer con Filtro Hard/Soft<br/>• Fallo Auth/401/429 ➜ Circuit Breaker (0 tokens LLM)<br/>• Fallo Sintaxis/Rango ➜ Reparación en caliente"]:::c1
        C2["🔒 Candado B: Invocación Headless no interactiva<br/>• SDK Python con timeout de socket estricto (45s)<br/>• Sin bloqueos de prompts stdin en daemon"]:::c2
        C3["🔒 Candado C: Coherencia de Estado Bidireccional<br/>• Anti actualiza 02_MEMORIA_CONTEXTO.md al terminar<br/>• Hermes lee en Turno 1 y mantiene memoria fresca"]:::c3
        C4["🔒 Candado D: Obsidian Git Anti-Merge Conflicts<br/>• 05_Entregas_Hermes/ de escritura exclusiva sistema<br/>• Git pull --rebase --autostash en sincronizaciones"]:::c4
    end

    classDef c1 fill:#1e1e2e,stroke:#38bdf8,stroke-width:1px,color:#f8fafc;
    classDef c2 fill:#1e1e2e,stroke:#818cf8,stroke-width:1px,color:#f8fafc;
    classDef c3 fill:#1e1e2e,stroke:#34d399,stroke-width:1px,color:#f8fafc;
    classDef c4 fill:#1e1e2e,stroke:#fbbf24,stroke-width:1px,color:#f8fafc;
```

---

## 🔄 Flujo de Trabajo en Tiempo Real (Secuencia de Comanda)

```mermaid
sequenceDiagram
    autonumber
    participant Jimmy as 📱 Jimmy (Telegram)
    participant GW as 🚪 Hermes Gateway (VPS)
    participant JEV as ⚡ JEV 1.13 Router
    participant Bridge as 🌉 anti_bridge.py
    participant Engine as 🧑‍🍳 Anti Engine (Daemon)
    participant Mem as 🧠 hermes_brain/
    participant TG as 📤 Telegram API

    Jimmy->>GW: "Anti, revisa y repara el script de vandalismo"
    GW->>JEV: Clasificar intención y nivel
    Note over JEV: Nivel 2 (Ingeniería) ⇒ Delegar
    JEV->>Bridge: Crear comanda JSON
    Bridge-->>GW: Comanda #CMD-001 registrada
    GW->>Jimmy: 🧑‍🍳 Comanda recibida. Anti procesando...
    
    Engine->>Engine: 1. Inspeccionar logs y código (Headless)
    Engine->>Engine: 2. Diagnosticar y generar fix
    Engine->>Engine: 3. Validar sintaxis (py_compile)
    Engine->>Mem: 4. Actualizar 02_MEMORIA_CONTEXTO.md (Candado C)
    Engine->>TG: 5. Enviar respuesta directa a Jimmy (≤3800 chars)
    Engine->>TG: 6. Guardar copia en Obsidian (05_Entregas_Hermes/)
```

---

## 🧠 Gobernanza de Archivos y Arquitectura de Dos Vaults

### 1. Archivos Maestros del Sistema
* **`SOUL.md` (Personalidad de Hermes):** Define a Hermes como mesero/front-end en Telegram. Respuestas concisas (<300 palabras), tono respetuoso, rápida derivación a Anti cuando la comanda es pesada.
* **`AGENTS.md` (Reglas del Sistema):**
  * *Para Hermes (N0/N1):* Prohibido entrar en bucles de lectura; usar despachador de atajos; ante fallos de Drive o tareas N2, generar comanda a Anti Engine.
  * *Para Anti Engine (N2):* Reglas de ingeniería, TypeSafe Jev, pruebas `py_compile` en frío, no romper producción y snapshot obligatorio antes de cambios Nivel Rojo.

### 2. Memoria Persistente y Sistema de Dos Vaults

```mermaid
flowchart LR
    subgraph M["🧠 MEMORIA Y PERSISTENCIA COMPARTIDA"]
        direction TB
        subgraph V1["🛠️ 1. hermes_brain/ (Taller Técnico Interno)"]
            F1["• 00_MAPA_SISTEMA.md<br/>• 01_PROCEDIMIENTOS_OP.md<br/>• 02_MEMORIA_CONTEXTO.md (Candado C)<br/>• 03_PREFERENCIAS_JIMMY.md"]:::brain
        end
        subgraph V2["📱 2. obsidian_vault/ (Segundo Cerebro de Jimmy)"]
            F2["• 01_Diario/ (Bitácora)<br/>• 02_Contrato_Movilidad/<br/>• 03_Notas_y_Apuntes/<br/>• 04_Cruces_Infraestructura/<br/>• 05_Entregas_Hermes/ (Candado D)"]:::vault
        end
    end
    
    A(["🧑‍🍳 Anti Engine & Hermes"]):::agents --> V1
    J(["📱 Jimmy (Mac / iOS / TCL 12.2)"]):::human --> V2

    classDef brain fill:#1e1e2e,stroke:#cba6f7,stroke-width:1px,color:#cdd6f4;
    classDef vault fill:#11111b,stroke:#89b4fa,stroke-width:1px,color:#cdd6f4;
    classDef agents fill:#f38ba8,stroke:#eba0ac,stroke-width:2px,color:#11111b;
    classDef human fill:#a6e3a1,stroke:#94e2d5,stroke-width:2px,color:#11111b;
```

---

## ⚡ La Suite de Superpoderes de Antigravity en VPS

```mermaid
flowchart TD
    AE(["🧑‍🍳 ANTIGRAVITY ENGINE (VPS 24/7)"]):::core --> NLM["📚 Google NotebookLM"]:::tool
    AE --> GWS["📊 Google Workspace"]:::tool
    AE --> SQL["🗄️ SQLite Engine"]:::tool
    AE --> WEB["🌐 Web Scraping"]:::tool
    
    NLM --> D_NLM["• 29 Cuadernos técnicos<br/>• Manual Vial 2024<br/>• Consultas $0 USD"]:::detail
    GWS --> D_GWS["• Google Sheets en vivo<br/>• Minutas Word .docx<br/>• Subida de reportes PDF"]:::detail
    SQL --> D_SQL["• 523 Cruces de Cali<br/>• 3.917 Ítems SSI<br/>• Queries <5ms"]:::detail
    WEB --> D_WEB["• Trafilatura texto limpio<br/>• Chromium headless<br/>• Cero tokens LLM"]:::detail

    classDef core fill:#4338ca,stroke:#818cf8,stroke-width:2px,color:#fff;
    classDef tool fill:#1e293b,stroke:#38bdf8,stroke-width:2px,color:#f8fafc;
    classDef detail fill:#0f172a,stroke:#334155,stroke-width:1px,color:#cbd5e1;
```

---

## 📦 Componentes del Sistema

### 1. `anti_bridge.py` — Formateador de Comanda JSON
* Empaqueta el pedido de Jimmy desde Telegram en una estructura normalizada `CMD-YYYYMMDD-NNN.json`.
* Incluye el clasificador Hard/Soft para errores de Google Drive (Candado A).
* Evalúa nivel de riesgo operativo (Verde vs Rojo).
* Deposita en `/root/hermes-agent/comandas/pendientes/`.

### 2. `anti_engine.py` — Chef Ejecutivo (Daemon 24/7)
* Monitoreo continuo de la cola de comandas.
* Invocación headless de Gemini con socket timeout estricto a 45s (Candado B).
* Validación `py_compile` en frío y copia `.bak` antes de aplicar cambios.
* Sincronización de memoria en `hermes_brain/` (Candado C).
* Entrega formateada para Telegram (≤3800 chars) y archivo en `05_Entregas_Hermes/` (Candado D).

### 3. Servicio systemd `anti-engine.service`
* Disponibilidad 24/7 en el VPS con auto-reinicio ante fallos.

---

## 🛡️ Manejo de Situaciones Adversas (13 Escenarios Mitigados)

| # | Situación Adversa | Mitigación Implementada |
|:---|:---|:---|
| **F-01** | Anti Engine se cae | `Restart=on-failure` en systemd. Comandas persisten en disco y se retoman automáticamente. |
| **F-02** | Procesamiento duplicado | Bloqueo atómico (`os.rename`) al mover a `en_proceso/`. |
| **F-03** | Timeout de red/LLM | Timeout de socket estricto (45s) con 1 reintento limpio. Archivo en `fallidas/` si persiste. |
| **F-04** | Error en script reparado | Triple barrera: `dry_run` por defecto, `py_compile` previo y backup `.bak`. |
| **F-05** | Operación de Nivel Rojo | Detección automática y pausa preventiva para snapshot en Contabo. |
| **F-06** | Saturación de almacenamiento | Purga automática de comandas con más de 7 días. |
| **F-07** | Caída de Hermes Gateway | Anti envía directamente a Telegram API de forma independiente. |
| **F-08** | JSON corrupto | Validación con try/except y cuarentena en `fallidas/`. |
| **F-09** | Flood Control Telegram | Límite estricto de caracteres y backoff exponencial en reintentos. |
| **F-10** | Crédito GCP / Auth Drive | Detección de error Hard (401/403/429) y alerta inmediata con URL de reauth (0 tokens gastados). |
| **F-11** | Tarea colgada | Timeout global de 120s por comanda. |
| **F-12** | Ráfagas de pedidos | Procesamiento FIFO ordenado por timestamp. |
| **F-13** | Conflicto Git en Obsidian | Estrategia `git pull --rebase --autostash` con escritura exclusiva de entregas por el servidor. |

---

## 🚀 Fases de Implementación (Evolución a v2.0)
 
1. **✅ Fase 1: Runtime Nativo y Autenticación de Cuenta (Completada 2026-10-06)**
   * Instalación de `agy` 1.3.0 en VPS Contabo (`/root/.local/bin/agy`).
   * Autenticación OAuth oficial enlazada a la cuenta principal de Antigravity (acceso a Claude Opus 5.5, Sonnet 5.5, Gemini 3.8 Flash, Gemini 3.1 Pro).
2. **✅ Fase 2: Conector Universal y Control de Turnos (Completada 2026-10-06)**
   * Creación y despliegue de `/usr/local/bin/anti` (`anti_delegate.py`).
   * Soporte multiturno inteligente (`--continue` / `-c`), timeout de 120s y particionado para Telegram (≤3800 caracteres).
   * Almacenamiento automático de reportes extensos en `05_Entregas_Hermes/` con sincronización Git.
3. **✅ Fase 3: Integración Hermes Gateway & Fast-Path Turno 1 (Completada 2026-10-06)**
   * Incorporación de interceptor para Anti en `despachador_atajos.py`.
   * Lista blanca Fast-Path (0ms, 0 tokens) en `jev_tool_guard.py` para comandos `anti`.
   * Regla 15 documentada en `AGENTS.md` para delegación automática desde Telegram en Turno 1.
   * Servicio `hermes-gateway` reiniciado y sincronizado.
4. **🟢 Fase 4: Operación, Pruebas de Combate y Gobernanza de Cuotas (Completada 2026-10-06)**
   * **Batería de Combate Superada:**
     - `P1`: Consulta profunda a NotebookLM (Atajos tablet TCL sin errores de sintaxis).
     - `P2`: Auditoría de almacenamiento NVMe con `du` en 10s discriminando directorios pesados.
     - `P3 & P4`: Diagnóstico forense de cronjobs y mantenimiento de contexto multi-turno (`--continue`).
     - `Drive en Vivo`: Superación del hardcoding estático mediante comando nativo `drive list` contra Google Drive API en tiempo real (probado con carpeta `98_PC_COORDINADOR`).
   * **Política de Gobernanza de Cuotas Antigravity:**
     - **VPS (Telegram):** Modelo predeterminado `gemini-3.8-flash-medium` (`--model gemini-3.8-flash-medium` en `anti_delegate.py`). Diseñado para ofimática, lectura de Drive, correo, PDFs, Excel y latencia ultrabaja (<3s), protegiendo el 97% de cuota semanal de Gemini.
     - **Mac Mini M4 (IDE):** Uso reservado de Claude Sonnet / Opus 5.5 y Gemini Pro para ingeniería de software pesada y refactorizaciones sin competir por los límites de 5 horas.

