import os
import sys
import requests
from datetime import datetime
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Agregar directorio al path para cargar credenciales
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from google_tools import get_google_credentials

def send_telegram_notification(message):
    """Envía una notificación a Telegram usando el comando send de Hermes."""
    import subprocess
    try:
        hermes_bin = "/usr/local/lib/hermes-agent/venv/bin/hermes"
        subprocess.run([hermes_bin, "send", "--to", "telegram", message], check=True, capture_output=True)
        print("Notificación enviada a Telegram.")
    except Exception as e:
        print(f"Error enviando notificación a Telegram: {e}")


SPREADSHEET_ID = '1BQhVwyZaA2b-6ovgP7d_zOjS5JlrbUY0LJv-gxUkSas'
TAB_PREREGISTRO = 'Preregistro Denuncias'
TAB_REGISTRO = 'Registro Denuncia'

def format_time_12h(time_str):
    """Convierte HH:MM:SS a formato de 12 horas con a.m./p.m."""
    try:
        t = datetime.strptime(time_str, "%H:%M:%S")
        return t.strftime("%I:%M:%S %p").lower().replace("am", "a.m.").replace("pm", "p.m.")
    except:
        return time_str

def estimate_cost(causa_completa):
    """Estima el costo aproximado en pesos colombianos según la causa."""
    causa = causa_completa.upper()
    if 'CONTROLADOR' in causa:
        return "$120.000.000"
    elif 'CAMARA' in causa or 'CÁMARA' in causa:
        return "$1.800.000"
    elif 'CABLE' in causa:
        return "$3.000.000"
    elif 'BATERIA' in causa or 'UPS' in causa:
        return "$3.000.000"
    else:
        return ""

