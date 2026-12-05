---
title: "Inventario Integral de Hardware, Periféricos y Cacharros"
date: 2026-09-20
author: "Jimmy Opayome & Antigravity"
tags:
  - hardware
  - cacharros
  - homelab
  - apple-silicon
  - mac-mini-m4
  - iphone
  - lenovo-p11
  - tablet
  - audio
  - smart-home
  - linkind
  - tracking
  - ugreen
  - gan-charger
  - koorui
  - 3d-printing
  - creality
  - infraestructura
  - hermes-agent
  - xiaomi-band-8-pro
  - biometria
  - apple-health
type: inventory
status: complete
---

# 🛠️ Inventario Maestro de Hardware, Cacharros y Laboratorio Local
> **Ecosistema Digital y Físico de Jimmy Opayome**  
> Ficha técnica exhaustiva de equipos principales, clúster de enchufes inteligentes, estaciones de energía, tabletas de consulta, cargadores GaN, fabricación aditiva (impresión 3D), periféricos de audio, pantallas, rastreadores satelitales/BLE, almacenamiento, terminales móviles y nodos de nube.

---

## 🗺️ Mapa de Topología Eléctrica, Rastreo y Conectividad

```mermaid
graph TD
    subgraph ENERGIA_Y_DOMOTICA["⚡ Respaldo Eléctrico y Clúster Linkind (4x Smart Plugs)"]
        RED["Red Eléctrica 120V AC"]
        
        RED --> SMART1["🔌 Linkind #1 (UPS / Estación Mac)"]
        RED --> SMART2["🔌 Linkind #2 (Creality Ender-3 V3)"]
        RED --> SMART3["🔌 Linkind #3 (Cargador Bose / Audio)"]
        RED --> SMART4["🔌 Linkind #4 (Zona Libre / Luces / Taller)"]
        
        SMART1 --> UPS["🔋 UPS CDP R-UPR 1008 (1000VA / 500W)"]
        RED --> GAN["⚡ UGREEN Nexode 30W GaN (Plegable)"]
        
        UPS -- "Toma AC 120V (Batería + AVR)" --> MAC["🖥️ Mac Mini M4 (16 GB / 256 GB)"]
        UPS -- "Toma AC 120V (Batería + AVR)" --> MON["🖥️ Monitor KOORUI 24'' 1080p @ 165Hz"]
        UPS -- "Toma AC 120V (Batería + AVR)" --> ROUTER["🌐 Router Wi-Fi / Fibra"]
        UPS -- "Puerto Frontal USB 5V (2.1A)" --> ALLWINNER["📦 Placa Allwinner H616/H313"]
        
        SMART2 --> ENDER["🖨️ Creality Ender-3 V3 (Impresora 3D)"]
        SMART3 --> BOSE_PWR["🔌 Cargador Bose (17-20V 1A)"]
        
        GAN -- "USB-C PD (30W)" --> IPHONE["📱 iPhone de Jimmy"]
        GAN -- "USB-C PD (20W)" --> LENOVO["📱 Lenovo Tab P11 (1ra Gen)"]
        GAN -.->|"Carga Rápida USB-C"| WH["🎧 Sony WH-1000XM3 (ANC)"]
        GAN -.->|"Carga USB-C"| P31["🎧 Soundcore P31i"]
    end

    subgraph ESTACION_MAC["💻 Estación Local Mac Mini M4"]
        MAC --- SSD_EXT["💾 SSD Externo 120GB (SSD EXT MAC)"]
        MAC --- MON
        MAC -.->|"Cura / OrcaSlicer (G-Code)"| ENDER
        MAC ===|"Bluetooth (Activo)"| WH
        MAC -.->|"Bluetooth / Jack 3.5mm"| BOSE["🔊 Bose SoundLink Mobile (Mod. 404600)"]
    end

    subgraph MOVILIDAD_Y_CAMPO["🎒 Ecosistema de Movilidad, Lectura y Campo"]
        IPHONE <-->|"Telegram 4G / Wi-Fi"| VPS["☁️ VPS Contabo (Hermes 24/7)"]
        IPHONE -.->|"App Control Wi-Fi"| SMART1 & SMART2 & SMART3 & SMART4
        LENOVO <-->|"Obsidian Sync / Drive / Wi-Fi"| VPS
        IPHONE -.->|"Bluetooth"| P31
        IPHONE -.->|"Red Apple Buscar (Find My)"| UGREEN["📍 UGREEN FineTrack (Rastreador)"]
        IPHONE -.->|"AirDrop / iCloud"| MAC
        BAND["⌚ Xiaomi Smart Band 8 Pro (PPG + GNSS)"] ===|"Bluetooth / Mi Fitness"| IPHONE
        IPHONE -- "Apple Health / Atajo Diario" --> VPS
    end

    subgraph NUBE_Y_CONTROL["🌐 Red y Automatización"]
        ROUTER <-->|"Ethernet / Wi-Fi"| MAC
        ROUTER <-->|"Ethernet"| ALLWINNER
        ALLWINNER -.->|"Wi-Fi (OctoPrint / MQTT)"| SMART2
        ROUTER <-->|"Wi-Fi 2.4GHz"| SMART1 & SMART2 & SMART3 & SMART4
        ROUTER <-->|"Wi-Fi 5GHz"| LENOVO
        ROUTER <-->|"Fibra Óptica"| VPS
    end
```

