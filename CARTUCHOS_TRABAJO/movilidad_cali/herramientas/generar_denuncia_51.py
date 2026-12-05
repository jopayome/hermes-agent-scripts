import os
import sys
import docx
from datetime import datetime

sys.path.append('/root/hermes-agent')
from google_tools import get_google_credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

TEMPLATE_PATH = '/tmp/denuncia_50.docx'
OUTPUT_NAME = 'DENUNCIA 51 2026 - 09-23 C48 K42B.docx'
OUTPUT_PATH = f'/tmp/{OUTPUT_NAME}'
DRIVE_FOLDER_ID = '1Fo89UjTgjt3u3HgW8nmFRHNuOsxIFsfH'
SPREADSHEET_ID = '1BQhVwyZaA2b-6ovgP7d_zOjS5JlrbUY0LJv-gxUkSas'
PHOTO_PATH = '/tmp/c48_photo1.jpeg'

def set_paragraph_text(p, text):
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r.text = ''
    else:
        p.text = text

def main():
    print(f"Cargando plantilla base {TEMPLATE_PATH}...")
    doc = docx.Document(TEMPLATE_PATH)

    # 1. Actualizar pie de pagina (consecutivo)
    for s in doc.sections:
        if s.footer and s.footer.paragraphs:
            set_paragraph_text(s.footer.paragraphs[0], 'Consecutivo No. 51-del-23-09-2026')

    # 2. Actualizar parrafos
    # P16: Fecha ocurrencia
    set_paragraph_text(doc.paragraphs[16], 'Fecha de ocurrencia: \t23 de septiembre del 2026 ')
    # P17: Hora
    set_paragraph_text(doc.paragraphs[17], 'Hora:\t\t\t11:51:00 a.m. ')
    # P18: Direccion
    set_paragraph_text(doc.paragraphs[18], 'Dirección:\t\t\t C48 K42B')

    # P25: Hallazgo equipo tecnico
    set_paragraph_text(doc.paragraphs[25], 
        'El hallazgo se produjo a las 11:51 horas del 23 de septiembre de 2026, '
        'por el equipo técnico integrado por FREDY CÓRDOBA GARCÍA (móvil 80-KZM80D), '
        'adscrito al equipo interno de trabajo de semaforización de la Subsecretaría de Movilidad Sostenible y Seguridad Vial del Distrito de Cali.'
    )

    # P27: Hechos fácticos
    set_paragraph_text(doc.paragraphs[27],
        'Se llega a la intersección por solicitud del coordinador de zona encontrando el cruce apagado debido a vandalismo sobre la infraestructura semafórica. '
        'Se procede a revisar el equipo controlador identificando que los breakers de protección se encontraban forzados en posición OFF. '
        'Al restablecer los breakers, el controlador energiza y arranca; no obstante, al realizar la inspección visual exhaustiva de los grupos semafóricos del cruce, '
        'se evidencia en el flujo 1 que los conductores eléctricos que alimentan la ménsula fueron objeto de corte y vandalismo, hallando asimismo un conductor desprendido '
        'y suelto a la altura de la señal S1, por lo cual no ingresa señalización lumínica a dicho flujo impidiendo la conmutación segura. '
        'A fin de mitigar riesgos inminentes de siniestralidad vial, el equipo se deja energizado pero con la salida de lámparas deshabilitada (abajo), '
        'mientras se programa la intervención técnica para el retendido y reposición de los conductores afectados. El cruce continúa apagado a la espera de reparación integral.'
    )

    # P31: Camaras de seguridad
    set_paragraph_text(doc.paragraphs[31],
        'R/ De la inspección ocular al sitio de los hechos en la Calle 48 con Carrera 42B, no se evidencia la presencia directa de cámaras de seguridad del sistema de videovigilancia pública.'
    )

    # P43: Testigos intro
    set_paragraph_text(doc.paragraphs[43],
        'R/ No se cuenta con testigos del hurto. Se cuenta con la información de contacto del personal técnico que acudió al lugar de los hechos una vez acaecidos, a saber: FREDY CÓRDOBA GARCÍA, cuyos datos de contacto se relacionan a continuación:'
    )

    # P45: Datos tecnico Fredy Cordoba Garcia
    p45_text = (
        'FREDY CÓRDOBA GARCÍA: Identificado con cédula de ciudadanía número 1077451805, contratista de la Subsecretaría de Movilidad Sostenible y Seguridad Vial, '
        'equipo de semaforización. Celular: 3206463974  Correo electrónico: fredy.cogar@gmail.com'
    )
    set_paragraph_text(doc.paragraphs[45], p45_text)

    # P52: Descripcion fotos intro
    set_paragraph_text(doc.paragraphs[52],
        'Se registran fotos de los hechos (posterior) (se evidencia vandalismo sobre cableado de alimentación de ménsula en flujo 1, corte y conductores desprendidos en S1):'
    )

    # P55: Pie foto 1
    set_paragraph_text(doc.paragraphs[55],
        '. Foto: 1 donde se evidencia afectación y corte de cableado que alimenta la ménsula en el flujo 1 del cruce C48 K42B (Reporte QR202609236508).'
    )

    # P57: Limpiar pie foto 2 (solo hay 1 foto)
    set_paragraph_text(doc.paragraphs[57], '')

    # P67: Descripcion del bien y daño
    set_paragraph_text(doc.paragraphs[67],
        ' Afectación y corte de conductores de alimentación semafórica hacia ménsula en el flujo 1, desprendimiento de cable en S1 y manipulación de protecciones eléctricas en gabinete.'
    )

    # P71: Tipo de daño
    set_paragraph_text(doc.paragraphs[71],
        'Inutilización y daño deliberado a la red física semafórica. Corte intencional de conductores eléctricos de potencia y señal hacia grupos de lámparas de la ménsula (flujo 1), impidiendo el despliegue de fases semafóricas.'
    )

    # P76: Elemento 1
    set_paragraph_text(doc.paragraphs[76], '-  daño y corte en cableado de alimentación hacia ménsula y señal S1 en flujo 1')

    # P77: Elemento 2
    set_paragraph_text(doc.paragraphs[77], '  -  forzamiento y manipulación no autorizada de protecciones eléctricas en gabinete controlador')

    # P80: Cuantia
    set_paragraph_text(doc.paragraphs[80], 'Valor/cuantía estimada: $ 3.000.000')

    # 3. Reemplazar foto real de la API
    if os.path.exists(PHOTO_PATH) and 'rId8' in doc.part.rels:
        with open(PHOTO_PATH, 'rb') as f:
            doc.part.rels['rId8'].target_part._blob = f.read()
        print("Foto de la API incrustada exitosamente en rId8.")
    else:
        print(f"ADVERTENCIA: No se encontro foto o rId8 en documento. Photo: {os.path.exists(PHOTO_PATH)}")

    doc.save(OUTPUT_PATH)
    print(f"Documento generado exitosamente en {OUTPUT_PATH}!")

    # 4. Subir a Google Drive
    creds = get_google_credentials()
    drive_service = build('drive', 'v3', credentials=creds)

    print(f"Subiendo {OUTPUT_NAME} a Google Drive (Carpeta: {DRIVE_FOLDER_ID})...")
    file_metadata = {
        'name': OUTPUT_NAME,
        'parents': [DRIVE_FOLDER_ID]
    }
    media = MediaFileUpload(
        OUTPUT_PATH,
        mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        resumable=True
    )
    drive_file = drive_service.files().create(
        body=file_metadata,
        media_body=media,
        fields='id, name, webViewLink'
    ).execute()

    file_id = drive_file.get('id')
    web_link = drive_file.get('webViewLink')
    print(f"¡Archivo subido a Drive! ID: {file_id}")
    print(f"Enlace Drive: {web_link}")

    # 5. Registrar en Google Sheets 'Registro Denuncia'
    sheets_service = build('sheets', 'v4', credentials=creds)

    hallazgo_sheet = (
        'C48 K42B | Se llega a la intersección por solicitud del coordinador de zona, el cruce se encuentra apagado; '
        'se procede a revisar el equipo controlador y se evidencia que presenta los breakers en posición OFF. '
        'Se suben breakers y equipo arranca. En inspección visual en flujo 1 los cables que alimentan la ménsula están vandalizados '
        'y cable suelto en S1 sin llegar ningún color. Cruce queda encendido pero con salida de lámparas abajo para evitar accidentes. '
        'Continúa apagado pendiente de reposición de cableado. | 80-KZM80D | FREDY CORDOBA GARCIA'
    )

    new_row = [
        '51',                                           # n (consecutivo)
        '2026-09-23',                                   # FECHA
        '11:51:00 a.m.',                                # HORA
        'FREDY CORDOBA GARCIA',                         # TECNICO
        hallazgo_sheet,                                 # HALLAZGO
        'QR202609236508',                               # QR
        'C48 K42B',                                     # UBICACION
        '',                                             # UBICACIÓN DE CAMARAS
        '$3.000.000',                                   # COSTO
        datetime.now().strftime('%d/%m/%Y'),            # FECHA DENUNCIA (DD/MM/YYYY como en fila 48-50)
        '',                                             # RESPUESTA (DIAS)
        ''                                              # NUMERO DE DOCUMENTO (SPOA pendiente radicación)
    ]

    print("Registrando fila en 'Registro Denuncia'...")
    append_res = sheets_service.spreadsheets().values().append(
        spreadsheetId=SPREADSHEET_ID,
        range="'Registro Denuncia'!A:L",
        valueInputOption='USER_ENTERED',
        insertDataOption='INSERT_ROWS',
        body={'values': [new_row]}
    ).execute()
    print("¡Fila registrada con éxito en 'Registro Denuncia'!")
    print(f"Updated Range: {append_res.get('updates', {}).get('updatedRange')}")

    return file_id, web_link

if __name__ == '__main__':
    fid, link = main()
    print(f"RESULT_FILE_ID: {fid}")
    print(f"RESULT_LINK: {link}")
