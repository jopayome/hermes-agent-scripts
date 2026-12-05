import os
import sys
import docx
from docx.enum.text import WD_COLOR_INDEX

sys.path.append('/root/hermes-agent')
from google_tools import get_google_credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

TEMPLATE_PATH = '/tmp/denuncia_47.docx'
OUTPUT_NAME = 'DENUNCIA 48 2026 - 09-08 C21 A8N.docx'
OUTPUT_PATH = f'/tmp/{OUTPUT_NAME}'
FILE_ID_DRIVE = '1UTjxJSry28tEHqruXnv6lVQvYFrzmKvs'

def set_paragraph_text(p, text):
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r.text = ''
    else:
        p.text = text

def clear_paragraph(p):
    p.text = ''
    # Eliminar cualquier run o drawing remanente
    for r in list(p.runs):
        p._element.remove(r._element)

print(f"Cargando plantilla {TEMPLATE_PATH}...")
doc = docx.Document(TEMPLATE_PATH)

# 1. Pie de pagina
for s in doc.sections:
    if s.footer and s.footer.paragraphs:
        set_paragraph_text(s.footer.paragraphs[0], 'Consecutivo No. 48-del-08-09-2026')

# 2. Hechos basicos
set_paragraph_text(doc.paragraphs[16], 'Fecha de ocurrencia: \t08 de septiembre del 2026 ')
set_paragraph_text(doc.paragraphs[17], 'Hora:\t\t\t10:50:00 a.m. ')
set_paragraph_text(doc.paragraphs[18], 'Dirección:\t\t\t C21 A8N')

# P25: Hallazgo
set_paragraph_text(doc.paragraphs[25], 
    'El hallazgo se produjo a las 07:01 horas del 07 de septiembre de 2026 y 10:50 horas del 08 de septiembre de 2026, '
    'por el equipo técnico integrado por NATTIER RODRÍGUEZ, FREDY CÓRDOBA GARCÍA, EDWIN CAICEDO MOSQUERA y EDINSON WALTER SÁNCHEZ, '
    'adscrito al equipo interno de trabajo de semaforización de la Subsecretaría de Movilidad Sostenible y Seguridad Vial del Distrito de Cali.'
)

# P27: Hechos narrados
set_paragraph_text(doc.paragraphs[27],
    'Se llega a la intersección por solicitud del coordinador de turno encontrando el cruce apagado debido a vandalismo sobre la infraestructura. '
    'Se procede a revisar el equipo controlador y diagnosticar la magnitud del daño, destapando la caja principal del controlador y '
    'evidenciando que el cableado fue hurtado, al igual que vandalizado el gabinete donde se aloja la UPS. Asimismo, se destapa la recámara '
    'que alimenta los flujos 2 y 4 encontrando las puntas cortadas, procediendo a sondear ductería y posteriormente tender 106 metros de '
    'cable 4x16 suministrados por bodega para recuperar la intersección, empalmando los flujos afectados y la acometida eléctrica para '
    'restablecer la operación semafórica, asegurando con soldadura las 3 recámaras intervenidas.'
)

# AJUSTE 1: P31 y P33/P34 - Quitar foto estatica de la camara
set_paragraph_text(doc.paragraphs[31],
    'R/ De una inspección ocular al lugar de los hechos, se evidencia la proximidad de posibles cámaras de seguridad en el sector '
    'de la Calle 21 con Avenida 8 Norte. Se solicita respetuosamente a la Fiscalía oficiar y recaudar las grabaciones del circuito cerrado '
    'de televisión (CCTV) públicas o privadas adyacentes para la individualización de los autores.'
)
set_paragraph_text(doc.paragraphs[33], 'Foto: 1 evidencia cámara de seguridad ubicada en el sector')
clear_paragraph(doc.paragraphs[34]) # Eliminada la foto estatica

