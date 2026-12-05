import os
import sys
import docx
from datetime import datetime

sys.path.append('/root/hermes-agent')
from google_tools import get_google_credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

TEMPLATE_PATH = '/tmp/denuncia_47.docx'
OUTPUT_NAME = 'DENUNCIA 48 2026 - 09-08 C21 A8N.docx'
OUTPUT_PATH = f'/tmp/{OUTPUT_NAME}'
DRIVE_FOLDER_ID = '1Fo89UjTgjt3u3HgW8nmFRHNuOsxIFsfH'
SPREADSHEET_ID = '1BQhVwyZaA2b-6ovgP7d_zOjS5JlrbUY0LJv-gxUkSas'

def set_paragraph_text(p, text):
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r.text = ''
    else:
        p.text = text

def main():
    print(f"Cargando plantilla {TEMPLATE_PATH}...")
    doc = docx.Document(TEMPLATE_PATH)

    # 1. Actualizar pie de pagina
    for s in doc.sections:
        if s.footer and s.footer.paragraphs:
            set_paragraph_text(s.footer.paragraphs[0], 'Consecutivo No. 48-del-08-09-2026')

    # 2. Actualizar parrafos
    # P16: Fecha ocurrencia
    set_paragraph_text(doc.paragraphs[16], 'Fecha de ocurrencia: \t08 de septiembre del 2026 ')
    # P17: Hora
    set_paragraph_text(doc.paragraphs[17], 'Hora:\t\t\t10:50:00 a.m. ')
    # P18: Direccion
    set_paragraph_text(doc.paragraphs[18], 'Dirección:\t\t\t C21 A8N')

    # P25: Hallazgo equipo tecnico
    set_paragraph_text(doc.paragraphs[25], 
        'El hallazgo se produjo a las 07:01 horas del 07 de septiembre de 2026 y 10:50 horas del 08 de septiembre de 2026, '
        'por el equipo técnico integrado por NATTIER RODRÍGUEZ, FREDY CÓRDOBA GARCÍA, EDWIN CAICEDO MOSQUERA y EDINSON WALTER SÁNCHEZ, '
        'adscrito al equipo interno de trabajo de semaforización de la Subsecretaría de Movilidad Sostenible y Seguridad Vial del Distrito de Cali.'
    )

    # P27: Hechos fácticos
    set_paragraph_text(doc.paragraphs[27],
        'Se llega a la intersección por solicitud del coordinador de turno encontrando el cruce apagado debido a vandalismo sobre la infraestructura. '
        'Se procede a revisar el equipo controlador y diagnosticar la magnitud del daño, destapando la caja principal del controlador y '
        'evidenciando que el cableado fue hurtado, al igual que vandalizado el gabinete donde se aloja la UPS. Asimismo, se destapa la recámara '
        'que alimenta los flujos 2 y 4 encontrando las puntas cortadas, procediendo a sondear ductería y posteriormente tender 106 metros de '
        'cable 4x16 suministrados por bodega para recuperar la intersección, empalmando los flujos afectados y la acometida eléctrica para '
        'restablecer la operación semafórica, asegurando con soldadura las 3 recámaras intervenidas.'
    )

    # P31: Camaras de seguridad
    set_paragraph_text(doc.paragraphs[31],
        'R/ De la inspección ocular al lugar de los hechos, se evidencia la proximidad de infraestructura con posible cobertura visual '
        'sobre la Calle 21 con Avenida 8 Norte. Se solicita respetuosamente a la Fiscalía verificar y recaudar los registros de cámaras de '
        'seguridad del sector público o privado aledañas para la individualización de los responsables.'
    )

    # P45: Testigos intro
    set_paragraph_text(doc.paragraphs[45],
        'R/ No se cuenta con testigos presenciales del hurto. Se cuenta con la información de contacto del personal técnico que acudió '
        'al lugar de los hechos una vez acaecidos, a saber: NATTIER RODRÍGUEZ y FREDY CÓRDOBA GARCÍA, cuyos datos de contacto se relacionan a continuación:'
    )

    # P47: Datos tecnicos con SEÑA DE EMAIL PENDIENTE
    p47_text = (
        ' NATTIER RODRÍGUEZ, contratista de la Subsecretaría de Movilidad Sostenible y Seguridad Vial, equipo de semaforización. '
        'Celular: <<< ⚠️ PENDIENTE_CELULAR >>> Correo electrónico: <<< ⚠️ PENDIENTE_EMAIL_TECNICO: NATTIER RODRÍGUEZ >>>.\n\n'
        ' FREDY CÓRDOBA GARCÍA, contratista de la Subsecretaría de Movilidad Sostenible y Seguridad Vial, equipo de semaforización. '
        'Celular: <<< ⚠️ PENDIENTE_CELULAR >>> Correo electrónico: <<< ⚠️ PENDIENTE_EMAIL_TECNICO: FREDY CÓRDOBA GARCÍA >>>.'
    )
    set_paragraph_text(doc.paragraphs[47], p47_text)

    # P54: Descripcion fotos
    set_paragraph_text(doc.paragraphs[54],
        'Se registran fotos de los hechos (posterior) (se evidencia alteración en cajas de paso, corte de acometida y afectación en gabinete de soporte UPS):'
    )

    # P57: Pie foto 2
    set_paragraph_text(doc.paragraphs[57],
        '. Foto: 2 donde se evidencia recámara con cableado cortado y hurtado en el cruce C21 A8N'
    )

    # P59: Pie foto 3
    set_paragraph_text(doc.paragraphs[59],
        '. Foto: 3 donde se evidencia gabinete violentado y labores de reposición de cableado'
    )

    # P69: Descripcion del bien y daño
    set_paragraph_text(doc.paragraphs[69],
        ' Daño en recámaras de paso, forzamiento de gabinete de UPS, corte y hurto de 106 metros de cable conductor 4x16.'
    )

    # P73: Tipo de daño
    set_paragraph_text(doc.paragraphs[73],
        'Inutilización por actos de manipulación no autorizada de la red de energía y control semafórico. '
        'Se reporta forzamiento de gabinete, corte de acometida y sustracción de cable conductor.'
    )

    # P78: Elemento 1
    set_paragraph_text(doc.paragraphs[78], '-  hurto de 106 metros de cable 4x16')

    # P79: Elemento 2
    set_paragraph_text(doc.paragraphs[79], '  -  daño en 3 recámaras de paso y forzamiento de gabinete de UPS')

    # P82: Cuantia
    set_paragraph_text(doc.paragraphs[82], 'Valor/cuantía estimada: $ 3.000.000')

    # 3. Reemplazar fotos reales descargadas de la API
    if os.path.exists('/tmp/c21_photo1.jpg') and 'rId9' in doc.part.rels:
        with open('/tmp/c21_photo1.jpg', 'rb') as f:
            doc.part.rels['rId9'].target_part._blob = f.read()
        print("Foto 1 de la API incrustada en rId9.")

    if os.path.exists('/tmp/c21_photo2.jpg') and 'rId10' in doc.part.rels:
        with open('/tmp/c21_photo2.jpg', 'rb') as f:
            doc.part.rels['rId10'].target_part._blob = f.read()
        print("Foto 2 de la API incrustada en rId10.")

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
    print(f"Enlace: {web_link}")

    # 5. Registrar en Google Sheets 'Registro Denuncia'
    sheets_service = build('sheets', 'v4', credentials=creds)
    
    # Hallazgo para Sheets
    hallazgo_sheet = (
        'C21 A8N | Se llega a la intersección por solicitud del coordinador de turno el cruce se encuentra apagado, '
        'debido a que fue vandalizado. Se destapa caja principal evidenciando cableado hurtado y gabinete de UPS violentado. '
        'Se reponen 106m de cable 4x16 y se sueldan 3 recámaras. Cruce queda operando. | 21-ONK776 | NATTIER RODRÍGUEZ, FREDY CORDOBA GARCIA'
    )
    
    # Fila: [n, FECHA, HORA, TECNICO, HALLAZGO, QR, UBICACION, UBICACIÓN DE CAMARAS, COSTO, FECHA DENUNCIA, RESPUESTA, NUMERO DE DOCUMENTO]
    new_row = [
        '48',                                           # n (consecutivo)
        '2026-09-08',                                   # FECHA
        '10:50:00 a.m.',                                # HORA
        'NATTIER RODRÍGUEZ, FREDY CORDOBA GARCIA',       # TECNICO
        hallazgo_sheet,                                 # HALLAZGO
        'QR202609085843\nQR202609075881',               # QR
        'C21 A8N',                                      # UBICACION
        '',                                             # UBICACIÓN DE CAMARAS
        '.000.000',                                   # COSTO
        datetime.now().strftime('%Y-%m-%d'),            # FECHA DENUNCIA (Fecha de hoy/generación)
        '',                                             # RESPUESTA (DIAS)
        ''                                              # NUMERO DE DOCUMENTO (SPOA - para llenar cuando fiscalía radique)
    ]

    print("Registrando fila en 'Registro Denuncia'...")
    sheets_service.spreadsheets().values().append(
        spreadsheetId=SPREADSHEET_ID,
        range="'Registro Denuncia'!A:L",
        valueInputOption='USER_ENTERED',
        insertDataOption='INSERT_ROWS',
        body={'values': [new_row]}
    ).execute()
    print("¡Fila registrada con éxito en 'Registro Denuncia'!")

    return web_link

if __name__ == '__main__':
    link = main()
    print(f"RESULT_LINK: {link}")