---

## 1. 🖥️ Mac Mini M4 (Centro de Mando HQ & Orquestador)

* **Identificador de Modelo:** `Mac16,10` | **Número de Modelo:** `MU9D3LL/A`.
* **Procesador (SoC):** **Apple M4** de 10 núcleos (4 Performance + 6 Efficiency, GPU 10 núcleos con **Metal 4**, Neural Engine 16 núcleos).
* **Memoria RAM:** **16 GB de Memoria Unificada (Unified Memory)**.
* **Almacenamiento Interno:** **256 GB Apple NVMe SSD** de alta velocidad.
* **Número de Serie:** `DVJ4Q2W91Y` | **UUID:** `305D8A6F-DB55-5AD2-99F0-F4F5B72CE6EE`.
* **Rol en el Ecosistema:**
  * Cerebro local para **Antigravity IDE**, orquestación de agentes y desarrollo.
  * Inferencia local con **Ollama** para procesamiento masivo de texto.
  * Slicing y modelado 3D (OrcaSlicer, PrusaSlicer o Cura) para la Ender-3 V3.
  * Generación de informes ejecutivos en PDF y visualización de datos semafóricos.
* **Consumo Energético:** ~5W en reposo, ~20W-35W en trabajo activo, máximo 65W a plena carga.

---

## 2. 🔌 Clúster de 4× Enchufes Inteligentes Linkind Smart Plug B-Type

* **Dispositivos:** **4 unidades** de Linkind Smart Plug B-Type (15A / 1.800W c/u con polo a tierra).
* **Especificaciones Eléctricas:** 120V AC ~ 60 Hz | Máx. 15 Amperios / 1.800 Watts cada uno (FCC ID `2AW95LC09003258`).
* **Conectividad:** Wi-Fi 2.4 GHz independiente para cada unidad.
* **Distribución Estratégica en 4 Zonas:**
  1. **Enchufe #1 (Guardián de la Impresora 3D):** Conectado a la **Creality Ender-3 V3**. Controlado por la placa Allwinner (OctoPrint) para corte automático de energía tras enfriarse el hotend a <50 °C al terminar piezas en la madrugada.
  2. **Enchufe #2 (Medidor General Estación de Trabajo):** Colocado entre la pared y la **UPS CDP R-UPR 1008** para monitorear el consumo eléctrico real acumulado (kWh) y estadísticas energéticas globales del lab.
  3. **Enchufe #3 (Zona de Audio y Periféricos):** Conectado al transformador del **Bose SoundLink** (17-20V) para apagar fuentes secundarias y eliminar consumo vampiro cuando no se utilicen.
  4. **Enchufe #4 (Zona Libre / Taller / Iluminación):** Destinado a iluminación de taller, ventilación auxiliar o control remoto de herramientas desde el iPhone/Telegram con Hermes.

