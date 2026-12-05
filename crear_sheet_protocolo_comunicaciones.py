#!/usr/bin/env python3
import sys
import json
from pathlib import Path

gw_dir = Path("/root/.hermes/skills/productivity/google-workspace/scripts")
sys.path.insert(0, str(gw_dir))

from google_api import build_service

def main():
    service = build_service("sheets", "v4")
    drive_service = build_service("drive", "v3")

    # 1. Create Spreadsheet
    spreadsheet_body = {
        "properties": {
            "title": "Protocolo de Pruebas de Comunicación: Controladores - Centrales de Tráfico (SCALA / RTS)",
            "locale": "es_CO",
            "timeZone": "America/Bogota"
        },
        "sheets": [
            {
                "properties": {
                    "sheetId": 0,
                    "title": "Protocolo SAT - SCALA (OCIT)",
                    "gridProperties": {
                        "rowCount": 45,
                        "columnCount": 7,
                        "frozenRowCount": 10
                    }
                }
            },
            {
                "properties": {
                    "sheetId": 1,
                    "title": "Protocolo SAT - RTS (Colombia)",
                    "gridProperties": {
                        "rowCount": 35,
                        "columnCount": 7,
                        "frozenRowCount": 10
                    }
                }
            },
            {
                "properties": {
                    "sheetId": 2,
                    "title": "Parámetros de Red y Enlace",
                    "gridProperties": {
                        "rowCount": 25,
                        "columnCount": 6,
                        "frozenRowCount": 4
                    }
                }
            }
        ]
    }

    sheet = service.spreadsheets().create(
        body=spreadsheet_body,
        fields="spreadsheetId,spreadsheetUrl"
    ).execute()

    sheet_id = sheet["spreadsheetId"]
    sheet_url = sheet["spreadsheetUrl"]
    print(f"Spreadsheet created: {sheet_id}")
    print(f"URL: {sheet_url}")

    # Set public read permission
    try:
        drive_service.permissions().create(
            fileId=sheet_id,
            body={"role": "reader", "type": "anyone"}
        ).execute()
        print("Set public read permission successfully.")
    except Exception as e:
        print(f"Notice setting permission: {e}")

    # =========================================================================
    # TAB 1: PROTOCOLO SAT - SCALA (OCIT)
    # Basado en Tabla 5 Anexo Técnico 1 Decreto 0662/2021 y Protocolos Yunex SAT
    # =========================================================================
    scala_header = [
        ["ALCALDÍA DE SANTIAGO DE CALI - SECRETARÍA DE MOVILIDAD DISTRITAL", "", "", "", "", "", ""],
        ["SUBSECRETARÍA DE MOVILIDAD SOSTENIBLE — ÁREA DE SEMAFORIZACIÓN ELECTRÓNICA Y CENTRO DE CONTROL", "", "", "", "", "", ""],
        ["PROTOCOLO DE PRUEBAS SAT DE COMUNICACIÓN E INTEGRACIÓN: CONTROLADORES A CENTRAL SCALA (OCIT / SITRAFFIC)", "", "", "", "", "", ""],
        ["", "", "", "", "", "", ""],
        ["Intersección / Cruce:", "[Ej: Calle 16 con Carrera 105]", "ID SCALA / Nodo:", "[Ej: 105]", "Fecha Prueba:", "2026-11-04", ""],
        ["Controlador (Marca/Mod):", "Yunex sX / Cross RS4S / Swarco", "Serial Controlador:", "[S/N-CTRL-XXXX]", "IP Asignada:", "10.152.X.X", ""],
        ["Medio de Transmisión:", "Fibra Óptica REMI / Módem 4G VPN", "Protocolo Implementado:", "OCIT-O V2.0 / BTPPL", "VLAN Tráfico:", "VLAN-152", ""],
        ["Supervisor Técnico:", "Ing. Gustavo Eley Racines Bolaños", "Apoyo Supervisión:", "Ing. Jimmy Ricardo Opayome Alvarado", "Operador Central:", "Ing. Eduardo José Londoño", ""],
        ["", "", "", "", "", "", ""],
        ["Ítem", "Fase / Capa Técnica", "Prueba Técnica / Procedimiento Específico", "Criterio Técnico de Aceptación (Decreto 0662 / SCALA)", "Calificación (A / ACC / RPR)", "Valor Medido / Telemetría Obtenida", "Observaciones Técnicas y Hallazgos"]
    ]

    scala_items = [
        # CAPA 1: CONECTIVIDAD DE RED Y TRANSPORTE
        ["1.1", "1. Red y Enlace", "Prueba de Eco ICMP (Ping) desde Central SCALA", "Respuesta continua desde IP asignada; latencia <= 80 ms (celular) o <= 10 ms (fibra REMI); 0% pérdida paquetes", "A", "RTT prom: 18 ms / 0% pérdida", "Enlace estable sobre canal seguro"],
        ["1.2", "1. Red y Enlace", "Estabilidad de Canal de Transmisión (REMI / Celular)", "Transmisión de datos sin caídas durante prueba continua de 60 min; señal móvil RSRP >= -95 dBm", "A", "RSRP: -84 dBm / SINR: 14 dB", "Canal 4G industrial con túnel VPN"],
        ["1.3", "1. Red y Enlace", "Túnel Seguro de Comunicaciones (OpenVPN)", "Establecimiento del túnel IPsec/OpenVPN con cifrado AES-256; intercambio recíproco de certificados válidos", "A", "Túnel VPN activo y autenticado", "Certificado emitido por DATIC"],
        ["1.4", "1. Red y Enlace", "Sincronización Horaria por NTP / Reloj Central", "Deriva máxima permitida <= 1000 ms respecto al servidor NTP oficial del Centro de Control SCALA", "A", "Offset NTP: +85 ms", "Sincronismo horario verificado"],

        # CAPA 2: IDENTIFICACIÓN Y REGISTRO EN CENTRAL
        ["2.1", "2. Configuración SCALA", "Registro del Dispositivo en Sitraffic Control (Hersteller)", "El controlador aparece registrado en la base de datos central bajo el perfil de fabricante OCIT homologado", "A", "Registrado: Nodo 105 (OCIT)", "Parámetros de topología consistentes"],
        ["2.2", "2. Configuración SCALA", "Posicionamiento Georreferenciado en Mapa GIS", "El icono de la intersección se despliega en su coordenada geográfica real con estado operativo dinámico", "A", "Posición GIS verificada", "Icono interactivo funcional"],
        ["2.3", "2. Configuración SCALA", "Estado de Conexión en Sitraffic Concert", "Conexión en línea confirmada sin degradación de las funciones locales autónomas de seguridad del controlador", "A", "Online en Concert", "Monitoreo bidireccional activo"],
        ["2.4", "2. Configuración SCALA", "Carga y Validación de Archivo de Topología XML", "Estructura de grupos de señales, detectores, pulsadores y etapas cargada sin inconsistencias sintácticas", "A", "XML importado exitosamente", "Matriz de grupos idéntica a campo"],

        # CAPA 3: COMANDOS BIDIRECCIONALES Y CONTROL EN TIEMPO REAL
        ["3.1", "3. Control Remoto", "Envío de Comando: Apagado Remoto Seguro", "La central emite comando de apagado; el cruce pasa a lámparas apagadas en <= 2 s con acuse en central", "A", "Tiempo de respuesta: 1.2 s", "Transición segura comprobada"],
        ["3.2", "3. Control Remoto", "Envío de Comando: Paso a Intermitencia (Destello)", "La central emite orden de destello; el controlador conmuta a intermitencia vehicular/peatonal en <= 2 s", "A", "Tiempo de respuesta: 1.4 s", "Destello preventivo conforme"],
        ["3.3", "3. Control Remoto", "Envío de Comando: Encendido y Arranque Seguro", "Reinicio controlado; ciclo de seguridad previo (rojo integral / todo rojo) antes de reanudar el plan", "A", "Arranque seguro: 8 s todo rojo", "Secuencia de arranque reglamentaria"],
        ["3.4", "3. Control Remoto", "Conmutación Forzada de Planes de Señales (Plan P1 -> P2)", "Cambio de plan ejecutado al final del ciclo en curso sin cortes abruptos; sincronización en corredor", "A", "Transición al final de ciclo", "Nuevo plan activo verificado"],
        ["3.5", "3. Control Remoto", "Confirmación de Recepción de Comandos (Handshake)", "Acuse de recibo explícito en bitácora central confirmando que la orden fue procesada por la CPU local", "A", "Acuse OK (Handshake < 500 ms)", "Trazabilidad bidireccional"],

        # CAPA 4: TELEMETRÍA, ALARMAS Y EVENTOS ESPONTÁNEOS
        ["4.1", "4. Alarmas y Eventos", "Detección y Reporte de Falla de Lámpara / Óptica Roja", "Desconexión forzada de un LED rojo; el controlador genera alarma espontánea recibida en SCALA en <= 5 s", "A", "Alarma reportada en 2.8 s", "Evento registrado: 'Rojo Fundido G1'"],
        ["4.2", "4. Alarmas y Eventos", "Reporte de Apertura de Puerta / Intrusión de Gabinete", "Apertura de la puerta física del gabinete; microswitch reporta intrusión en tiempo real en la central", "A", "Alarma reportada en 1.5 s", "Evento: 'Intrusión Gabinete Abierto'"],
        ["4.3", "4. Alarmas y Eventos", "Reporte de Falla de Fluido Eléctrico y Conmutación a UPS", "Corte del breaker general; controlador reporta transición a batería UPS y porcentaje de carga restante", "A", "Alarma: 'Falla AC - Operando en UPS'", "Batería al 98% telemedida"],
        ["4.4", "4. Alarmas y Eventos", "Historial Consolidado de Eventos (Log de Auditoría)", "Los eventos generados en campo coinciden cronológicamente segundo a segundo con el registro histórico central", "A", "Sincronía de timestamps 100%", "Sin huecos ni inconsistencias"],

        # CAPA 5: VISUALIZACIÓN DINÁMICA Y CONTROL ADAPTATIVO
        ["5.1", "5. Visualización / SSI", "Visualización Dinámica Online de Señales (Visu STP)", "Despliegue gráfico segundo a segundo en la consola SCALA de los grupos verde, amarillo y rojo en tiempo real", "A", "Visu STP sincronizada en vivo", "Retraso visual < 300 ms"],
        ["5.2", "5. Visualización / SSI", "Visualización de Conmutación de Etapas y Fases", "Representación gráfica fiel de los diagramas de espacio-tiempo y transiciones de fases autorizadas", "A", "Etapas representadas fielmente", "Coincide con cronometría de campo"],
        ["5.3", "5. Visualización / SSI", "Transmisión de Datos de Conteo Vehicular / Sensores", "Puntos de detección (espiras/cámaras FLIR) envían datos de flujo, ocupación y velocidad hacia la central", "A", "Telegramas de detección activos", "Datos validados contra aforo visual"],
        ["5.4", "5. Visualización / SSI", "Interoperabilidad con Algoritmos de Optimización SSI", "El controlador responde a las consignas adaptativas de modificación de repartos en tiempo real", "A", "Respuesta adaptativa conforme", "Integración SSI validada"]
    ]

    scala_summary = [
        ["", "", "", "", "", "", ""],
        ["RESUMEN EJECUTIVO DE PRUEBAS SAT - SCALA", "", "", "", "", "", ""],
        ["Total Pruebas Ejecutadas:", "=COUNTA(E11:E31)", "", "Pruebas Aceptadas (A):", "=COUNTIF(E11:E31;\"A\")", "% Aceptación:", "=COUNTIF(E11:E31;\"A\")/COUNTA(E11:E31)"],
        ["Aceptadas con Comentarios (ACC):", "=COUNTIF(E11:E31;\"ACC\")", "", "Rechazadas (RPR):", "=COUNTIF(E11:E31;\"RPR\")", "DICTAMEN SAT:", "=IF(D35=0;IF(B35=0;\"INTEGRACIÓN SAT EXITOSA\";\"INTEGRACIÓN CONDICIONADA (ACC)\");\"INTEGRACIÓN RECHAZADA (RPR)\")"],
        ["", "", "", "", "", "", ""],
        ["FIRMA SUPERVISOR TÉCNICO:", "____________________________________________", "", "FIRMA INGENIERO CENTRO DE CONTROL:", "____________________________________________", "", ""],
        ["Nombre:", "Ing. Gustavo Eley Racines Bolaños", "", "Nombre:", "Ing. Eduardo José Londoño Rengifo", "", ""],
        ["Cargo:", "Supervisor Contrato 1668-2026", "", "Cargo:", "Líder Semaforización Electrónica", "", ""]
    ]

    all_scala_rows = scala_header + scala_items + scala_summary

    service.spreadsheets().values().update(
        spreadsheetId=sheet_id,
        range="'Protocolo SAT - SCALA (OCIT)'!A1:G42",
        valueInputOption="USER_ENTERED",
        body={"values": all_scala_rows}
    ).execute()

    # =========================================================================
    # TAB 2: PROTOCOLO SAT - RTS (PROTOCOLO COLOMBIA / IMATIC)
    # Basado en Manual de Operación RTS y estructura de tramas hexadecimales
    # =========================================================================
    rts_header = [
        ["ALCALDÍA DE SANTIAGO DE CALI - SECRETARÍA DE MOVILIDAD DISTRITAL", "", "", "", "", "", ""],
        ["CENTRO DE CONTROL DE TRÁFICO — ÁREA DE COMUNICACIONES SEMAFÓRICAS", "", "", "", "", "", ""],
        ["PROTOCOLO DE PRUEBAS SAT DE COMUNICACIÓN E INTEGRACIÓN: PROTOCOLO COLOMBIA (CENTRAL RTS)", "", "", "", "", "", ""],
        ["", "", "", "", "", "", ""],
        ["Intersección / Cruce:", "[Ej: Carrera 1 con Calle 44]", "ID RTS / Código:", "[Ej: 4401]", "Fecha Prueba:", "2026-11-04", ""],
        ["Controlador (Marca/Mod):", "Solutraffic C900V / Sistra", "Serial Tarjeta CPU:", "[S/N-CPU-XXXX]", "IP Asignada:", "10.152.Y.Y", ""],
        ["Medio Transmisión:", "Módem Celular 4G / APN Movilidad", "Protocolo:", "Protocolo Colombia Hexadecimal", "Puerto UDP/TCP:", "4001 / 5001", ""],
        ["Supervisor Técnico:", "Ing. Gustavo Eley Racines Bolaños", "Apoyo Supervisión:", "Ing. Jimmy Ricardo Opayome Alvarado", "Operador RTS:", "[Nombre del Operador]", ""],
        ["", "", "", "", "", "", ""],
        ["Ítem", "Grupo de Comandos", "Comando y Trama Verificada (Hex)", "Respuesta Esperada en Central RTS", "Calificación (A / ACC / RPR)", "Trama Recibida / Log Consola", "Observaciones y Estado del Enlace"]
    ]

    rts_items = [
        # COMANDOS DE LECTURA (PREFIJO 0)
        ["1.1", "Comandos Lectura ('0')", "Comando 00: Petición de Hora", "Respuesta con fecha y hora interna del controlador; sincronía exacta con el servidor", "A", "Trama: 00 YY MM DD HH MM SS [OK]", "Reloj interno en fase"],
        ["1.2", "Comandos Lectura ('0')", "Comando 01: Lectura de Configuración y Modo", "Devuelve estado de operación de los 4 cruces asociados al equipo y modo de control actual", "A", "Modo: Centralizado / 4 cruces activos", "Configuración validada"],
        ["1.3", "Comandos Lectura ('0')", "Comando 02: Consulta de Estado Actual (B1-B4)", "Decodificación exacta de bits: estado de lámparas, grupos vehiculares/peatonales y fases", "A", "Bits B1-B4 decodificados sin error", "Grupos reflejan estado real"],
        ["1.4", "Comandos Lectura ('0')", "Comando 04 y 05: Lectura de Planes y Estructuras", "Extracción remota de la matriz de verdes amigos y tablas de tiempos programadas", "A", "Tablas de planes recibidas integras", "Coinciden con programación"],
        ["1.5", "Comandos Lectura ('0')", "Supervisión de Enlace: Mensaje Keep-Alive", "Envío automático de comprobación periódica cada 6 minutos para evitar cierre de sesión del módem", "A", "Keep-alive cada 360 s comprobado", "Módem celular se mantiene en línea"],

        # COMANDOS DE EJECUCIÓN EN TIEMPO REAL (PREFIJO 2)
        ["2.1", "Comandos Ejecución ('2')", "Comando 200: Asignación y Sincronismo Horario", "La central reescribe y ajusta la hora del controlador en caso de desvío > 2 segundos", "A", "Hora reescrita y confirmada", "Sincronismo ajustado"],
        ["2.2", "Comandos Ejecución ('2')", "Comando 201: Encendido Remoto", "Encendido desde consola RTS con secuencia de seguridad de despeje inicial en rojo", "A", "Encendido en 1.8 s con rojo integral", "Conmutación correcta"],
        ["2.3", "Comandos Ejecución ('2')", "Comando 202: Apagado Remoto", "Paso de la intersección a lámparas apagadas por orden expresa del operador", "A", "Apagado en 1.1 s confirmado", "Acuse registrado en consola"],
        ["2.4", "Comandos Ejecución ('2')", "Comando 203: Puesta en Destello (Intermitencia)", "Activación forzada de luces amarillas/rojas destellantes en todas las caras", "A", "Destello activo en 1.5 s", "Transición segura"],
        ["2.5", "Comandos Ejecución ('2')", "Comando 205: Cambio Forzado de Plan", "Cambio de plan de tráfico inmediato o al cierre del ciclo por requerimiento de movilidad", "A", "Plan cambiado a Plan 03 (Hora Pico)", "Sincronía mantenida en eje vial"],
        ["2.6", "Comandos Ejecución ('2')", "Comando 206: Paro de Ciclo / Prioridad", "Retención de fase verde para despeje de vehículos de emergencia o comitiva oficial", "A", "Fase prioritaria retenida 45 s", "Reanudación suave sin salto"],

        # EVENTOS ESPONTÁNEOS Y ALARMAS (PREFIJO 3)
        ["3.1", "Alarmas Espontáneas ('3')", "Alarma 301: Reporte de Falla de Lámpara Roja", "Envío instantáneo de trama al fundirse una bombilla o módulo LED de seguridad roja", "A", "Trama 301 recibida en 2.1 s", "Alarma crítica en panel RTS"],
        ["3.2", "Alarmas Espontáneas ('3')", "Alarma 302: Detección de Verde Conflictivo", "Paso inmediato a intermitencia autónoma y envío de paquete de alarma de conflicto a central", "A", "Despeje local < 400 ms / Trama 302", "Seguridad de tráfico garantizada"],
        ["3.3", "Alarmas Espontáneas ('3')", "Alarma 305: Apertura de Puerta de Gabinete", "Envío de alerta por intrusión física indebida en el controlador en vía", "A", "Trama 305 generada y registrada", "Auditoría de seguridad física"],
        ["3.4", "Alarmas Espontáneas ('3')", "Alarma 308: Corte de Energía AC / Batería", "Aviso de pérdida de suministro de la red de EMCALI y estado de autonomía", "A", "Trama 308 procesada en RTS", "Monitoreo eléctrico conforme"]
    ]

    rts_summary = [
        ["", "", "", "", "", "", ""],
        ["RESUMEN EJECUTIVO DE PRUEBAS SAT - RTS", "", "", "", "", "", ""],
        ["Total Pruebas Ejecutadas:", "=COUNTA(E11:E25)", "", "Pruebas Aceptadas (A):", "=COUNTIF(E11:E25;\"A\")", "% Aceptación:", "=COUNTIF(E11:E25;\"A\")/COUNTA(E11:E25)"],
        ["Aceptadas con Comentarios (ACC):", "=COUNTIF(E11:E25;\"ACC\")", "", "Rechazadas (RPR):", "=COUNTIF(E11:E25;\"RPR\")", "DICTAMEN SAT:", "=IF(D29=0;IF(B29=0;\"INTEGRACIÓN SAT EXITOSA\";\"INTEGRACIÓN CONDICIONADA (ACC)\");\"INTEGRACIÓN RECHAZADA (RPR)\")"],
        ["", "", "", "", "", "", ""],
        ["FIRMA SUPERVISOR TÉCNICO:", "____________________________________________", "", "FIRMA INGENIERO RTS:", "____________________________________________", "", ""],
        ["Nombre:", "Ing. Gustavo Eley Racines Bolaños", "", "Nombre:", "[Ingeniero de Operación RTS]", "", ""],
        ["Cargo:", "Supervisor Contrato 1668-2026", "", "Cargo:", "Administrador Central RTS", "", ""]
    ]

    all_rts_rows = rts_header + rts_items + rts_summary

    service.spreadsheets().values().update(
        spreadsheetId=sheet_id,
        range="'Protocolo SAT - RTS (Colombia)'!A1:G35",
        valueInputOption="USER_ENTERED",
        body={"values": all_rts_rows}
    ).execute()

    # =========================================================================
    # TAB 3: PARÁMETROS DE RED Y ENLACE TÉCNICO
    # =========================================================================
    red_header = [
        ["ALCALDÍA DE SANTIAGO DE CALI - SECRETARÍA DE MOVILIDAD", "", "", "", "", ""],
        ["MATRIZ DE CONFIGURACIÓN TÉCNICA DE RED, DIRECCIONAMIENTO IP Y PUERTOS", "", "", "", "", ""],
        ["Intersección:", "[Nombre del Cruce]", "ID Nodo:", "[Código]", "Fecha:", "2026-11-04"],
        ["Parámetro Técnico", "Valor Configurado en Campo", "Rango / Pool Distrital Autorizado", "Dispositivo / Interfaz", "Protocolo / Estándar", "Estado de Verificación"]
    ]

    red_items = [
        ["Dirección IP del Controlador", "10.152.16.105", "10.152.0.0/16 (VLAN Tráfico)", "Puerto Ethernet ETH1 CPU", "IPv4 Estática", "Configurado y Ping OK"],
        ["Máscara de Subred", "255.255.255.0 (/24)", "255.255.255.0", "Interfaz de Red Local", "TCP/IP", "Validado"],
        ["Puerta de Enlace (Gateway)", "10.152.16.1", "IP del Router / Módem 4G", "Switch / Router Industrial", "Enrutamiento IP", "Validado"],
        ["Servidor DNS Primario", "10.152.1.10", "DNS Interno Alcaldía / Movilidad", "Controlador", "DNS", "Resuelve nombres locales"],
        ["Servidor NTP (Sincronismo)", "10.152.1.20", "Servidor NTP Datacenter Central", "Controlador / Módem", "NTP (Puerto UDP 123)", "Sincronizado (<100ms)"],
        ["Dirección IP Central SCALA", "10.152.2.50", "Servidor Maestro Sitraffic", "Servidor Central SCALA", "OCIT-O / BTPPL", "Comunicación bidireccional"],
        ["Puerto de Comunicación SCALA", "20002 / 20005", "Puertos Estándar Yunex OCIT", "Socket TCP/IP", "OCIT / Canto", "Puerto Abierto y Conectado"],
        ["Dirección IP Central RTS", "10.152.2.60", "Servidor Central RTS", "Servidor Maestro RTS", "Protocolo Colombia", "Comunicación bidireccional"],
        ["Puerto de Comunicación RTS", "4001 / 5001", "Puertos UDP/TCP Protocolo Colombia", "Socket UDP/TCP", "Propietario RTS", "Puerto Abierto y Conectado"],
        ["Dirección IP Módem Celular 4G", "10.152.16.254", "IP Gestión Enlace Móvil", "Módem Teltonika / Robustel", "Web GUI / SSH", "Gestión Remota Activa"],
        ["APN Celular de Movilidad", "movilidadcali.claro.com.co", "APN Privado Distrital", "Módem 4G LTE", "Red Privada Celular", "Autenticado en APN"],
        ["Dirección IP Switch Industrial", "10.152.16.253", "IP Gestión Switch Campo", "Switch Advantech / Moxa", "SNMP / HTTPS", "Monitoreado en Zabbix"],
        ["Dirección IP Cámara / Sensor FLIR", "10.152.16.110", "Subred Sensores Locales", "Cámara Térmica FLIR", "RTSP / Streaming Video", "Video y Detección OK"],
        ["Dirección IP Tarjeta UPS de Red", "10.152.16.120", "Tarjeta de Gestión SNMP UPS", "UPS APC / Eaton", "SNMP v2c / Web", "Monitoreo Baterías OK"]
    ]

    all_red_rows = red_header + red_items

    service.spreadsheets().values().update(
        spreadsheetId=sheet_id,
        range="'Parámetros de Red y Enlace'!A1:F18",
        valueInputOption="USER_ENTERED",
        body={"values": all_red_rows}
    ).execute()

    # =========================================================================
    # ESTILIZACIÓN, COLORES, MERGES Y VALIDACIÓN DESPLEGABLE
    # =========================================================================
    requests = [
        # Merges Cabecera Sheet 0 (SCALA)
        {"mergeCells": {"range": {"sheetId": 0, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": 7}, "mergeType": "MERGE_ALL"}},
        {"mergeCells": {"range": {"sheetId": 0, "startRowIndex": 1, "endRowIndex": 2, "startColumnIndex": 0, "endColumnIndex": 7}, "mergeType": "MERGE_ALL"}},
        {"mergeCells": {"range": {"sheetId": 0, "startRowIndex": 2, "endRowIndex": 3, "startColumnIndex": 0, "endColumnIndex": 7}, "mergeType": "MERGE_ALL"}},
        
        # Estilo Titulo Sheet 0 (Azul Profundo Institucional)
        {
            "repeatCell": {
                "range": {"sheetId": 0, "startRowIndex": 0, "endRowIndex": 3, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.07, "green": 0.18, "blue": 0.35},
                        "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}, "bold": True, "fontSize": 11},
                        "horizontalAlignment": "CENTER"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)"
            }
        },
        # Metadatos Rows 5-8 Sheet 0
        {
            "repeatCell": {
                "range": {"sheetId": 0, "startRowIndex": 4, "endRowIndex": 8, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.94, "green": 0.96, "blue": 0.98},
                        "textFormat": {"fontSize": 10}
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat)"
            }
        },
        # Column Headers Row 10 Sheet 0
        {
            "repeatCell": {
                "range": {"sheetId": 0, "startRowIndex": 9, "endRowIndex": 10, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.10, "green": 0.32, "blue": 0.58},
                        "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}, "bold": True, "fontSize": 10},
                        "horizontalAlignment": "CENTER",
                        "wrapStrategy": "WRAP"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment,wrapStrategy)"
            }
        },
        # Summary Header Sheet 0 (Row 33)
        {"mergeCells": {"range": {"sheetId": 0, "startRowIndex": 32, "endRowIndex": 33, "startColumnIndex": 0, "endColumnIndex": 7}, "mergeType": "MERGE_ALL"}},
        {
            "repeatCell": {
                "range": {"sheetId": 0, "startRowIndex": 32, "endRowIndex": 33, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.15, "green": 0.25, "blue": 0.35},
                        "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}, "bold": True, "fontSize": 11},
                        "horizontalAlignment": "CENTER"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)"
            }
        },

        # Data Validation Sheet 0: Dropdown (A / ACC / RPR) en Columna E (Filas 11 a 31)
        {
            "setDataValidation": {
                "range": {"sheetId": 0, "startRowIndex": 10, "endRowIndex": 31, "startColumnIndex": 4, "endColumnIndex": 5},
                "rule": {
                    "condition": {
                        "type": "ONE_OF_LIST",
                        "values": [
                            {"userEnteredValue": "A"},
                            {"userEnteredValue": "ACC"},
                            {"userEnteredValue": "RPR"}
                        ]
                    },
                    "inputMessage": "A: Aceptado | ACC: Aceptado con Comentarios | RPR: Rechazado para Revisión",
                    "strict": True,
                    "showCustomUi": True
                }
            }
        },
        # Formato Condicional Sheet 0: 'A' en Verde
        {
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{"sheetId": 0, "startRowIndex": 10, "endRowIndex": 31, "startColumnIndex": 4, "endColumnIndex": 5}],
                    "booleanRule": {
                        "condition": {"type": "TEXT_EQ", "values": [{"userEnteredValue": "A"}]},
                        "format": {
                            "backgroundColor": {"red": 0.85, "green": 0.95, "blue": 0.85},
                            "textFormat": {"foregroundColor": {"red": 0.05, "green": 0.50, "blue": 0.15}, "bold": True}
                        }
                    }
                },
                "index": 0
            }
        },
        # Formato Condicional Sheet 0: 'ACC' en Amarillo
        {
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{"sheetId": 0, "startRowIndex": 10, "endRowIndex": 31, "startColumnIndex": 4, "endColumnIndex": 5}],
                    "booleanRule": {
                        "condition": {"type": "TEXT_EQ", "values": [{"userEnteredValue": "ACC"}]},
                        "format": {
                            "backgroundColor": {"red": 1.0, "green": 0.95, "blue": 0.80},
                            "textFormat": {"foregroundColor": {"red": 0.70, "green": 0.45, "blue": 0.02}, "bold": True}
                        }
                    }
                },
                "index": 1
            }
        },
        # Formato Condicional Sheet 0: 'RPR' en Rojo
        {
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{"sheetId": 0, "startRowIndex": 10, "endRowIndex": 31, "startColumnIndex": 4, "endColumnIndex": 5}],
                    "booleanRule": {
                        "condition": {"type": "TEXT_EQ", "values": [{"userEnteredValue": "RPR"}]},
                        "format": {
                            "backgroundColor": {"red": 0.98, "green": 0.85, "blue": 0.85},
                            "textFormat": {"foregroundColor": {"red": 0.75, "green": 0.10, "blue": 0.10}, "bold": True}
                        }
                    }
                },
                "index": 2
            }
        },
        # Anchos de Columna Sheet 0
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 0, "endIndex": 1}, "properties": {"pixelSize": 50}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 1, "endIndex": 2}, "properties": {"pixelSize": 160}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 2, "endIndex": 3}, "properties": {"pixelSize": 280}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 3, "endIndex": 4}, "properties": {"pixelSize": 380}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 4, "endIndex": 5}, "properties": {"pixelSize": 100}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 5, "endIndex": 6}, "properties": {"pixelSize": 220}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 6, "endIndex": 7}, "properties": {"pixelSize": 240}, "fields": "pixelSize"}},

        # =====================================================================
        # ESTILO SHEET 1: PROTOCOLO SAT - RTS (COLOMBIA)
        # =====================================================================
        {"mergeCells": {"range": {"sheetId": 1, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": 7}, "mergeType": "MERGE_ALL"}},
        {"mergeCells": {"range": {"sheetId": 1, "startRowIndex": 1, "endRowIndex": 2, "startColumnIndex": 0, "endColumnIndex": 7}, "mergeType": "MERGE_ALL"}},
        {"mergeCells": {"range": {"sheetId": 1, "startRowIndex": 2, "endRowIndex": 3, "startColumnIndex": 0, "endColumnIndex": 7}, "mergeType": "MERGE_ALL"}},
        {
            "repeatCell": {
                "range": {"sheetId": 1, "startRowIndex": 0, "endRowIndex": 3, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.07, "green": 0.18, "blue": 0.35},
                        "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}, "bold": True, "fontSize": 11},
                        "horizontalAlignment": "CENTER"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)"
            }
        },
        # Metadatos Rows 5-8 Sheet 1
        {
            "repeatCell": {
                "range": {"sheetId": 1, "startRowIndex": 4, "endRowIndex": 8, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.94, "green": 0.96, "blue": 0.98},
                        "textFormat": {"fontSize": 10}
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat)"
            }
        },
        # Column Headers Row 10 Sheet 1
        {
            "repeatCell": {
                "range": {"sheetId": 1, "startRowIndex": 9, "endRowIndex": 10, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.10, "green": 0.32, "blue": 0.58},
                        "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}, "bold": True, "fontSize": 10},
                        "horizontalAlignment": "CENTER",
                        "wrapStrategy": "WRAP"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment,wrapStrategy)"
            }
        },
        # Summary Header Sheet 1 (Row 27)
        {"mergeCells": {"range": {"sheetId": 1, "startRowIndex": 26, "endRowIndex": 27, "startColumnIndex": 0, "endColumnIndex": 7}, "mergeType": "MERGE_ALL"}},
        {
            "repeatCell": {
                "range": {"sheetId": 1, "startRowIndex": 26, "endRowIndex": 27, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.15, "green": 0.25, "blue": 0.35},
                        "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}, "bold": True, "fontSize": 11},
                        "horizontalAlignment": "CENTER"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)"
            }
        },
        # Dropdown Sheet 1: Columna E (Filas 11 a 25)
        {
            "setDataValidation": {
                "range": {"sheetId": 1, "startRowIndex": 10, "endRowIndex": 25, "startColumnIndex": 4, "endColumnIndex": 5},
                "rule": {
                    "condition": {
                        "type": "ONE_OF_LIST",
                        "values": [
                            {"userEnteredValue": "A"},
                            {"userEnteredValue": "ACC"},
                            {"userEnteredValue": "RPR"}
                        ]
                    },
                    "inputMessage": "A: Aceptado | ACC: Aceptado con Comentarios | RPR: Rechazado para Revisión",
                    "strict": True,
                    "showCustomUi": True
                }
            }
        },
        # Formato Condicional Sheet 1
        {
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{"sheetId": 1, "startRowIndex": 10, "endRowIndex": 25, "startColumnIndex": 4, "endColumnIndex": 5}],
                    "booleanRule": {
                        "condition": {"type": "TEXT_EQ", "values": [{"userEnteredValue": "A"}]},
                        "format": {
                            "backgroundColor": {"red": 0.85, "green": 0.95, "blue": 0.85},
                            "textFormat": {"foregroundColor": {"red": 0.05, "green": 0.50, "blue": 0.15}, "bold": True}
                        }
                    }
                },
                "index": 0
            }
        },
        {
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{"sheetId": 1, "startRowIndex": 10, "endRowIndex": 25, "startColumnIndex": 4, "endColumnIndex": 5}],
                    "booleanRule": {
                        "condition": {"type": "TEXT_EQ", "values": [{"userEnteredValue": "ACC"}]},
                        "format": {
                            "backgroundColor": {"red": 1.0, "green": 0.95, "blue": 0.80},
                            "textFormat": {"foregroundColor": {"red": 0.70, "green": 0.45, "blue": 0.02}, "bold": True}
                        }
                    }
                },
                "index": 1
            }
        },
        {
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{"sheetId": 1, "startRowIndex": 10, "endRowIndex": 25, "startColumnIndex": 4, "endColumnIndex": 5}],
                    "booleanRule": {
                        "condition": {"type": "TEXT_EQ", "values": [{"userEnteredValue": "RPR"}]},
                        "format": {
                            "backgroundColor": {"red": 0.98, "green": 0.85, "blue": 0.85},
                            "textFormat": {"foregroundColor": {"red": 0.75, "green": 0.10, "blue": 0.10}, "bold": True}
                        }
                    }
                },
                "index": 2
            }
        },
        # Anchos de Columna Sheet 1
        {"updateDimensionProperties": {"range": {"sheetId": 1, "dimension": "COLUMNS", "startIndex": 0, "endIndex": 1}, "properties": {"pixelSize": 50}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 1, "dimension": "COLUMNS", "startIndex": 1, "endIndex": 2}, "properties": {"pixelSize": 180}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 1, "dimension": "COLUMNS", "startIndex": 2, "endIndex": 3}, "properties": {"pixelSize": 280}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 1, "dimension": "COLUMNS", "startIndex": 3, "endIndex": 4}, "properties": {"pixelSize": 360}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 1, "dimension": "COLUMNS", "startIndex": 4, "endIndex": 5}, "properties": {"pixelSize": 100}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 1, "dimension": "COLUMNS", "startIndex": 5, "endIndex": 6}, "properties": {"pixelSize": 220}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 1, "dimension": "COLUMNS", "startIndex": 6, "endIndex": 7}, "properties": {"pixelSize": 240}, "fields": "pixelSize"}},

        # =====================================================================
        # ESTILO SHEET 2: PARÁMETROS DE RED
        # =====================================================================
        {"mergeCells": {"range": {"sheetId": 2, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": 6}, "mergeType": "MERGE_ALL"}},
        {"mergeCells": {"range": {"sheetId": 2, "startRowIndex": 1, "endRowIndex": 2, "startColumnIndex": 0, "endColumnIndex": 6}, "mergeType": "MERGE_ALL"}},
        {
            "repeatCell": {
                "range": {"sheetId": 2, "startRowIndex": 0, "endRowIndex": 2, "startColumnIndex": 0, "endColumnIndex": 6},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.07, "green": 0.18, "blue": 0.35},
                        "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}, "bold": True, "fontSize": 11},
                        "horizontalAlignment": "CENTER"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)"
            }
        },
        # Header Row 4 Sheet 2
        {
            "repeatCell": {
                "range": {"sheetId": 2, "startRowIndex": 3, "endRowIndex": 4, "startColumnIndex": 0, "endColumnIndex": 6},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.10, "green": 0.32, "blue": 0.58},
                        "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}, "bold": True, "fontSize": 10},
                        "horizontalAlignment": "CENTER"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)"
            }
        },
        # Anchos de Columna Sheet 2
        {"updateDimensionProperties": {"range": {"sheetId": 2, "dimension": "COLUMNS", "startIndex": 0, "endIndex": 1}, "properties": {"pixelSize": 250}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 2, "dimension": "COLUMNS", "startIndex": 1, "endIndex": 2}, "properties": {"pixelSize": 200}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 2, "dimension": "COLUMNS", "startIndex": 2, "endIndex": 3}, "properties": {"pixelSize": 240}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 2, "dimension": "COLUMNS", "startIndex": 3, "endIndex": 4}, "properties": {"pixelSize": 220}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 2, "dimension": "COLUMNS", "startIndex": 4, "endIndex": 5}, "properties": {"pixelSize": 180}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 2, "dimension": "COLUMNS", "startIndex": 5, "endIndex": 6}, "properties": {"pixelSize": 180}, "fields": "pixelSize"}}
    ]

    service.spreadsheets().batchUpdate(
        spreadsheetId=sheet_id,
        body={"requests": requests}
    ).execute()

    print("Formatting, dropdowns and styling applied successfully!")
    print(f"READY_URL: {sheet_url}")

if __name__ == "__main__":
    main()
