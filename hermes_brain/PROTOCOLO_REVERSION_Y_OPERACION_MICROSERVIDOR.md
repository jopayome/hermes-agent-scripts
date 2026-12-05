---
title: "Protocolo de Operación, Mantenimiento y Reversión: Micro-servidor y Control Parental"
date: 2026-09-21
author: "Jimmy Opayome & Antigravity"
tags:
  - homelab
  - micro-servidor
  - adguard-home
  - control-parental
  - rollback
  - armbian
  - allwinner-h616
  - procedimientos
type: documentation
status: production
---

# 🔄 Protocolo de Operación, Mantenimiento y Reversión: Micro-servidor Local y Control Parental

> **Ubicación Física:** Laboratorio Local / Centro de Carga UPS CDP R-UPR 1008  
> **Dispositivo:** TV Box Allwinner H616 (`H616/H313mini84_V2.0`)  
> **IP Asignada:** `192.168.1.17` (Ethernet 100 Mbps)  
> **Sistema Operativo:** Armbian Linux 6.18.51-ophub (Ubuntu Noble 24.04 LTS Server aarch64)  
> **Servicio Maestro:** AdGuard Home v0.107.79 (`http://192.168.1.17/`) + API Rest (`:8085`)

---

## 1. 🏗️ Arquitectura de Operación

El sistema funciona interceptando consultas de nombres de dominio (DNS) exclusivamente en los dispositivos asignados a los menores, dejando intacto el resto del tráfico doméstico (Mac Mini M4, Smart TVs, computadores de trabajo).

```mermaid
graph TD
    subgraph DISPOSITIVOS_HIJOS["📱 Dispositivos de Menores (DNS: 192.168.1.17)"]
        IPHONE_SAMU["📱 iPhone Samuel (192.168.1.4)"]
        TAB_SANTI["📱 Tablet Lenovo Yoga (192.168.1.24)"]
        MAC_SANTI["💻 MacBook Air Santi (192.168.1.15)"]
        SWITCH["🎮 Nintendo Switch (192.168.1.21)"]
        POCO["📱 Poco X5 Samu (192.168.1.22)"]
    end

    subgraph MICRO_SERVIDOR["📦 Micro-servidor Allwinner H616 (192.168.1.17)"]
        PORT53["🛡️ Puerto 53: AdGuard Home Engine"]
        API["⚙️ Puerto 8085: castigo-api.service"]
        CRON["⏰ Crontab Diario (8PM ON / 10AM OFF)"]
        WHITE["✅ Whitelist Intocable: WhatsApp (Meta CDN, wa.me)"]
    end

    subgraph RED_CASA["🌐 Resto de la Casa (DNS ISP Normal)"]
        MAC_M4["🖥️ Mac Mini M4 Jimmy (192.168.1.9)"]
        TV["📺 Smart TV Sala"]
        ROUTER["🌐 Router Movistar Askey (192.168.1.1)"]
    end

    IPHONE_SAMU & TAB_SANTI & MAC_SANTI & SWITCH & POCO -.->|"Consultas DNS"| PORT53
    PORT53 --> WHITE
    MAC_M4 & TV -->|"DNS Nativo Directo"| ROUTER
    CRON -->|"Actualiza Estado"| API
    API -->|"Inyecta Reglas"| PORT53
```

---

## 2. 🛡️ Protocolos de Reversión (Rollback Playbooks)

Dependiendo de la situación o la emergencia, aplica el nivel de reversión correspondiente:

---

### 🟢 Nivel 1: Reversión Rápida Inmediata (Quitar el Castigo Manualmente)
**Situación:** Es horario de castigo pero necesitas habilitar internet de inmediato a Samuel, Santiago o la Switch sin esperar a las 10:00 AM.

* **Opción A (Desde la terminal de tu Mac Mini M4):**
  ```bash
  # Restaurar a Samuel:
  curl "http://192.168.1.17:8085/castigo?target=samu&action=off"

  # Restaurar a Santiago:
  curl "http://192.168.1.17:8085/castigo?target=santi&action=off"

  # Restaurar a todos simultáneamente:
  curl "http://192.168.1.17:8085/castigo?target=todos&action=off"
  ```
* **Opción B (Por SSH directo en la cajita):**
  ```bash
  ssh root@192.168.1.17 "python3 /opt/gestor_castigo.py set todos off"
  ```

---

### 🟡 Nivel 2: Pausar el Horario Automático (Modo Vacaciones / Fin de Semana)
**Situación:** Los muchachos están de vacaciones o fin de semana y no quieres que a las 8:00 PM se les corte el internet automáticamente.

1. **Para pausar el cronjob:**
   ```bash
   ssh root@192.168.1.17 "mv /etc/cron.d/modo_castigo /etc/cron.d/modo_castigo.disabled"
   ```
