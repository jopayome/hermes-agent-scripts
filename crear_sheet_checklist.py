#!/usr/bin/env python3
import sys
import json
from pathlib import Path

# Add google workspace scripts directory to sys.path
gw_dir = Path("/root/.hermes/skills/productivity/google-workspace/scripts")
sys.path.insert(0, str(gw_dir))

from google_api import build_service

def main():
    service = build_service("sheets", "v4")
    drive_service = build_service("drive", "v3")

    # 1. Create Spreadsheet
    spreadsheet_body = {
        "properties": {
            "title": "Checklist Técnico - Recibo a Satisfacción Intersección Semaforizada Nueva",
            "locale": "es_CO",
            "timeZone": "America/Bogota"
        },
        "sheets": [
            {
                "properties": {
                    "sheetId": 0,
                    "title": "Checklist de Inspección",
                    "gridProperties": {
                        "rowCount": 60,
                        "columnCount": 8,
                        "frozenRowCount": 10
                    }
                }
            },
            {
                "properties": {
                    "sheetId": 1,
                    "title": "Registro de Seriales e Insumos",
                    "gridProperties": {
                        "rowCount": 30,
                        "columnCount": 7,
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

    # Set public read/comment or domain permission if needed (or leave for authenticated user)
    # Give view permission so Jimmy can open it directly
    try:
        drive_service.permissions().create(
            fileId=sheet_id,
            body={"role": "reader", "type": "anyone"}
        ).execute()
        print("Set public read permission successfully.")
    except Exception as e:
        print(f"Notice setting permission: {e}")

    # 2. Prepare Data for "Checklist de Inspección"
    header_data = [
        ["ALCALDÍA DE SANTIAGO DE CALI - SECRETARÍA DE MOVILIDAD DISTRITAL", "", "", "", "", "", "", ""],
        ["SUBSECRETARÍA DE MOVILIDAD SOSTENIBLE Y SEGURIDAD VIAL — ÁREA DE SEMAFORIZACIÓN ELECTRÓNICA", "", "", "", "", "", "", ""],
        ["LISTA DE CHEQUEO TÉCNICO PARA EL RECIBO A SATISFACCIÓN DE INTERSECCIÓN SEMAFORIZADA NUEVA", "", "", "", "", "", "", ""],
        ["", "", "", "", "", "", "", ""],
        ["Intersección / Cruce:", "[Ej: Calle 16 con Carrera 105]", "", "ID / Código SCALA:", "[Ej: C16 K105]", "", "Fecha Inspección:", "2026-11-04"],
        ["Contrato N°:", "4152.010.26.1.1668-2026", "", "Contratista / Ejecutor:", "CDAV / ENRUTA - ESU", "", "Hora Inspección:", "09:00 COT"],
        ["Supervisor Técnico:", "Ing. Gustavo Eley Racines Bolaños", "", "Apoyo a Supervisión:", "Ing. Jimmy Ricardo Opayome Alvarado", "", "Cuenta EMCALI:", "[No. de Cuenta]"],
        ["Líder Semaforización:", "Ing. Eduardo José Londoño Rengifo", "", "Residente Contratista:", "[Nombre del Ingeniero]", "", "Estado General:", "=IF(COUNTIF(E11:E48;\"NC\")=0;\"APROBADA\";\"CON OBSERVACIONES\")"],
        ["", "", "", "", "", "", "", ""],
        ["Ítem", "Módulo / Dimensión", "Elemento o Parámetro Verificado", "Criterio Técnico de Aceptación (Norma / Pliego)", "Estado (C / NC / NA)", "Valor / Medición de Campo", "Enlace Evidencia Fotográfica", "Observaciones y Hallazgos Técnicos"]
    ]

    items_data = [
        # MÓDULO 1: OBRA CIVIL Y CANALIZACIONES
        ["1.1", "Obra Civil", "Basamentos de Postes y Ménsulas", "Concreto estructural >= 3000 PSI, sin fisuras; pernos con tuerca, contratuerca y arandelas galvanizadas", "C", "Concreto 3000 PSI / Nivelado", "", "Pernos galvanizados completos"],
        ["1.2", "Obra Civil", "Pedestal del Gabinete", "Base elevada min 10-15 cm sobre andén para evitar anegamiento; sellado perimetral estanco", "C", "+15 cm sobre andén", "", "Sellado con elastómero correcto"],
        ["1.3", "Obra Civil", "Cámaras y Cajas de Inspección", "Cajas con marco metálico, filtro de grava/drenaje y tapa de seguridad reforzada antivandálica", "C", "Filtro 20 cm grava", "", "Tapas aseguradas"],
        ["1.4", "Obra Civil", "Canalizaciones Subterráneas", "Tubería PVC Conduit pesada / RMC; profundidad >= 60 cm en calzada y >= 40 cm en andén; cinta de peligro", "C", "Prof. 65 cm calzada", "", "Cinta señalización colocada"],
        ["1.5", "Obra Civil", "Reposición de Espacio Público", "Acabados de andén y calzada en idénticas o mejores condiciones; rampas de accesibilidad despejadas", "C", "Andén terminado", "", "Sin escombros en espacio público"],

        # MÓDULO 2: ESTRUCTURAS METÁLICAS Y VISIBILIDAD
        ["2.1", "Estructuras", "Postes Rectos y Ménsulas", "Galvanizado en caliente ASTM A123 o pintura poliuretano; verticalidad 90°; caperuza superior pluvial", "C", "Verticalidad 90.0°", "", "Caperuzas selladas"],
        ["2.2", "Estructuras", "Gálibo Libre Vehicular", "Altura libre mínima entre calzada y parte inferior del semáforo en ménsula >= 5.30 m (Manual Mintransporte)", "C", "5.35 m medidos", "", "Cumple gálibo reglamentario"],
        ["2.3", "Estructuras", "Altura de Caras en Poste", "Altura libre entre 2.40 m y 3.00 m en poste vehicular; 2.10 m a 2.40 m en semáforos peatonales", "C", "2.50 m vehicular / 2.20 m peatonal", "", "Conforme a diseño"],
        ["2.4", "Estructuras", "Cono de Visibilidad y Despeje", "Visibilidad continua a distancia de parada >= 80 m; sin obstrucción por ramas de árboles ni postes", "C", "Visibilidad despejada", "", "Poda preventiva ejecutada"],
        ["2.5", "Estructuras", "Placas de Contraste y Viseras", "Placas de contraste negras en ménsulas; viseras túnel orientadas anti-reflejo solar sin luz fantasma", "C", "Placas completas", "", "Tornillería galvanizada"],

        # MÓDULO 3: ELEMENTOS SEMAFÓRICOS Y ÓPTICAS LED
        ["3.1", "Ópticas LED", "Cabezales Semafóricos", "Carcasa de policarbonato UV o aluminio inyectado; grado estanco IP65; empaques de neopreno íntegros", "C", "IP65 comprobado", "", "Cierre hermético correcto"],
        ["3.2", "Ópticas LED", "Módulos Ópticos LED Vehiculares", "Diámetro 300 mm (ménsula) / 200 o 300 mm (poste); Factor de potencia > 0.9; corriente compatible monitor", "C", "FP: 0.94 / 300 mm", "", "Intensidad fotométrica conforme"],
        ["3.3", "Ópticas LED", "Semáforos Peatonales Dinámicos", "Módulo peatonal dinámico (hombre caminando verde / quieto rojo); contador regresivo sincronizado", "C", "Sincronizado", "", "Contador coincide con entreverde"],
        ["3.4", "Ópticas LED", "Pulsadores Accesibles Peatonales", "Pulsador táctil/sonoro para personas con discapacidad visual con audio-guía direccional según norma", "NA", "N/A en este cruce", "", "Intersección con ciclo fijo"],

        # MÓDULO 4: INSTALACIÓN ELÉCTRICA Y SEGURIDAD RETIE
        ["4.1", "Eléctrico RETIE", "Acometida y Punto EMCALI", "Acometida legalizada, medidor o derivación autorizada; breaker termomagnético dimensionado para carga", "C", "Breaker 2x20A bipolar", "", "Acometida legalizada EMCALI"],
        ["4.2", "Eléctrico RETIE", "Sistema de Puesta a Tierra (SPT)", "Varilla Cooperweld 5/8\"x2.4m; conductor aislado verde; Resistencia medida con telurómetro <= 10 Ohm", "C", "6.4 Ohm medidos", "", "Certificado de calibración anexo"],
        ["4.3", "Eléctrico RETIE", "Protección contra Sobretensiones", "Supresor de picos transitorios DPS Tipo 1+2 instalado en cabecera de alimentación de gabinete", "C", "DPS 40kA Tipo 1+2", "", "Cartuchos indicadores en verde"],
        ["4.4", "Eléctrico RETIE", "Alambrado y Código de Colores", "Cable encauchetado multipar de tráfico; sin empalmes en ducto; marquillado con termocogible en borneras", "C", "Código estandarizado", "", "Borneras peinadas y rotuladas"],
        ["4.5", "Eléctrico RETIE", "Sistema UPS y Banco Baterías", "UPS industrial 1 kVA a 1.5 kVA con bypass manual/automático; autonomía real comprobada >= 2 horas", "C", "Autonomía: 3h 15m", "", "Prueba de corte exitosa"],

        # MÓDULO 5: CONTROLADOR Y SEGURIDAD VIAL
        ["5.1", "Controlador", "Gabinete de Control", "Aluminio marino / acero inox; ventilación forzada con termostato y filtro; switch de intrusión/puerta", "C", "Termostato 28°C", "", "Alarma de puerta probada en SCALA"],
        ["5.2", "Controlador", "Controlador y Protocolo Abierto", "Controlador homologado según Decreto 0662/2021; protocolo OCIT implementado; serial registrado", "C", "Protocolo OCIT activo", "", "Serial de fábrica registrado"],
        ["5.3", "Controlador", "Prueba de Conflicto de Seguridad", "Verde-verde conflictivo forzado: paso inmediato a intermitencia o apagado seguro en <= 500 ms", "C", "Despeje en 320 ms", "", "Matriz de conflicto 100% segura"],
        ["5.4", "Controlador", "Planes de Señales Aprobados", "Programación de planes, repartos, entreverdes vehiculares y peatonales autorizados por Movilidad", "C", "Plan P1/P2/P3 cargado", "", "Tiempos validados en campo"],
        ["5.5", "Controlador", "Módulo Regulación Manual Agentes", "Botonera de regulación manual operativa en bolsillo de puerta para Agentes de Tránsito", "C", "Botonera operativa", "", "Pasa a manual sin desfasar ciclo"],

        # MÓDULO 6: TELECOMUNICACIONES E INTEGRACIÓN CENTRAL SCALA
        ["6.1", "SCALA / Telecom", "Enlace de Comunicaciones", "Fibra óptica con ODF o módem celular industrial 4G LTE con señal estable (RSRP >= -95 dBm)", "C", "RSRP: -82 dBm (4G)", "", "Conexión continua sin caídas"],
        ["6.2", "SCALA / Telecom", "Direccionamiento y VLAN Tráfico", "IP fija asignada dentro del pool distrital; gateway y máscara configurados en VLAN de semaforización", "C", "IP: 10.152.X.X", "", "Ping y ruta probados hacia central"],
        ["6.3", "SCALA / Telecom", "Integración Centro de Control", "Cruce aparece en verde en SCALA Sitraffic / RTS; telemetría de fallas en tiempo real activa", "C", "Nodo en Verde (SCALA)", "", "Sincronizado con corredor"],
        ["6.4", "SCALA / Telecom", "Comandos Remotos y Telemetría", "Prueba de cambio de plan remoto, reset controlado y lectura de estados de lámpara desde SCALA", "C", "Comandos OK", "", "Bitácora remota reporta eventos"],

        # MÓDULO 7: SEÑALIZACIÓN HORIZONTAL Y VERTICAL
        ["7.1", "Señalización", "Línea de Parada Vehicular", "Línea de pare termoplástica demarcada a >= 2.00 m antes del cruce peatonal", "C", "2.10 m medidos", "", "Retrorreflexión conforme"],
        ["7.2", "Señalización", "Paso Peatonal (Cebra)", "Cebra peatonal demarcada en todos los accesos habilitados del cruce con pintura antideslizante", "C", "Demarcada completa", "", "Ancho reglamentario 4.0 m"],
        ["7.3", "Señalización", "Señales Verticales", "Señal preventiva semáforo SP-29 y reglamentarias de giro instaladas según diseño vial", "C", "Señales instaladas", "", "Lámina Tipo I retrorreflectiva"],

        # MÓDULO 8: PRUEBA DE FUNCIONAMIENTO CONTINUO Y DOSSIER
        ["8.1", "Dossier / Cierre", "Prueba Continua (Burn-in Test)", "Operación ininterrumpida en vía de mínimo 48 a 72 horas sin fallas ni caídas de comunicación", "C", "72 horas completas", "", "Cero alarmas en el periodo"],
        ["8.2", "Dossier / Cierre", "Planos Récord (As-Built)", "Entrega de planos As-Built georreferenciados en CAD/GIS con ductería real, cajas y unifilares", "C", "Planos DWG y PDF", "", "Firmados por ingeniero residente"],
        ["8.3", "Dossier / Cierre", "Ficha de Inventario y Seriales", "Ficha diligenciada con seriales de tarjetas, UPS, controlador y luminarias para inventario distrital", "C", "Ficha entregada", "", "Cargada a inventario_ssi.db"],
        ["8.4", "Dossier / Cierre", "Certificados de Calibración y RETIE", "Certificados de telurómetro, fotómetro, garantías de fábrica y declaración de cumplimiento RETIE", "C", "Dossier anexo", "", "Aprobado por interventoría/supervisión"]
    ]

    summary_data = [
        ["", "", "", "", "", "", "", ""],
        ["RESUMEN DE CONFORMIDAD", "", "", "", "", "", "", ""],
        ["Total Criterios Evaluados:", "=COUNTA(E11:E48)", "", "Criterios Conformes (C):", "=COUNTIF(E11:E48;\"C\")", "", "% Conformidad:", "=COUNTIF(E11:E48;\"C\")/COUNTA(E11:E48)"],
        ["Criterios No Conformes (NC):", "=COUNTIF(E11:E48;\"NC\")", "", "Criterios No Aplican (NA):", "=COUNTIF(E11:E48;\"NA\")", "", "DICTAMEN FINAL:", "=IF(B52=0;\"RECIBIDA A SATISFACCIÓN\";\"RECIBIDA CONDICIONADA / RECHAZADA\")"],
        ["", "", "", "", "", "", "", ""],
        ["FIRMA DE SUPERVISIÓN:", "____________________________________________", "", "FIRMA CONTRATISTA:", "____________________________________________", "", "", ""],
        ["Nombre:", "Ing. Gustavo Eley Racines Bolaños", "", "Nombre:", "[Ingeniero Residente]", "", "", ""],
        ["Cargo:", "Supervisor Contrato 1668-2026", "", "Cargo:", "Director de Obra / Residente", "", "", ""]
    ]

    all_inspection_rows = header_data + items_data + summary_data

    # Write to Sheet 1
    service.spreadsheets().values().update(
        spreadsheetId=sheet_id,
        range="'Checklist de Inspección'!A1:H60",
        valueInputOption="USER_ENTERED",
        body={"values": all_inspection_rows}
    ).execute()

    # 3. Prepare Data for Sheet 2: "Registro de Seriales e Insumos"
    seriales_header = [
        ["ALCALDÍA DE SANTIAGO DE CALI - SECRETARÍA DE MOVILIDAD", "", "", "", "", "", ""],
        ["REGISTRO TÉCNICO DE SERIALES, MARCAS Y COMPONENTES INSTALADOS EN CAMPO", "", "", "", "", "", ""],
        ["Intersección:", "[Ej: Calle 16 con Carrera 105]", "ID SCALA:", "[C16 K105]", "Fecha:", "2026-11-04", ""],
        ["Ítem", "Componente / Dispositivo", "Marca", "Modelo", "Serial de Fábrica (S/N)", "Ubicación en Gabinete / Poste", "Estado Funcional"]
    ]

    seriales_items = [
        ["1", "Controlador Semafórico Principal", "Yunex / Siemens / Cross", "RS4S / SX / Actros", "S/N-CTRL-849201", "Gabinete Principal - Rack Central", "Operativo 100%"],
        ["2", "Tarjeta CPU / Procesador de Tráfico", "Yunex / Cross", "CPU-V4.2", "S/N-CPU-993812", "Slot 1 Gabinete", "Operativo 100%"],
        ["3", "Tarjeta Monitor de Conflicto (CMU)", "Eberle / Siemens", "CMU-2100", "S/N-CMU-448102", "Slot 2 Gabinete", "Operativo 100%"],
        ["4", "Módulo de Potencia / Salidas Triac", "Cross / Solutraffic", "TRIAC-16CH", "S/N-PWR-102938", "Slot 3 Gabinete", "Operativo 100%"],
        ["5", "Unidad UPS de Respaldo", "APC / Alpha / Eaton", "Smart-UPS RT 1500VA", "S/N-UPS-774021", "Base Gabinete", "Operativo 100%"],
        ["6", "Banco de Baterías de Ciclo Profundo", "Vision / Ritar", "12V 100Ah AGM (x4)", "BAT-LOTE-202610", "Bandeja Inferior Gabinete", "Operativo 100%"],
        ["7", "Switch Industrial Ethernet", "Advantech / Moxa", "EKI-7710G", "S/N-SW-339102", "Riel DIN Superior", "Operativo 100%"],
        ["8", "Módem Celular Industrial 4G", "Teltonika / Robustel", "RUT240 / R2000", "S/N-MOD-882193", "Riel DIN Superior", "Operativo 100%"],
        ["9", "Supresor de Sobretensiones (DPS)", "Phoenix Contact / Dehn", "VAL-MS 230/3+1", "DPS-2026-X11", "Bornera de Entrada AC", "Operativo 100%"],
        ["10", "Cámara de Detección / Sensor FLIR", "FLIR TrafiSense", "Dual VSF-60", "S/N-FLIR-092182", "Brazo Ménsula Norte", "Operativo 100%"],
        ["11", "Módulo Óptico LED Rojo Vehicular (x8)", "Dialight / GE Current", "LED-300-R-120V", "LOTE-2026-RED", "Cabezales Vehiculares", "Operativo 100%"],
        ["12", "Módulo Óptico LED Amarillo Vehicular (x8)", "Dialight / GE Current", "LED-300-A-120V", "LOTE-2026-YEL", "Cabezales Vehiculares", "Operativo 100%"],
        ["13", "Módulo Óptico LED Verde Vehicular (x8)", "Dialight / GE Current", "LED-300-V-120V", "LOTE-2026-GRN", "Cabezales Vehiculares", "Operativo 100%"],
        ["14", "Semáforo Peatonal Dinámico LED (x4)", "Solutraffic / Yunex", "PEAT-200-DIN", "LOTE-2026-PED", "Postes Peatonales", "Operativo 100%"],
        ["15", "Contador Regresivo Peatonal (x4)", "Solutraffic", "COUNT-200-NUM", "LOTE-2026-CNT", "Postes Peatonales", "Operativo 100%"]
    ]

    all_seriales_rows = seriales_header + seriales_items

    service.spreadsheets().values().update(
        spreadsheetId=sheet_id,
        range="'Registro de Seriales e Insumos'!A1:G25",
        valueInputOption="USER_ENTERED",
        body={"values": all_seriales_rows}
    ).execute()

    # 4. Apply Visual Formatting and Styling (Colors, Borders, Merges, Auto-Resize)
    requests = [
        # Merge Header in Sheet 1
        {"mergeCells": {"range": {"sheetId": 0, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": 8}, "mergeType": "MERGE_ALL"}},
        {"mergeCells": {"range": {"sheetId": 0, "startRowIndex": 1, "endRowIndex": 2, "startColumnIndex": 0, "endColumnIndex": 8}, "mergeType": "MERGE_ALL"}},
        {"mergeCells": {"range": {"sheetId": 0, "startRowIndex": 2, "endRowIndex": 3, "startColumnIndex": 0, "endColumnIndex": 8}, "mergeType": "MERGE_ALL"}},
        
        # Style Title 1
        {
            "repeatCell": {
                "range": {"sheetId": 0, "startRowIndex": 0, "endRowIndex": 3, "startColumnIndex": 0, "endColumnIndex": 8},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.08, "green": 0.22, "blue": 0.38},
                        "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}, "bold": True, "fontSize": 11},
                        "horizontalAlignment": "CENTER"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)"
            }
        },
        # Metadata area in Sheet 1 (Rows 5-8)
        {
            "repeatCell": {
                "range": {"sheetId": 0, "startRowIndex": 4, "endRowIndex": 8, "startColumnIndex": 0, "endColumnIndex": 8},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.94, "green": 0.96, "blue": 0.98},
                        "textFormat": {"fontSize": 10}
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat)"
            }
        },
        # Column Headers (Row 10)
        {
            "repeatCell": {
                "range": {"sheetId": 0, "startRowIndex": 9, "endRowIndex": 10, "startColumnIndex": 0, "endColumnIndex": 8},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.12, "green": 0.35, "blue": 0.60},
                        "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}, "bold": True, "fontSize": 10},
                        "horizontalAlignment": "CENTER",
                        "wrapStrategy": "WRAP"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment,wrapStrategy)"
            }
        },
        # Summary Header (Row 50)
        {
            "mergeCells": {"range": {"sheetId": 0, "startRowIndex": 49, "endRowIndex": 50, "startColumnIndex": 0, "endColumnIndex": 8}, "mergeType": "MERGE_ALL"}
        },
        {
            "repeatCell": {
                "range": {"sheetId": 0, "startRowIndex": 49, "endRowIndex": 50, "startColumnIndex": 0, "endColumnIndex": 8},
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
        # Conditional Formatting: Green for "C"
        {
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{"sheetId": 0, "startRowIndex": 10, "endRowIndex": 48, "startColumnIndex": 4, "endColumnIndex": 5}],
                    "booleanRule": {
                        "condition": {"type": "TEXT_EQ", "values": [{"userEnteredValue": "C"}]},
                        "format": {
                            "backgroundColor": {"red": 0.85, "green": 0.95, "blue": 0.85},
                            "textFormat": {"foregroundColor": {"red": 0.05, "green": 0.50, "blue": 0.15}, "bold": True}
                        }
                    }
                },
                "index": 0
            }
        },
        # Conditional Formatting: Red for "NC"
        {
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{"sheetId": 0, "startRowIndex": 10, "endRowIndex": 48, "startColumnIndex": 4, "endColumnIndex": 5}],
                    "booleanRule": {
                        "condition": {"type": "TEXT_EQ", "values": [{"userEnteredValue": "NC"}]},
                        "format": {
                            "backgroundColor": {"red": 0.98, "green": 0.85, "blue": 0.85},
                            "textFormat": {"foregroundColor": {"red": 0.75, "green": 0.10, "blue": 0.10}, "bold": True}
                        }
                    }
                },
                "index": 1
            }
        },
        # Conditional Formatting: Gray for "NA"
        {
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{"sheetId": 0, "startRowIndex": 10, "endRowIndex": 48, "startColumnIndex": 4, "endColumnIndex": 5}],
                    "booleanRule": {
                        "condition": {"type": "TEXT_EQ", "values": [{"userEnteredValue": "NA"}]},
                        "format": {
                            "backgroundColor": {"red": 0.90, "green": 0.90, "blue": 0.90},
                            "textFormat": {"foregroundColor": {"red": 0.40, "green": 0.40, "blue": 0.40}, "bold": True}
                        }
                    }
                },
                "index": 2
            }
        },
        # Set Column Widths for Sheet 1
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 0, "endIndex": 1}, "properties": {"pixelSize": 50}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 1, "endIndex": 2}, "properties": {"pixelSize": 120}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 2, "endIndex": 3}, "properties": {"pixelSize": 220}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 3, "endIndex": 4}, "properties": {"pixelSize": 380}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 4, "endIndex": 5}, "properties": {"pixelSize": 90}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 5, "endIndex": 6}, "properties": {"pixelSize": 160}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 6, "endIndex": 7}, "properties": {"pixelSize": 180}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 0, "dimension": "COLUMNS", "startIndex": 7, "endIndex": 8}, "properties": {"pixelSize": 250}, "fields": "pixelSize"}},

        # Sheet 2 Styling: Header
        {"mergeCells": {"range": {"sheetId": 1, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": 7}, "mergeType": "MERGE_ALL"}},
        {"mergeCells": {"range": {"sheetId": 1, "startRowIndex": 1, "endRowIndex": 2, "startColumnIndex": 0, "endColumnIndex": 7}, "mergeType": "MERGE_ALL"}},
        {
            "repeatCell": {
                "range": {"sheetId": 1, "startRowIndex": 0, "endRowIndex": 2, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.08, "green": 0.22, "blue": 0.38},
                        "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}, "bold": True, "fontSize": 11},
                        "horizontalAlignment": "CENTER"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)"
            }
        },
        # Sheet 2 Column Headers (Row 4)
        {
            "repeatCell": {
                "range": {"sheetId": 1, "startRowIndex": 3, "endRowIndex": 4, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.12, "green": 0.35, "blue": 0.60},
                        "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}, "bold": True, "fontSize": 10},
                        "horizontalAlignment": "CENTER"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)"
            }
        },
        # Sheet 2 Column Widths
        {"updateDimensionProperties": {"range": {"sheetId": 1, "dimension": "COLUMNS", "startIndex": 0, "endIndex": 1}, "properties": {"pixelSize": 50}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 1, "dimension": "COLUMNS", "startIndex": 1, "endIndex": 2}, "properties": {"pixelSize": 260}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 1, "dimension": "COLUMNS", "startIndex": 2, "endIndex": 3}, "properties": {"pixelSize": 160}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 1, "dimension": "COLUMNS", "startIndex": 3, "endIndex": 4}, "properties": {"pixelSize": 180}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 1, "dimension": "COLUMNS", "startIndex": 4, "endIndex": 5}, "properties": {"pixelSize": 180}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 1, "dimension": "COLUMNS", "startIndex": 5, "endIndex": 6}, "properties": {"pixelSize": 200}, "fields": "pixelSize"}},
        {"updateDimensionProperties": {"range": {"sheetId": 1, "dimension": "COLUMNS", "startIndex": 6, "endIndex": 7}, "properties": {"pixelSize": 140}, "fields": "pixelSize"}}
    ]

    service.spreadsheets().batchUpdate(
        spreadsheetId=sheet_id,
        body={"requests": requests}
    ).execute()

    print("Formatting applied successfully!")
    print(f"READY_URL: {sheet_url}")

if __name__ == "__main__":
    main()