---

## 3. 📱 Lenovo Tab P11 - 1ra Generación (Terminal de Lectura y Dashboard Táctico)

* **Marca y Modelo Oficial:** **Lenovo Tab P11 (1st Gen)** (Serie `TB-J606F / TB-J606L`).
* **Procesador (SoC):** Qualcomm Snapdragon 662 (Octa-core Kryo 260 hasta 2.0 GHz con GPU Adreno 610).
* **Pantalla:** Panel IPS TDDI de **11.0 pulgadas**, resolución **2K (2000 × 1200 píxeles)**, 400 nits de brillo y certificación TÜV Rheinland para confort visual.
* **Sistema de Audio:** 4 altavoces estéreo con afinación **Dolby Atmos** (excelente para videoconferencias y multimedia).
* **Batería y Alimentación:**
  * Batería masiva de **7.700 mAh** (hasta 12-14 horas de lectura continua de informes y planos).
  * Carga rápida por puerto **USB-C** (alimentada a máxima velocidad con tu cargador **UGREEN Nexode 30W GaN**).
* **Cámaras:** Cámara trasera de **13 MP con autofoco** (óptima para digitalizar documentos y actas contractuales) + frontal de 8 MP.
* **Rol Operativo:** Lector de informes PDF de semaforización, dashboard secundario de escritorio para Obsidian y terminal de reuniones presenciales con supervisores.

---

## 4. 🎧 Sony WH-1000XM3 (Audífonos Flagship con Cancelación Activa de Ruido)

* **Dispositivo:** **Sony WH-1000XM3** (Conectado activamente al Mac Mini M4).
* **Dirección Bluetooth:** `CC:98:8B:D1:FD:C3` | **Firmware:** `4.5.2`.
* **Procesador de Ruido:** Chip dedicado **HD QN1** de Sony con transductores de 40 mm (LCP con aluminio) y códecs LDAC/AAC.
* **Autonomía y Carga:** Hasta **30 horas continuas con ANC**; recargables por USB-C con el UGREEN GaN de 30W.
* **Control:** Panel táctil en copa derecha con modo *Quick Attention* (cubrir con la palma para escuchar el entorno).
* **Rol Operativo:** Máximo foco y concentración profunda para desarrollo y pair-programming con Antigravity en el Mac Mini M4.

---

## 5. 🔊 Bose SoundLink Wireless Mobile Speaker (Modelo 404600)

* **Marca y Modelo:** **Bose SoundLink Wireless Mobile Speaker** (Modelo `404600`).
* **Acabado Exterior:** Cubierta protectora plegable de **nylon balístico verde oliva**.
* **Puertos Traseros:** Entrada auxiliar jack de 3.5 mm (audio directo sin latencia al Mac Mini), puerto Micro-USB de servicio y entrada DC `17-20V ⎓ 1A`.
* **Acústica:** Radiadores pasivos duales opuestos patentados para graves profundos sin vibraciones parásitas.
* **Rol:** Audio acústico premium en el escritorio y conferencias grupales (candidato a receptor AirPlay con la placa Allwinner).

---

## 6. ⚡ UGREEN Nexode 30W GaN (Cargador Ultracompacto de Pared)

* **Marca / Modelo:** **UGREEN Nexode 30W GaN PPS** (Color Negro / Gris espacial, clavijas plegables).
* **Tecnología:** **GaN (Nitruro de Galio)** de alta eficiencia y baja temperatura.
* **Protocolos:** USB-C Power Delivery (PD 3.0) + PPS (30 Watts dinámicos).
* **Rol Operativo:** Estación de carga rápida para **iPhone**, **Lenovo Tab P11**, **Sony WH-1000XM3** y estuche **Soundcore P31i**.

---

## 7. 🖨️ Creality Ender-3 V3 Plus / SE (Fabricación y Prototipado 3D)

* **Marca / Modelo:** **Creality Ender-3 V3 Plus** (Extrusor directo Sprite metálico, CR Touch autonivelación y placa silenciosa).
* **Manejo Eléctrico:** Alimentada a través del **Linkind Smart Plug #1** con apagado inteligente automático tras enfriamiento.
* **Rol:** Fabricación aditiva de carcasas con soporte de ventilador para la placa Allwinner H616, soportes para UGREEN FineTrack y fijaciones de taller.

