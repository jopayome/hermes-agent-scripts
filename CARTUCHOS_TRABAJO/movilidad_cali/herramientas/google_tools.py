import os
import sys
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Alcances (Scopes) de acceso requeridos para interactuar con Google Workspace
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/documents',
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/calendar',
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/tasks',
    'https://www.googleapis.com/auth/contacts.readonly'
]

# Usar las rutas oficiales de Hermes en la VPS con fallback local para pruebas
TOKEN_PATH = '/root/.hermes/google_token.json' if os.path.exists('/root/.hermes') else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'token.json')
CREDENTIALS_PATH = '/root/.hermes/google_client_secret.json' if os.path.exists('/root/.hermes') else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'credentials.json')

def get_google_credentials():
    """Autentica al usuario y retorna las credenciales de Google API."""
    creds = None
    # El archivo token.json almacena los tokens de acceso y actualización del usuario
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH)
        
    # Si no hay credenciales válidas disponibles, pedir al usuario que inicie sesión.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                with open(TOKEN_PATH, 'w') as token:
                    token.write(creds.to_json())
            except Exception as e:
                raise RuntimeError(
                    f"CRITICAL AUTH ERROR: El refresh_token de Google Workspace falló: {e}. "
                    "Requiere re-autenticación asistida. NO reintentar en bucle."
                )
        else:
            raise RuntimeError(
                f"CRITICAL AUTH ERROR: No hay credenciales válidas en {TOKEN_PATH}. "
                "Ejecute 'python3 /root/.hermes/skills/productivity/google-workspace/scripts/setup.py --auth-url' "
                "para obtener un nuevo enlace. NO intentar abrir servidor local ni reintentar en bucle."
            )
            
    return creds

# --- HERRAMIENTA 1: GOOGLE SHEETS ---
def read_sheets(spreadsheet_id, range_name):
    """Lee datos de un Google Sheet."""
    try:
        creds = get_google_credentials()
        service = build('sheets', 'v4', credentials=creds)
        sheet = service.spreadsheets()
        result = sheet.values().get(spreadsheetId=spreadsheet_id, range=range_name).execute()
        rows = result.get('values', [])
        return rows
    except HttpError as err:
        return f"Error leyendo Google Sheets: {err}"

def write_sheets(spreadsheet_id, range_name, values):
    """Escribe o añade filas en un Google Sheet."""
    try:
        creds = get_google_credentials()
        service = build('sheets', 'v4', credentials=creds)
        body = {'values': values}
        result = service.spreadsheets().values().append(
            spreadsheetId=spreadsheet_id,
            range=range_name,
            valueInputOption='USER_ENTERED',
            body=body
        ).execute()
        return f"Éxito: Se modificaron {result.get('updates').get('updatedCells')} celdas."
    except HttpError as err:
        return f"Error escribiendo en Google Sheets: {err}"

# --- HERRAMIENTA 2: GOOGLE DOCS ---
def create_docs(title, content):
    """Crea un Google Doc con texto."""
    try:
        creds = get_google_credentials()
        service = build('docs', 'v1', credentials=creds)
        # Crear documento vacío
        doc = service.documents().create(body={'title': title}).execute()
        doc_id = doc.get('documentId')
        
        # Insertar contenido
        requests = [{
            'insertText': {
                'location': {'index': 1},
                'text': content
            }
        }]
        service.documents().batchUpdate(documentId=doc_id, body={'requests': requests}).execute()
        return f"Éxito: Documento '{title}' creado con ID: {doc_id}"
    except HttpError as err:
        return f"Error creando Google Doc: {err}"

