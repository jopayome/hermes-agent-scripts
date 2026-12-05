import json
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

creds = Credentials.from_authorized_user_file('/root/hermes-agent/token.json')
drive_service = build('drive', 'v3', credentials=creds)
docs_service = build('docs', 'v1', credentials=creds)

cuota3_id = '15ya0SLKLE5YBD6KbJb2fCEzE5OgSMeFf'

links = {
    'OBLIGACION 01': 'https://drive.google.com/drive/folders/11wRPn7RYELcvq41nX3MUBkun6ecTi65E',
    'OBLIGACION 02': 'https://drive.google.com/drive/folders/1reXKbPUHOJ5IU56cq9aTq3IZbC1UX8Pf',
    'OBLIGACION 03': 'https://drive.google.com/drive/folders/1bk5RaMO6ZmUY3dB7EP8FZkTkuNaM1IRz',
    'OBLIGACION 04': 'https://drive.google.com/drive/folders/1okH9b6RYR4M7V-dwOXHxmlUotVClQ7fO',
    'OBLIGACION 05': 'https://drive.google.com/drive/folders/1Ct_aAEB7vdCieSO2nadOaktWqSWb7UQA',
    'OBLIGACION 06': 'https://drive.google.com/drive/folders/1gnblJEz72L9LZ7HwdkQskD66flmKYjlL',
    'OBLIGACION 07': 'https://drive.google.com/drive/folders/12YXo6olYvwuhr9_uJZzVLxPnj3IXqKHk',
    'OBLIGACION 08': 'https://drive.google.com/drive/folders/1-nNEJ9I4pFyQnpbxUdYgn6NAM2P5sAPa',
}

# 1. Crear el Google Doc
doc_title = '12. INFORME DE ACTIVIDADES - CUOTA 3'
doc = docs_service.documents().create(body={'title': doc_title}).execute()
doc_id = doc['documentId']
print(f'Documento creado con ID: {doc_id}')

# 2. Mover a la carpeta CUOTA 3
file = drive_service.files().get(fileId=doc_id, fields='parents').execute()
previous_parents = ','.join(file.get('parents', []))
drive_service.files().update(
    fileId=doc_id,
    addParents=cuota3_id,
    removeParents=previous_parents,
    fields='id, parents, webViewLink'
).execute()