---

## 8. 💾 Almacenamiento Externo: SSD EXT MAC (120 GB)

* **Nombre de Volumen:** `SSD EXT MAC` (`/dev/disk6` - Formato Apple HFS+).
* **Rol Estratégico:** Blindaje del SSD interno de 256GB del Mac Mini M4 contra desgaste por escrituras masivas (logs, cachés de modelos, renders temporales).

---

## 9. 🖥️ Monitor Gamer KOORUI 24" (FHD 1080p @ 165Hz)

* **Modelo:** KOORUI 24" (Panel 23.8" Full HD 1920 × 1080 a **165.00 Hz**, 1ms de respuesta, HDMI ×2 / DP).
* **Alimentación:** Conectado a la toma **Battery Backup** de la UPS CDP R-UPR 1008 (~25W-30W).

---

## 10. 📱 iPhone de Jimmy (Terminal Táctica de Campo)

* **Dispositivo:** `iPhone de Jimmy` (Dirección Bluetooth: `90:5F:7A:12:AD:43`).
* **Rol Operativo:** Captura de fotos de evidencias de campo, notas de voz a Hermes por Telegram, War Room ENRUTA, control de los 4 enchufes Linkind y red Apple Find My.

---

## 11. 📍 UGREEN FineTrack (Rastreador Inteligente Apple Find My)

* **Dispositivo:** UGREEN FineTrack (Smart Tag BLE con certificación oficial Apple MFi).
* **Batería:** Pila botón de 2 años de autonomía.
* **Rol Operativo:** Rastreo y geolocalización de la maleta de herramientas de campo o carpeta contractual en Cali.

---

## 12. 🎧 Soundcore P31i by Anker (Audio Táctico In-Ear)

* **Tecnología:** TWS con cancelación adaptativa en tiempo real, sonido Hi-Res y micrófonos con filtrado de ruido.
* **Rol Operativo:** Auriculares de campo para llamadas y notas de voz claras en la calle con Hermes Agent.

---

## 13. 🔋 UPS CDP R-UPR 1008 (Centro de Respaldo Energético)

* **Capacidad:** 1000 VA / 500 Watts (120V AC con Regulador Interactivo AVR).
* **Panel Frontal (Banco de Carga 5V):** 4 puertos USB-A (azules) + 1 puerto USB-C.
* **Tomas Traseras (8 Tomas AC):**
  * **4 con Batería + AVR:** Mac Mini M4, Monitor KOORUI 24" 165Hz, Router Wi-Fi ISP.
  * **4 de Solo Supresión:** Cargadores secundarios y accesorios.
* **Autonomía Operativa:** **35 a 50 minutos** continuos con Mac Mini + Monitor + Router.

---

## 14. 📦 Micro-servidor Local Allwinner H616 (`H616/H313mini84_V2.0`) - [PRODUCCIÓN OPERATIVA 100%]

* **Estado Operativo:** 🟢 **ONLINE / EN PRODUCCIÓN 24/7** (Validado en combate con corte y restauración en vivo).
* **Identificación PCB:** `H616/H313mini84_V2.0` (Allwinner H616 Quad-Core ARM Cortex-A53 @ 1.5 GHz, arquitectura aarch64).
* **Sistema Operativo:** **Armbian Linux 6.18.51-ophub** (Ubuntu Noble 24.04 LTS Server aarch64).
* **Device Tree:** Personalizado y compilado `h10-fixed.dtb` (bus MicroSD activo con `broken-cd` y `vmmc-supply`, Ethernet RMII y PMIC AXP1530).
* **Red:** Ethernet 100 Mbps cableada directo al router ISP con IP fija asignada: **`192.168.1.17`** (Latencia: ~0.5 ms hacia Mac Mini M4).
* **Almacenamiento:**
  * **MicroSD de Sistema:** 32 GB SanDisk (29 GB partición raíz, 27 GB libres).
  * **eMMC Interna:** 16 GB (`mmcblk2`) reservada con Android de fábrica intacto.