def main():
    # 1. Obtener datos de vandalismo del mes actual desde la API de Cali
    api_url = "https://moviliadcaliits.com.co/dashboard_general/public/api/api_dashboard_intervenciones.php?periodo=mes"
    print(f"Consultando API de Movilidad de Cali: {api_url}...")
    try:
        response = requests.get(api_url, timeout=15)
        data = response.json()
        if not data.get('ok'):
            print("Error: La respuesta de la API de Cali no es válida.")
            sys.exit(1)
        
        vandalismos = data.get('vandalismo', {}).get('detalles', [])
        print(f"Se encontraron {len(vandalismos)} casos de vandalismo este mes en la API.")
    except Exception as e:
        print(f"Error al consultar la API de Cali: {e}")
        send_telegram_notification(f"⚠️ *ERROR - Reporte de Vandalismo (Cali)*\nOcurrió un error al consultar la API de Cali: {e}")
        sys.exit(1)

    if not vandalismos:
        print("No hay datos que procesar.")
        sys.exit(0)

    # 2. Conectarse a la API de Google Sheets
    try:
        creds = get_google_credentials()
        service = build('sheets', 'v4', credentials=creds)
        
        # Obtener información de las pestañas
        meta = service.spreadsheets().get(spreadsheetId=SPREADSHEET_ID).execute()
        sheet_titles = [sheet.get('properties', {}).get('title') for sheet in meta.get('sheets', [])]
        
        # 3. Crear la pestaña 'Preregistro Denuncias' si no existe
        if TAB_PREREGISTRO not in sheet_titles:
            print(f"Creando la pestaña '{TAB_PREREGISTRO}'...")
            add_sheet_request = {
                'requests': [{
                    'addSheet': {
                        'properties': {
                            'title': TAB_PREREGISTRO
                        }
                    }
                }]
            }
            service.spreadsheets().batchUpdate(spreadsheetId=SPREADSHEET_ID, body=add_sheet_request).execute()
            
            # Escribir los encabezados en la nueva pestaña
            headers = [["n", "FECHA", "HORA", "TECNICO", "HALLAZGO", "QR", "UBICACION", "UBICACIÓN DE CAMARAS", "COSTO", "FECHA DENUNCIA", "RESPUESTA (DIAS)", "NUMERO DE DOCUMENTO"]]
            service.spreadsheets().values().update(
                spreadsheetId=SPREADSHEET_ID,
                range=f"'{TAB_PREREGISTRO}'!A1:L1",
                valueInputOption='USER_ENTERED',
                body={'values': headers}
            ).execute()
            print("Encabezados creados correctamente.")

        # 4. Obtener los QRs (Tickets) ya registrados para evitar duplicados
        # Buscamos en 'Registro Denuncia' (columna F) y en 'Preregistro Denuncias' (columna F)
        existing_qrs = set()
        
        for tab_name in [TAB_REGISTRO, TAB_PREREGISTRO]:
            if tab_name in sheet_titles:
                try:
                    result = service.spreadsheets().values().get(
                        spreadsheetId=SPREADSHEET_ID,
                        range=f"'{tab_name}'!F2:F500"
                    ).execute()
                    rows = result.get('values', [])
                    for row in rows:
                        if row:
                            # Limpiar espacios y separar por saltos de línea por si hay múltiples QRs en una celda
                            for qr in row[0].strip().split('\n'):
                                existing_qrs.add(qr.strip())
                except Exception as e:
                    print(f"Nota: No se pudieron leer QRs de la pestaña '{tab_name}': {e}")
        
        print(f"Cantidad de QRs ya registrados/pre-registrados en Sheets: {len(existing_qrs)}")

        # 5. Filtrar e identificar casos nuevos en la API
        new_rows = []
        # Recorremos la lista al revés (del más antiguo al más reciente) para que se inserten en orden cronológico
        for item in reversed(vandalismos):
            ticket_id = item.get('ticket_id', '').strip()
            
            # Si el ticket ya está registrado, lo saltamos
            if ticket_id in existing_qrs:
                continue
                
            # Procesar Fecha y Hora
            fecha_inicio_raw = item.get('fecha_inicio', '')
            fecha_str = ""
            hora_str = ""
            if fecha_inicio_raw:
                try:
                    dt = datetime.strptime(fecha_inicio_raw.split('.')[0], "%Y-%m-%d %H:%M:%S")
                    fecha_str = dt.strftime("%Y-%m-%d")
                    hora_str = format_time_12h(dt.strftime("%H:%M:%S"))
                except:
                    fecha_str = fecha_inicio_raw
            
            # Formatear el campo HALLAZGO concatenando Causa y Observaciones
            causa_completa = item.get('causa_completa', 'VANDALISMO')
            observaciones = item.get('observaciones_tecnicas', '').replace('\r', '').replace('\n', ' ')
            cuadrilla = item.get('cuadrilla', '')
            tecnicos = item.get('tecnicos', '')
            
            hallazgo = f"{item.get('direccion', '')} | {observaciones} | {cuadrilla} | {tecnicos}"
            
            costo = estimate_cost(causa_completa)
            
            # Formato fila: [n, FECHA, HORA, TECNICO, HALLAZGO, QR, UBICACION, UBICACIÓN DE CAMARAS, COSTO, FECHA DENUNCIA, RESPUESTA, NUMERO DE DOCUMENTO]
            row = [
                "",                     # n (vacio para llenado manual)
                fecha_str,              # FECHA
                hora_str,               # HORA
                item.get('tecnicos', 'Tecnicos Correspondientes'), # TECNICO
                hallazgo,               # HALLAZGO
                ticket_id,              # QR
                item.get('direccion', ''), # UBICACION
                "",                     # UBICACIÓN DE CAMARAS (vacío)
                costo,                  # COSTO estimado
                "",                     # FECHA DENUNCIA (para llenar manual)
                "",                     # RESPUESTA (DIAS) (fórmula o manual)
                ""                      # NUMERO DE DOCUMENTO (SPOA - para llenar manual)
            ]
            new_rows.append(row)
            # Agregar a QRs procesados por si hay duplicados en la misma corrida
            existing_qrs.add(ticket_id)

        # 6. Escribir los registros nuevos en 'Preregistro Denuncias'
        if new_rows:
            print(f"Escribiendo {len(new_rows)} nuevos registros en '{TAB_PREREGISTRO}'...")
            service.spreadsheets().values().append(
                spreadsheetId=SPREADSHEET_ID,
                range=f"'{TAB_PREREGISTRO}'!A:L",
                valueInputOption='USER_ENTERED',
                insertDataOption='INSERT_ROWS',
                body={'values': new_rows}
            ).execute()
            print("¡Pre-registro actualizado con éxito en Google Sheets!")
            send_telegram_notification(f"""🔔 *Reporte de Vandalismo (Cali)*
Pre-registro actualizado con éxito en Google Sheets.
Se añadieron *{len(new_rows)}* casos nuevos de vandalismo este mes.""")
        else:
            print("No se encontraron casos nuevos de vandalismo para pre-registrar.")
            send_telegram_notification("""🔔 *Reporte de Vandalismo (Cali)*
Ejecutado correctamente. No se encontraron nuevos casos de vandalismo para pre-registrar.""")

    except HttpError as err:
        print(f"Error de Google Sheets API: {err}")
        send_telegram_notification(f"⚠️ *ERROR - Reporte de Vandalismo (Cali)*\nOcurrió un error con la API de Google Sheets: {err}")
        sys.exit(1)
    except Exception as e:
        print(f"Error general: {e}")
        send_telegram_notification(f"⚠️ *ERROR - Reporte de Vandalismo (Cali)*\nOcurrió un error general: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
