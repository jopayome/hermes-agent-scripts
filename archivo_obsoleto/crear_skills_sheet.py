import sys
sys.path.append('/root/hermes-agent')
from google_tools import get_google_credentials
from googleapiclient.discovery import build

# REEMPLAZA ESTO CON EL ID REAL DE LA HOJA CREADA ANTERIORMENTE
# El ID obtenido fue: 1w9FebN2npEr5Vz512j1UCgAhtfx4Isza39LjYOBvlvw
SPREADSHEET_ID = "1w9FebN2npEr5Vz512j1UCgAhtfx4Isza39LjYOBvlvw"

valores = [
  ['Skill', 'Categoría', 'Breve Funcionalidad', 'Ejemplo de Solicitud'],
  ['google_workspace', 'productivity', 'Oficialmente disponible y funcional. Permite interactuar con Gmail, Calendar, Drive, Docs y Sheets usando el script configurado (google_tools.py). Las operaciones directas de creación de documentos o tareas fallaron por restricciones de execute_code o herramientas no disponibles, pero la búsqueda de correos y otras interacciones vía google_tools.py sí son posibles.', 'Busca mis últimos 5 correos de Eduardo Londoño.'],
  ['pdf', 'productivity', 'Funcional. Permite crear, fusionar, dividir, rellenar y proteger archivos PDF.', 'Fusiona los archivos 'reporte_parte1.pdf' y 'reporte_parte2.pdf' en uno solo llamado 'reporte_final.pdf'.'],
  ['xlsx', 'productivity', 'Funcional. Crea, lee y edita hojas de cálculo .xlsx y CSV.', 'Lee el archivo 'datos_ventas.xlsx', extrae la columna 'Ventas' y calcula el total.'],
  ['docx', 'productivity', 'Funcional. Crea, lee y edita documentos .docx.', 'Crea un documento .docx con el título 'Propuesta Técnica' y este contenido: [pegar contenido aquí].'],
  ['notion', 'productivity', 'Funcional. Interactúa con la API de Notion para gestionar páginas, bases de datos, etc.', 'Crea una nueva página en Notion en mi base de datos 'Tareas Pendientes' con el título 'Investigar skills' y la descripción 'Detallar funcionalidades y ejemplos'.'],
  ['research-paper-writing', 'research', 'Funcional. Ayuda en la redacción de artículos de investigación para conferencias de ML (NeurIPS, ICML, ICLR).', 'Ayúdame a redactar la sección de 'Metodología' para un artículo sobre modelos de lenguaje, incluyendo detalles sobre el dataset y la evaluación.'],
  ['web_search', 'research', 'Funcional. Busca información en la web.', 'Busca en la web 'tendencias en trading algorítmico 2026'.'],
  ['web_extract', 'robust_web_extraction', 'Funcional. Extrae contenido limpio de URLs web.', 'Extrae el contenido principal del artículo en [URL] y guárdalo en formato Markdown.'],
  ['search_files', 'software-development', 'Funcional. Busca archivos por nombre o contenido en el sistema de archivos de la VPS.', 'Busca todos los archivos `.py` en el directorio actual que contengan la palabra 'configuración'.'],
  ['read_file', 'software-development', 'Funcional. Lee el contenido de archivos de texto en la VPS, con paginación.', 'Lee las primeras 30 líneas del archivo `/root/mi_script.py`.'],
  ['write_file', 'software-development', 'Funcional. Escribe contenido en un archivo en la VPS, sobrescribiendo el contenido existente.', 'Escribe el siguiente contenido en el archivo `/etc/config.yaml`: [pegar contenido aquí].'],
  ['patch', 'software-development', 'Funcional. Realiza ediciones específicas (reemplazo de texto) en archivos en la VPS.', 'Reemplaza todas las ocurrencias de 'variable_vieja' por 'variable_nueva' en el archivo `/root/settings.conf`.'],
  ['terminal', 'software-development', 'Funcional. Ejecuta comandos de shell en la VPS. Es la herramienta principal para interactuar con el sistema operativo de la VPS.', 'Ejecuta el comando `ls -la` en el directorio `/root/my_project/`.'],
  ['hermes-ai-providers', 'software-development', 'Funcional. Configura proveedores de inferencia AI para Hermes Agent (Vertex AI, Gemini API, etc.).', 'Configura Hermes para usar la API de Gemini de Google con mis credenciales, usando el proveedor 'google-gemini'.'],
  ['systematic-debugging', 'software-development', 'Funcional. Proceso de depuración de 4 fases para encontrar la causa raíz de errores.', 'Ayúdame a depurar el error 'ModuleNotFoundError: No module named 'pandas'' en el script 'analisis.py'.'],
  ['computer-use', 'autonomous-ai-agents', 'Funcional. Permite controlar el escritorio del usuario en segundo plano (clics, escritura, etc.) de forma remota y segura.', 'Abre la aplicación 'Terminal' en mi Mac y ejecuta el comando 'brew update'.'],
  ['hermes-agent', 'autonomous-ai-agents', 'Funcional. Permite configurar, extender o contribuir al propio Hermes Agent (configuraciones, plugins, etc.).', 'Muéstrame la configuración actual de mi perfil de Hermes Agent.'],
  ['skills_list', 'hermes-agent', 'Funcional. Lista todas las skills disponibles, con sus descripciones y categorías.', 'Lista todas las skills disponibles.'],
  ['skill_view', 'hermes-agent', 'Funcional. Muestra el contenido completo y detalles de una skill específica.', 'Muéstrame los detalles de la skill `google_workspace`.']
]

try:
    creds = get_google_credentials()
    service = build('sheets', 'v4', credentials=creds)
    
    # El ID de hoja de cálculo que obtuvimos previamente es: 1w9FebN2npEr5Vz512j1UCgAhtfx4Isza39LjYOBvlvw
    # Usaremos este ID directamente en el script.
    
    range_name = "Hoja 1!A1:D70"
    
    # Preparar los datos en el formato esperado por la API de Sheets
    # La lista de listas ya está en el formato correcto
    
    body = {
        'values': valores
    }
    
    result = service.spreadsheets().values().update(
        spreadsheetId=SPREADSHEET_ID,
        range=range_name,
        valueInputOption='USER_ENTERED',
        body=body
    ).execute()
    
    print(f"¡Hoja de habilidades actualizada correctamente en Google Sheets!")
    print(f"Filas actualizadas: {result.get('updatedCells')}")

except Exception as e:
    print(f"Error al actualizar la hoja de Google Sheets: {e}")