# P45: Intro testigos
set_paragraph_text(doc.paragraphs[45],
    'R/ No se cuenta con testigos del hurto. Se cuenta con la información de contacto del personal que acudió al lugar de los hechos una vez acaecidos, a saber: NATTIER RODRÍGUEZ y FREDY CÓRDOBA GARCÍA, cuyos datos de contacto se relacionan a continuación:'
)

# AJUSTE 2: Punto 6 - Nombres resaltados en AMARILLO elegante sin avisos exagerados
p47 = doc.paragraphs[47]
p47.text = ''
for r in list(p47.runs):
    p47._element.remove(r._element)

# Tecnico 1: NATTIER RODRÍGUEZ
r_t1 = p47.add_run('NATTIER RODRÍGUEZ')
r_t1.font.highlight_color = WD_COLOR_INDEX.YELLOW
r_t1.bold = True
r_t1_info = p47.add_run(', contratista de la Subsecretaría de Movilidad Sostenible y Seguridad Vial, equipo de semaforización. Celular:  Correo electrónico: \n\n')

# Tecnico 2: FREDY CÓRDOBA GARCÍA
r_t2 = p47.add_run('FREDY CÓRDOBA GARCÍA')
r_t2.font.highlight_color = WD_COLOR_INDEX.YELLOW
r_t2.bold = True
r_t2_info = p47.add_run(', contratista de la Subsecretaría de Movilidad Sostenible y Seguridad Vial, equipo de semaforización. Celular:  Correo electrónico: ')

# P54 a P59: Fotos de los hechos
set_paragraph_text(doc.paragraphs[54],
    'Se registran fotos de los hechos (posterior) (se evidencia alteración en cajas de paso, corte de acometida y afectación en gabinete de soporte UPS):'
)
set_paragraph_text(doc.paragraphs[57],
    '. Foto: 2 donde se evidencia recámara con cableado cortado y hurtado en el cruce C21 A8N'
)
set_paragraph_text(doc.paragraphs[59],
    '. Foto: 3 donde se evidencia gabinete violentado y labores de reposición de cableado'
)

# P69, P73, P78, P79, P82: Danos y cuantia
set_paragraph_text(doc.paragraphs[69],
    ' Daño en recámaras de paso, forzamiento de gabinete de UPS, corte y hurto de 106 metros de cable conductor 4x16.'
)
set_paragraph_text(doc.paragraphs[73],
    'Inutilización por actos de manipulación no autorizada de la red de energía y control semafórico. '
    'Se reporta forzamiento de gabinete, corte de acometida y sustracción de cable conductor.'
)
set_paragraph_text(doc.paragraphs[78], '-  hurto de 106 metros de cable 4x16')
set_paragraph_text(doc.paragraphs[79], '  -  daño en 3 recámaras de paso y forzamiento de gabinete de UPS')
set_paragraph_text(doc.paragraphs[82], 'Valor/cuantía estimada: $ 3.000.000')

# Incrustar fotos reales del dano descargadas de la API
if os.path.exists('/tmp/c21_photo1.jpg') and 'rId9' in doc.part.rels:
    with open('/tmp/c21_photo1.jpg', 'rb') as f:
        doc.part.rels['rId9'].target_part._blob = f.read()

if os.path.exists('/tmp/c21_photo2.jpg') and 'rId10' in doc.part.rels:
    with open('/tmp/c21_photo2.jpg', 'rb') as f:
        doc.part.rels['rId10'].target_part._blob = f.read()

doc.save(OUTPUT_PATH)
print(f"Documento actualizado en local: {OUTPUT_PATH}")

# Actualizar el archivo existente en Google Drive
creds = get_google_credentials()
drive_service = build('drive', 'v3', credentials=creds)

media = MediaFileUpload(
    OUTPUT_PATH,
    mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    resumable=True
)

drive_service.files().update(
    fileId=FILE_ID_DRIVE,
    media_body=media
).execute()

print(f"¡Archivo {OUTPUT_NAME} en Google Drive actualizado con éxito!")