* **Alimentación:** Conectada directo al puerto USB frontal 5V (2.1A) de la **UPS CDP R-UPR 1008** (~3W de consumo).
* **Acceso de Administración:** SSH sin contraseña con llave Ed25519 del Mac Mini M4 (`root@192.168.1.17`).
* **Servicios Activos en Producción:**
  * **AdGuard Home v0.107.79:** Panel web en `http://192.168.1.17/` (puerto 53 liberado de `systemd-resolved` con resolución ultra-rápida en 0.5 ms).
  * **API Rest y Daemon Modo Castigo:** `/opt/gestor_castigo.py` y servicio `castigo-api.service` en puerto `8085` (`http://192.168.1.17:8085`).
  * **Automatización Crontab:**
    * **8:00 PM:** Activación automática del Modo Castigo (bloqueo total salvo WhatsApp).
    * **10:00 AM:** Restauración automática de internet a la mañana siguiente.
  * **Clientes Vinculados:**
    * **Samuel:** iPhone (`192.168.1.4`) y Poco X5 Xiaomi (`192.168.1.22` / MAC `a8:9c:ed:a4:40:d4`).
    * **Santiago:** Lenovo Tablet Yoga (`192.168.1.24`), MacBook Air (`192.168.1.15`).
    * **Consola:** Nintendo Switch (`192.168.1.21`).
  * **Display VFD Frontal (7 Segmentos LED Azul):** 🟢 **100% OPERATIVO EN PRODUCCIÓN.** Controlador de hardware **FD655** integrado en carcasa H10.
    * **Pines SoC H616:** `CLK`: PH6 (pin 230), `DAT`: PH7 (pin 231), `PWR`: PH5 (pin 229, línea `vfd:power` activada en DTB).
    * **Driver & Módulo Kernel:** `openvfd.ko` V1.4.4 cargado con `vfd_display_type=0,0,0,6` en `/etc/modprobe.d/openvfd.conf` (Tipo 0 / `LED_decode_tab2` con compensación geométrica para segmentos rotados 180° en hardware).
    * **Calibración Exacta:** Mapeo de cuadrículas `-co 4 0 1 2 3` fijado en `/etc/systemd/system/openvfd.service` (cuadrícula 4 para iconos de estado/puntos, cuadrículas 0 a 3 para los 4 dígitos horarios `HH:MM`). Todos los números del 0 al 9 calibrados y orientados perfectamente al derecho.
    * **Consumo de Memoria:** Binario nativo C optimizado (`OpenVFDService`), consumiendo tan solo **2.7 MB de RAM**.
    * **Carrusel de Telemetría Desk (`h10-telemetry.service`):** Demonio nativo en C (`/usr/local/bin/h10_telemetry_daemon`, consumo de apenas **340 KB de RAM**).
      * Ciclo continuo cada 16s: **10s Hora en vivo** (NTP) ➔ **3s Temperatura SoC H616** (`°C`) ➔ **3s RAM usada** (`MB`).
      * Sincronización en caliente con **Modo Castigo** (`/opt/castigo_state.json`): cuando el toque de queda digital está activo (Samu/Santi/Switch), el icono del reloj despertador (Alarma ⏰ en bus `eth`) se enciende en azul en la esquina derecha del frontal; al levantarse el castigo, se apaga de forma automática.
    * **Fase 2 (`PRJ-08-PHASE-2-IR`) - Control Maestro Infrarrojo de Escritorio:** 🟢 **100% OPERATIVO EN PRODUCCIÓN.**
      * **Mando Emparejado:** **Apple Remote A1294** (Aluminio Unibody, protocolo NEC 38 kHz, ID de Control `0xB7`).
      * **Receptor Hardware:** Sensor IR frontal de la H10 conectado a `PH10` (`allwinner,sun50i-h616-ir`, con resistencia pull-up interna activa en PIO `0x118`).
      * **Demonio Maestro Unificado (`h10_master_daemon`):**
        * Binario nativo C de alto rendimiento (`/usr/local/bin/h10_master_daemon`, consumo de apenas **344 KB de RAM**, 0.0% CPU en reposo con llamadas `poll()`).
        * Administrado bajo el servicio systemd `h10-telemetry.service`.
        * Unifica el carrusel continuo (Hora ➔ Temp ➔ RAM ➔ Alarma Castigo) con la máquina de estados interactiva del control remoto sin colisiones en el display.
      * **Matriz Operativa del Mando:**
        * ▶⏸ **Botón PLAY / PAUSA (`0x5e`):** **Acceso Directo Maestro (Toggle Puro, Sin Validación).** Desde el reloj/carrusel conmuta instantáneamente el Modo Castigo con un solo toque (muestra `C-On` o `C-OF`, conmuta el LED de alarma en hardware en 0ms y retorna al reloj sin meterse a ningún menú).
        * 🔘 **Botón MENU (`0x02`):** Activa el menú interactivo iniciando de forma segura en `dISP` y cicla secuencialmente:
          * `dISP` ➔ Regulador de brillo VFD (cicla presets: `br 7`, `br 5`, `br 3`, `br 1`).
          * `CAST` ➔ Muestra estado dinámico (`C-On` / `C-OF`) y permite conmutarlo.
          * `LInK` ➔ Diagnóstico de conectividad (`tS-OP` con Tailscale/VPS, `no-tS`, `no-Et`).
          * `M-M4` ➔ Ping en tiempo real al Mac Mini M4 (`M4-On` despierto, `M4-SL` reposo).
          * `IP  ` ➔ Desplazamiento secuencial del IP (`192.` ➔ `168.` ➔ `1.  ` ➔ `17  `).
        * ⚪ **Botón CENTRO (`0x5d`) o Flecha DERECHA (`0x07`):** **SELECT / EJECUTAR.** Confirma y ejecuta la acción del ítem seleccionado (la flecha Derecha permite seleccionar cómodamente sin depender del botón central cuando falla mecánicamente).
        * 🔼🔽 **Flechas ARRIBA / ABAJO / IZQ:** Navegación bidireccional ágil por los ítems del menú.
        * ⏱️ **Auto-Exit de Inactividad:** 8 segundos sin interacción de botones retorna automáticamente al reloj/carrusel.