2. **Para asegurar que el internet quede abierto:**
   ```bash
   curl "http://192.168.1.17:8085/castigo?target=todos&action=off"
   ```
3. **Para reactivar el horario automático (cuando terminen las vacaciones):**
   ```bash
   ssh root@192.168.1.17 "mv /etc/cron.d/modo_castigo.disabled /etc/cron.d/modo_castigo"
   ```

---

### 🟠 Nivel 3: Reversión en los Dispositivos (Volver al Wi-Fi de Fábrica)
**Situación:** La cajita se apagó temporalmente, te vas de viaje con la cajita o decides desvincular un equipo del control parental.

#### En el iPhone de Samuel:
1. Ve a **Ajustes** ➔ **Wi-Fi**.
2. Toca la **`(i)` azul** al lado de la red Wi-Fi de tu casa.
3. Baja hasta **Configurar DNS**.
4. Cámbialo de **Manual** a **Automático**.
5. Toca **Guardar** arriba a la derecha. *(Vuelve a usar el DNS de Movistar inmediatamente).*

#### En la Tablet Lenovo Yoga (Android):
1. Ve a **Ajustes** ➔ **Redes e Internet** (o **WLAN**).
2. Toca el **Lápiz ✏️** (Editar red) o la tuerca ⚙️ de la red Wi-Fi.
3. Despliega **Opciones avanzadas** ➔ **Ajustes de IP**.
4. Cámbialo de **Estática** a **DHCP**.
5. Toca **Guardar**.

#### En la Nintendo Switch:
1. **Configuración de la consola** ➔ **Internet** ➔ **Configuración de internet**.
2. Selecciona la red Wi-Fi ➔ **Modificar los ajustes**.
3. **Ajustes de DNS** ➔ Cámbialo a **Automático**.
4. Guarda los ajustes.

---

### 🔴 Nivel 4: Reversión Completa de Hardware (Volver a Android TV de Fábrica)
**Situación:** Quieres vender la TV Box, regalarla o volver a usarla como reproductor de Android TV original.

> [!NOTE]
> **Tu eMMC interna está 100% intacta:** Todo el sistema operativo Linux (Armbian), AdGuard y los scripts se instalaron en la tarjeta MicroSD externa de 32GB. La memoria interna de 16GB jamás fue tocada ni sobreescrita.

1. Desconecta el cable de energía USB de la cajita.
2. **Retira la tarjeta MicroSD** de la ranura lateral.
3. Conecta la cajita por cable HDMI a un televisor y vuelve a enchufar el cable de corriente.
4. **Resultado:** La cajita encenderá inmediatamente con su sistema **Android TV de fábrica**, con su launcher, Netflix y configuraciones originales de fábrica.
5. Si en el futuro quieres volver a tener el micro-servidor, solo vuelves a insertar la MicroSD y la enciendes.

---

## 3. 🩺 Comandos de Auditoría y Salud Operativa

Si en algún momento notas lentitud o dudas del estado del micro-servidor, ejecuta estos comandos desde la terminal de tu Mac Mini M4:

```bash
# 1. Probar latencia de resolución DNS (debe ser < 5ms):
dig @192.168.1.17 google.com +stats | grep "Query time"

# 2. Verificar estado de AdGuard Home:
ssh root@192.168.1.17 "systemctl status AdGuardHome --no-pager"

# 3. Verificar estado de la API de Castigo:
ssh root@192.168.1.17 "systemctl status castigo-api --no-pager"

# 4. Consultar estado actual del castigo vía JSON:
curl -s http://192.168.1.17:8085/status

# 5. Ver últimas consultas bloqueadas o procesadas:
ssh root@192.168.1.17 "tail -n 25 /opt/AdGuardHome/data/querylog.json"

# 6. Reiniciar servicios en caliente si se requiere:
ssh root@192.168.1.17 "systemctl restart AdGuardHome castigo-api"
```

---

## 4. 🗄️ Rutas Críticas en el Sistema de Archivos de la Cajita (`192.168.1.17`)

* Binario y Datos AdGuard: `/opt/AdGuardHome/`
* Configuración Central AdGuard: `/opt/AdGuardHome/AdGuardHome.yaml`
* Script Orquestador Modo Castigo: `/opt/gestor_castigo.py`
* Archivo de Estado JSON: `/opt/castigo_state.json`
* Servicio Systemd API: `/etc/systemd/system/castigo-api.service`
* Tareas Programadas Cron: `/etc/cron.d/modo_castigo`
* Registro de Logs Cron: `/var/log/castigo_cron.log`

---
*Documento integrado en la base de conocimiento maestro de Hermes. Mantenido por Jimmy Opayome y Antigravity.*