# --- HERRAMIENTA 3: GMAIL ---
def send_gmail(to, subject, body):
    """Envía un correo electrónico usando Gmail."""
    import base64
    from email.message import EmailMessage
    try:
        creds = get_google_credentials()
        service = build('gmail', 'v1', credentials=creds)
        
        message = EmailMessage()
        message.set_content(body)
        message['To'] = to
        message['From'] = 'me'
        message['Subject'] = subject
        
        # Codificar el mensaje en base64 para la API de Gmail
        encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        create_message = {'raw': encoded_message}
        
        send_result = service.users().messages().send(userId="me", body=create_message).execute()
        return f"Éxito: Correo enviado. Message ID: {send_result.get('id')}"
    except HttpError as err:
        return f"Error enviando correo: {err}"

def list_gmail(max_results=5):
    """Muestra los últimos correos recibidos en la bandeja de entrada."""
    try:
        creds = get_google_credentials()
        service = build('gmail', 'v1', credentials=creds)
        results = service.users().messages().list(userId='me', maxResults=max_results, labelIds=['INBOX']).execute()
        messages = results.get('messages', [])
        
        if not messages:
            return "No se encontraron correos nuevos."
            
        email_list = []
        for msg in messages:
            msg_data = service.users().messages().get(userId='me', id=msg['id'], format='metadata', metadataHeaders=['From', 'Subject']).execute()
            headers = msg_data.get('payload', {}).get('headers', [])
            subject = "Sin Asunto"
            sender = "Desconocido"
            for header in headers:
                if header['name'] == 'Subject':
                    subject = header['value']
                if header['name'] == 'From':
                    sender = header['value']
            email_list.append(f"- De: {sender} | Asunto: {subject}")
        return "\n".join(email_list)
    except HttpError as err:
        return f"Error listando Gmail: {err}"

# --- HERRAMIENTA 4: GOOGLE CALENDAR ---
def list_calendar_events(max_results=10):
    """Muestra los próximos eventos del calendario."""
    from datetime import datetime
    try:
        creds = get_google_credentials()
        service = build('calendar', 'v3', credentials=creds)
        
        now = datetime.utcnow().isoformat() + 'Z'  # 'Z' indica formato UTC
        events_result = service.events().list(
            calendarId='primary', timeMin=now,
            maxResults=max_results, singleEvents=True,
            orderBy='startTime'
        ).execute()
        events = events_result.get('items', [])
        
        if not events:
            return "No se encontraron próximos eventos."
            
        formatted_events = []
        for event in events:
            start = event['start'].get('dateTime', event['start'].get('date'))
            formatted_events.append(f"- {start}: {event.get('summary')}")
        return "\n".join(formatted_events)
    except HttpError as err:
        return f"Error consultando calendario: {err}"

# --- HERRAMIENTA 5: GOOGLE DRIVE ---
def list_drive(max_results=5):
    """Muestra los primeros archivos en Google Drive."""
    try:
        creds = get_google_credentials()
        service = build('drive', 'v3', credentials=creds)
        results = service.files().list(
            pageSize=max_results, fields="nextPageToken, files(id, name)"
        ).execute()
        items = results.get('files', [])
        
        if not items:
            return "No se encontraron archivos en Google Drive."
            
        file_list = []
        for item in items:
            file_list.append(f"- {item['name']} (ID: {item['id']})")
        return "\n".join(file_list)
    except HttpError as err:
        return f"Error listando Google Drive: {err}"

# --- NUEVAS HERRAMIENTAS AVANZADAS ---

def search_gmail(query, max_results=5):
    """Busca correos en Gmail usando filtros de búsqueda."""
    try:
        creds = get_google_credentials()
        service = build('gmail', 'v1', credentials=creds)
        results = service.users().messages().list(userId='me', q=query, maxResults=max_results).execute()
        messages = results.get('messages', [])
        
        if not messages:
            return f"No se encontraron correos con la búsqueda: '{query}'."
            
        email_list = []
        for msg in messages:
            msg_data = service.users().messages().get(userId='me', id=msg['id']).execute()
            headers = msg_data.get('payload', {}).get('headers', [])
            subject = "Sin Asunto"
            sender = "Desconocido"
            for header in headers:
                if header['name'] == 'Subject':
                    subject = header['value']
                if header['name'] == 'From':
                    sender = header['value']
            snippet = msg_data.get('snippet', '')
            email_list.append(f"- De: {sender}\n  Asunto: {subject}\n  Resumen: {snippet}\n")
        return "\n".join(email_list)
    except HttpError as err:
        return f"Error buscando en Gmail: {err}"