---

## 15. ☁️ Servidor Cloud VPS Contabo (`Hermes Server` - Cloud 24/7)

* **Proveedor:** Contabo Cloud VPS (Alemania / Datacenter Tier 3).
* **Identificadores:** Instance ID `203327863` | `vmi3327863` | IP: `185.182.187.128`.
* **Cargas de Trabajo:** Demonio Always-On de **Hermes Agent**, SQLite `inventario_ssi.db` (3.917 registros), bot de Telegram y crontabs nocturnos.

---

## 16. 🌐 Router Wi-Fi & Terminal Óptica (ISP)

* **Función:** Conexión troncal de fibra óptica de la casa/oficina conectada a toma de batería de la UPS CDP.

---

## 17. ⌚ Xiaomi Smart Band 8 Pro (Biometría, GNSS y Centinela de Salud)

* **Dispositivo:** **Xiaomi Smart Band 8 Pro** (Diseño rectangular con pantalla AMOLED de 1.74", 336 × 480 a 60 Hz).
* **Sensores Integrados:**
  * Sensor PPG óptico de 4 canales de alta precisión (Frecuencia Cardíaca continua + SpO2 en sangre día/noche).
  * Acelerómetro de 3 ejes y Giroscopio (detección de pasos, cadencia y fases de sueño REM/profundo/ligero).
  * Sensor de luz ambiental (ajuste automático de brillo).
* **Geolocalización Independiente:** Chip GNSS multiconstelación integrado (**GPS, GLONASS, Galileo, Beidou, QZSS**) para registro de rutas sin necesidad obligatoria del iPhone.
* **Batería y Autonomía:** Batería de 289 mAh (hasta 10-14 días con monitoreo continuo inteligente).
* **Canal de Datos y Sincronización:**
  * Enlace Bluetooth 5.3 BLE con iPhone hacia app **Mi Fitness**.
  * Escritura automática en **Apple Health (Salud de iOS)**: Pasos, Calorías activas, Frecuencia Cardíaca, Sueño, SpO2 y Entrenamientos (*Workouts*).
  * Puente automatizado vía **iOS Shortcuts (Atajos)** hacia el VPS de **Hermes**.
* **Rol en el Ecosistema:** Sensor biométrico 24/7 de Jimmy para recuperación de sueño, desgaste en inspecciones de campo en Cali, telemetría deportiva y cruce geográfico de rutas.

---

## 📊 Matriz General de Cacharros y Equipamiento

| Dispositivo / Cacharro | Categoría | Alimentación / Batería | Conectividad | Rol Principal |
| :--- | :--- | :--- | :--- | :--- |
| **Mac Mini M4 (16GB)** | Computador Principal | UPS CDP (120V Batería) | Wi-Fi / Ethernet / BT | Cerebro, Antigravity IDE, desarrollo, slicing 3D |
| **Clúster Linkind (4x)** | Domótica / Energía | Red 120V AC (15A/1800W)| Wi-Fi 2.4 GHz | Apagado Ender-3, telemetría UPS, audio y taller |
| **Lenovo Tab P11 (1ra Gen)**| Tablet 11" 2K | Batería 7.700mAh (GaN 30W)| Wi-Fi 5GHz / BT / USB-C | Lectura de planos, PDFs, dashboard Obsidian, campo |
| **Sony WH-1000XM3** | Audífonos Flagship ANC | Batería 30h (USB-C GaN) | Bluetooth / 3.5mm | Foco profundo y programación en Mac Mini |
| **Bose SoundLink (404600)**| Parlante Portátil Hi-Fi | Fuente 17-20V / Linkind #3 | Bluetooth / Jack 3.5mm | Sonido acústico premium en el escritorio |
| **Soundcore P31i** | Audio TWS / ANC Adapt. | Batería Interna (Estuche) | Bluetooth | Salidas de campo, notas de voz con Hermes |
| **Creality Ender-3 V3** | Impresora 3D (FDM) | Linkind #1 (Auto-apagado)| USB / Tarjeta SD | Fabricación de carcasas, cajas y soportes |
| **UGREEN Nexode 30W** | Cargador Rápido GaN | Red 120V AC (Plegable) | USB-C PD / PPS | Carga rápida iPhone, Lenovo Tab P11 y audio |
| **SSD EXT MAC (120GB)** | Almacenamiento Externo | Bus USB (Mac Mini) | USB 3.0 | Protección TBW del SSD interno del Mac |
| **Monitor KOORUI 24"** | Pantalla Gaming / Dev | UPS CDP (120V Batería) | HDMI ×2 / DP | Visualización fluida 165Hz sin fatiga visual |
| **iPhone de Jimmy** | Terminal Móvil | Batería Interna | 4G / Wi-Fi / BT | Evidencias en terreno, Telegram, Find My |
| **UGREEN FineTrack** | Rastreador Smart Tag | Pila Botón (2 años) | Apple Find My (BLE) | Rastreo y custodia de maletín de campo |
| **UPS CDP R-UPR 1008** | Energía y Respaldo | Linkind #2 / Red 120V | Tomas AC + USB 5V | Blindaje contra apagones y picos |
| **Placa Allwinner H616** | Micro-servidor | Puerto USB Frontal UPS | Ethernet / Wi-Fi | Pi-hole DNS, Worker 24/7, VPN, AirPlay |
| **Router Wi-Fi** | Infraestructura Red | UPS CDP (120V Batería) | Fibra / Wi-Fi / LAN | Conectividad local y remota |
| **VPS Contabo Hermes** | Servidor Cloud | Datacenter Tier 3 | Fibra 1 Gbps | Base de datos SSI, Telegram Bot |
| **Xiaomi Band 8 Pro** | Biometría y Salud | Batería 289mAh (10-14d) | BT 5.3 BLE / GNSS GPS | Sueño, SpO2, pulso, pasos y rutas de campo |

---
*Documento actualizado en el vault local de Obsidian. Mantenido por Jimmy Opayome y Antigravity.*
