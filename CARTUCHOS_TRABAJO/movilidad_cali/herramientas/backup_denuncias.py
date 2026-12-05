import os
import sys
from datetime import datetime
from googleapiclient.discovery import build

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from google_tools import get_google_credentials

SOURCE_FILE_ID = '1BQhVwyZaA2b-6ovgP7d_zOjS5JlrbUY0LJv-gxUkSas'
DEST_FOLDER_ID = '11nt6-eNXufUPXPCp6XaJAQxeKydhZan_'

def send_telegram_notification(message):
    """Envía una notificación a Telegram usando el comando send de Hermes."""
    import subprocess
    try:
        hermes_bin = "/usr/local/lib/hermes-agent/venv/bin/hermes"
        subprocess.run([hermes_bin, "send", "--to", "telegram", message], check=True, capture_output=True)
        print("Notificación enviada a Telegram.")
    except Exception as e:
        print(f"Error enviando notificación a Telegram: {e}")

def main():
    print("Iniciando copia de seguridad del archivo compartido...")
    try:
        creds = get_google_credentials()
        drive_service = build('drive', 'v3', credentials=creds)

        # 1. Buscar copias previas con el mismo nombre en la carpeta de destino
        query = f"'{DEST_FOLDER_ID}' in parents and name = 'Plantilla denuncias 2026' and trashed = false"
        results = drive_service.files().list(q=query, fields="files(id, name)").execute()
        files = results.get('files', [])
        
        for f in files:
            print(f"Borrando copia anterior de Drive (ID: {f['id']})...")
            drive_service.files().delete(fileId=f['id']).execute()

        # 2. Hacer la copia nueva
        copy_metadata = {
            'name': 'Plantilla denuncias 2026',
            'parents': [DEST_FOLDER_ID]
        }
        copied_file = drive_service.files().copy(
            fileId=SOURCE_FILE_ID,
            body=copy_metadata
        ).execute()
        
        new_id = copied_file.get('id')
        print(f"Copia creada con éxito. Nuevo ID: {new_id}""")
        
        # Enviar notificación de éxito
        send_telegram_notification(f"""📂 *Copia de Seguridad (Movilidad)*
La copia diaria de 'Plantilla denuncias 2026' se ha creado con éxito en la carpeta 'Movilidad'.
Nuevo ID: {new_id}""")

    except Exception as e:
        error_msg = f"Error al copiar el archivo: {e}"
        print(error_msg)
        send_telegram_notification(f"""⚠️ *ERROR - Copia de Seguridad (Movilidad)*
{error_msg}""")
        sys.exit(1)

if __name__ == '__main__':
    main()