def create_calendar_event(summary, start_time, end_time, description=""):
    """Crea un evento en Google Calendar."""
    try:
        creds = get_google_credentials()
        service = build('calendar', 'v3', credentials=creds)
        event = {
            'summary': summary,
            'description': description,
            'start': {
                'dateTime': start_time,
                'timeZone': 'UTC',
            },
            'end': {
                'dateTime': end_time,
                'timeZone': 'UTC',
            }
        }
        event_result = service.events().insert(calendarId='primary', body=event).execute()
        return f"Éxito: Evento creado. Enlace: {event_result.get('htmlLink')}"
    except HttpError as err:
        return f"Error creando evento en Calendar: {err}"

# Interfaz CLI para que Hermes ejecute comandos específicos fácilmente
if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description="Google Workspace Tools para Hermes Agent")
    parser.add_argument('--gmail', type=int, help="Muestra los últimos N asuntos de Gmail")
    parser.add_argument('--drive', type=int, help="Lista los primeros N archivos de Google Drive")
    parser.add_argument('--calendar', type=int, help="Muestra los eventos de calendario de los próximos N días")
    
    # Nuevos argumentos de entrada
    parser.add_argument('--search-gmail', type=str, help="Busca correos en Gmail por filtros")
    parser.add_argument('--create-doc', type=str, help="Título del nuevo Google Doc")
    parser.add_argument('--doc-content', type=str, help="Contenido del nuevo Google Doc")
    parser.add_argument('--doc-content-file', type=str, help="Ruta de un archivo de texto con el contenido del Google Doc")
    parser.add_argument('--create-event', type=str, help="Título/Summary del evento a agendar")
    parser.add_argument('--event-start', type=str, help="Fecha inicio del evento ISO: YYYY-MM-DDTHH:MM:SS")
    parser.add_argument('--event-end', type=str, help="Fecha fin del evento ISO: YYYY-MM-DDTHH:MM:SS")
    parser.add_argument('--event-desc', type=str, default="", help="Descripción del evento")

    args = parser.parse_args()
    
    # Si se pasan argumentos, ejecutar solo lo solicitado
    if args.gmail is not None:
        print(list_gmail(args.gmail))
    elif args.drive is not None:
        print(list_drive(args.drive))
    elif args.calendar is not None:
        print(list_calendar_events(args.calendar))
    elif args.search_gmail is not None:
        print(search_gmail(args.search_gmail))
    elif args.create_doc is not None:
        content = ""
        if args.doc_content_file:
            try:
                import sys
                with open(args.doc_content_file, 'r', encoding='utf-8') as f:
                    content = f.read()
            except Exception as e:
                print(f"Error leyendo archivo de contenido: {e}")
                sys.exit(1)
        elif args.doc_content:
            content = args.doc_content
        else:
            content = "Documento vacío."
        print(create_docs(args.create_doc, content))
    elif args.create_event is not None:
        if not args.event_start or not args.event_end:
            print("Error: Se requiere --event-start y --event-end en formato ISO.")
        else:
            print(create_calendar_event(args.create_event, args.event_start, args.event_end, args.event_desc))
    else:
        # Por defecto si se ejecuta sin argumentos (Modo Test)
        print("Iniciando prueba de Google Workspace...")
        creds = get_google_credentials()
        print("¡Autenticación verificada con éxito!\n")
        print("--- GMAIL (Últimos 3) ---")
        print(list_gmail(3))
        print("\n--- DRIVE (Primeros 3) ---")
        print(list_drive(3))
        print("\n--- CALENDAR (Próximos 3 eventos) ---")
        print(list_calendar_events(3))