# 3. Construir el texto estructurado del informe
body_text = f"""INFORME DE ACTIVIDADES

1. INFORMACIÓN DEL CONTRATISTA
Nombre completo: JIMMY RICARDO OPAYOME ALVARADO
Documento de identificación: C.C. 94.381.543
Fecha del informe: [FECHA DE RADICACIÓN - SEPTIEMBRE 2026]
Número del contrato: 4152.010.26.1.946-2026
Número de cuota: TRES (3).
Nombre del supervisor: GUSTAVO ELEY RACINES BOLAÑOS
Objeto del contrato: Prestar los servicios profesionales en el marco del proyecto denominado: MEJORAMIENTO DE LA RED SEMAFORIZADA DEL DISTRITO DE SANTIAGO DE CALI según BP-26005476
Valor inicial del contrato: Es hasta por la suma de CATORCE MILLONES CUATROCIENTOS QUINCE MIL PESOS M/CTE ($14.415.000).

2. ACTIVIDADES REALIZADAS
De acuerdo con las obligaciones específicas contenidas en el complemento al contrato electrónico, ejecuté a cabalidad las siguientes actividades dentro del plazo contractual establecido así:

OBLIGACIÓN ESPECÍFICA 1:
Apoyar la línea de trabajo "Semaforización Electrónica" realizando labores de supervisión a los reportes de actividades del grupo técnico en cuanto a la calidad y pertinencia de la información registrada.

ACTIVIDAD REALIZADA:
Apoyé la línea de trabajo "Semaforización Electrónica" mediante la revisión, consolidación y trazabilidad técnica de los reportes y órdenes de servicio del personal operativo, verificando la calidad técnica de las intervenciones registradas por eventos de fallas y afectaciones en la red semafórica.

Link: Evidencia OBLIGACION 01 ({links['OBLIGACION 01']})

--------------------------------------------------------------------------------

OBLIGACIÓN ESPECÍFICA 2:
Apoyar la gestión, seguimiento, control y evaluación a la implementación de todos los proyectos relacionados con semaforización, aplicación de regulación semafórica y Sistema de Semaforización - SSI para la regulación del tránsito en Santiago de Cali.

ACTIVIDAD REALIZADA:
Apoyé a la Secretaría de Movilidad en el seguimiento, control y evaluación técnica a la operatividad de los corredores semaforizados y puntos críticos de regulación del tránsito en el Distrito de Santiago de Cali.

Link: Evidencia OBLIGACION 02 ({links['OBLIGACION 02']})

--------------------------------------------------------------------------------

OBLIGACIÓN ESPECÍFICA 3:
Apoyar el seguimiento periódico de la operación semafórica en todos sus componentes: infraestructura tecnológica, comunicación con la central de tráfico, programación de equipos controladores, planeamiento y modelación de tráfico, entre otros; y poner en marcha los correctivos necesarios en caso de detectar anomalías o actualizaciones por cambio en las dinámicas de movilidad.

ACTIVIDAD REALIZADA:
Apoyé con la atención prioritaria y puesta en funcionamiento de intersecciones semafóricas fuera de servicio en campo. Se destaca la intervención integral en el cruce de la Calle 14 con Carrera 44 (C14 K44): inspección y apertura de 4 cajas de paso con detección de vandalismo, ejecución de 22 empalmes de cable semafórico instalando cable vehicular nuevo 4x16 (39m) y 3x16 (80m), reemplazo de fusibles en el switch 2 de tarjetas, energización del controlador y pruebas de verificación técnica, logrando el restablecimiento óptimo del servicio.

Link: Evidencia OBLIGACION 03 ({links['OBLIGACION 03']})

--------------------------------------------------------------------------------

OBLIGACIÓN ESPECÍFICA 4:
Validar en campo los seriales de los insumos suministrados por contratos de terceros, de alcaldía y propios de la entidad.

ACTIVIDAD REALIZADA:
Apoyé en terreno la inspección técnica y verificación de seriales de tarjetas electrónicas, fuentes de poder y módulos de control en los gabinetes semafóricos de las intersecciones intervenidas, cotejando su correspondencia con el inventario físico y registros de la entidad.

Link: Evidencia OBLIGACION 04 ({links['OBLIGACION 04']})

--------------------------------------------------------------------------------

OBLIGACIÓN ESPECÍFICA 5:
Apoyar en terreno todas las labores necesarias con el mantenimiento de la red semaforizada de la ciudad de Santiago de Cali.

ACTIVIDAD REALIZADA:
Apoyé en terreno las actividades de mantenimiento correctivo y preventivo de la infraestructura semafórica, incluyendo la custodia, control y entrega/recibo de dispositivos de configuración (llaves Dongle) para la programación y modelación de controladores de tráfico.

Link: Evidencia OBLIGACION 05 ({links['OBLIGACION 05']})

--------------------------------------------------------------------------------

OBLIGACIÓN ESPECÍFICA 6:
Apoyar todas las actividades requeridas para la elaboración de informes e indicadores necesarios para el área de semaforización según lo indique el líder del área de semaforización.

ACTIVIDAD REALIZADA:
Apoyé la consolidación de métricas de operatividad y reportes estadísticos del estado funcional de la red semafórica, así como el seguimiento a los informes de denuncias y afectaciones por vandalismo instauradas ante las autoridades competentes.

Link: Evidencia OBLIGACION 06 ({links['OBLIGACION 06']})

--------------------------------------------------------------------------------

OBLIGACIÓN ESPECÍFICA 7:
Realizar seguimiento periódico al proyecto semaforización inteligente, en cuanto a implementación, inventarios, actas de pago y solicitudes técnicas que den a lugar.

ACTIVIDAD REALIZADA:
Realicé seguimiento periódico a los componentes del Sistema Semafórico Inteligente (SSI), participando en la revisión de inventarios de campo, insumos electrónicos y validaciones técnicas requeridas para la continuidad y recepción de la infraestructura.

Link: Evidencia OBLIGACION 07 ({links['OBLIGACION 07']})

--------------------------------------------------------------------------------

OBLIGACIÓN ESPECÍFICA 8:
Atender solicitudes, quejas y reclamos allegados mediante comunicación oficial Orfeo, a ciudadanía entes de control y demás que organismos que lo requieran.

ACTIVIDAD REALIZADA:
Apoyé la revisión técnica y proyección de respuestas a los requerimientos ciudadanos, entidades de control y comunicaciones oficiales allegadas a través del sistema de gestión documental ORFEO en los términos establecidos.

Link: Evidencia OBLIGACION 08 ({links['OBLIGACION 08']})

--------------------------------------------------------------------------------

3. SEGURIDAD SOCIAL
Obligación: Datos de pago de seguridad social (Salud, Pensión y Riesgos Laborales)
Forma de pago: [ ] Vencida   [ ] Anticipada   [ ] Extemporánea
No. de planilla: [PENDIENTE - DILIGENCIAR TRAS EL PAGO]
IBC del pago realizado: $ 1.922.000
Fecha de pago: [PENDIENTE - DILIGENCIAR TRAS EL PAGO]
Periodo de pago: [AGOSTO / 2026]
Observaciones al pago de seguridad social: SE ANEXA COMPROBANTE DE PAGO Y CERTIFICADO DE ARL.

--------------------------------------------------------------------------------

4. FIRMA DEL CONTRATISTA




_____________________________________________
JIMMY RICARDO OPAYOME ALVARADO
C.C. 94.381.543 de Cali - Valle
Cel.: 3028297938
Contratista

Revisó / Aprobó:
GUSTAVO ELEY RACINES BOLAÑOS
Supervisor del Contrato
"""

requests = [
    {
        'insertText': {
            'location': {'index': 1},
            'text': body_text
        }
    }
]

docs_service.documents().batchUpdate(documentId=doc_id, body={'requests': requests}).execute()

doc_info = drive_service.files().get(fileId=doc_id, fields='webViewLink').execute()
print('RESULT_URL:' + doc_info['webViewLink'])
