import sys
import os
import json
import time

sys.path.append('/root/.hermes/skills/productivity/google-workspace/scripts')
sys.path.append('/root/hermes-agent/CORE_PERMANENTE/orquestador')

from google_api import build_service
from jev_client import decidir

service = build_service('drive', 'v3')

# 1. Candidatos en Raíz de Mi Unidad
res_root = service.files().list(
    q="'root' in parents and mimeType != 'application/vnd.google-apps.folder' and trashed = false",
    fields="files(id, name, mimeType, modifiedTime)",
    pageSize=50
).execute()
candidatos_root = res_root.get('files', [])

# 2. Candidatos en 04_PERSONAL_Y_FINANZAS (archivos sueltos)
parent_personal = '17oKV94Ya3TcHIyMCa304xm3TBMjdssta'
res_pers = service.files().list(
    q=f"'{parent_personal}' in parents and mimeType != 'application/vnd.google-apps.folder' and trashed = false",
    fields="files(id, name, mimeType, modifiedTime)",
    pageSize=50
).execute()
candidatos_pers = res_pers.get('files', [])

# 3. Candidato en Guardado desde Chrome
res_chrome = service.files().list(
    q="'1QdIL8z8OPTkEMUODOIlBzHGDuQkq1sEG' in parents and trashed = false",
    fields="files(id, name, mimeType, modifiedTime)",
    pageSize=10
).execute()
candidatos_chrome = res_chrome.get('files', [])

# 4. Archivo suelto desubicado en Proyectos IA
res_ia = service.files().list(
    q="'1zTtskMZl8pjiEldY5j0DfPiakvgZUPNc' in parents and name contains 'Concepto,Detalle' and trashed = false",
    fields="files(id, name, mimeType, modifiedTime)",
    pageSize=10
).execute()
candidatos_ia = res_ia.get('files', [])

total_candidatos = []
for c in candidatos_root:
    total_candidatos.append({**c, 'origen_actual': 'Mi Unidad (Raíz)'})
for c in candidatos_pers:
    total_candidatos.append({**c, 'origen_actual': '04_PERSONAL_Y_FINANZAS (Suelto)'})
for c in candidatos_chrome:
    total_candidatos.append({**c, 'origen_actual': 'Guardado desde Chrome'})
for c in candidatos_ia:
    total_candidatos.append({**c, 'origen_actual': '02_PROYECTOS_IA (Desubicado)'})

print(f'Total archivos candidatos detectados para organizar: {len(total_candidatos)}')

JEV_QUESTIONS = {
    'destino_exacto': {
        'type': 'choice',
        'instructions': 'Determina la subcarpeta canónica exacta para este archivo de Jimmy Opayome según su nombre, tipo y contexto:',
        'criteria': {
            'MOVILIDAD_SSI': 'Informes técnicos SSI, cronogramas de semaforización inteligente, matrices de inspección en campo de Lote 2 y cruces inteligentes.',
            'MOVILIDAD_CENTRALES': 'Tableros de telemetría SCALA, reportes de intersecciones desconectadas, protocolos de central o monitoreo en vivo de tráfico.',
            'PERSONAL_DOCUMENTOS': 'Hojas de vida (CV), perfiles de cargo laborales, cédula, pasaporte, fotos de Jimmy o certificados personales/afiliación.',
            'PERSONAL_FINANZAS': 'Presupuestos familiares, gastos de arriendo/servicios/colegio, extractos bancarios o finanzas.',
            'PERSONAL_FAMILIA': 'Tareas y cuadernos escolares de los niños, apuntes de clase, temas de salud y familia.',
            'PROYECTOS_IA': 'Respaldos y prompts de Gemini, ChatGPT, IA en salud, bots o modelos tecnológicos.'
        }
    }
}

DESTINOS_MAP = {
    'MOVILIDAD_SSI': ('01_MOVILIDAD_CALI_2026/06_SISTEMA_SEMAFORIZACION_INTELIGENTE_SSI', '1zqlvg4sPr66o0_DS1VS3zuqusfmEjX-B'),
    'MOVILIDAD_CENTRALES': ('01_MOVILIDAD_CALI_2026/03_CENTRALES_DE_TRAFICO_Y_SISTEMAS', '1xiaoXm-3VhJKd_k4WHWHoPzz569iK4VP'),
    'PERSONAL_DOCUMENTOS': ('04_PERSONAL_Y_FINANZAS/01_Documentos_Identidad_y_Personales', '1q-7D433DjowJkbZ7v2pKcY42avRl-EjM'),
    'PERSONAL_FINANZAS': ('04_PERSONAL_Y_FINANZAS/02_Finanzas_y_Trading', '1xljKZsInXQdwKINMsFlF8EwICym7AOVq'),
    'PERSONAL_FAMILIA': ('04_PERSONAL_Y_FINANZAS/03_Salud_y_Familia', '1gsb2ZyEylai0nDnmcfI4LfbKEFL2L2b4'),
    'PROYECTOS_IA': ('02_PROYECTOS_IA_Y_TECNOLOGIA', '1zTtskMZl8pjiEldY5j0DfPiakvgZUPNc')
}

plan = []
costo_total_cop = 0.0

for idx, item in enumerate(total_candidatos, 1):
    name = item['name']
    mime = item['mimeType']
    origen = item['origen_actual']
    
    state = f"Archivo: '{name}' | Tipo: {mime} | Ubicación actual: {origen}"
    res = decidir(state, JEV_QUESTIONS, timeout_sec=5.0)
    
    if res['success']:
        choice = res['answers']['destino_exacto']['choice']
        conf = res['answers']['destino_exacto']['confidence']
        costo_total_cop += res.get('cost_cop', 0.0)
    else:
        choice = 'PERSONAL_DOCUMENTOS'
        conf = 0.5
        
    carpeta_nombre, target_id = DESTINOS_MAP[choice]
    
    plan.append({
        'id': item['id'],
        'name': name,
        'origen': origen,
        'destino_categoria': choice,
        'destino_carpeta': carpeta_nombre,
        'destino_id': target_id,
        'confianza_jev': conf
    })
    print(f'[{idx}/{len(total_candidatos)}] 🧠 JEV -> {choice} ({conf*100:.0f}%): "{name[:45]}"')

print(f'\nDictamen JEV finalizado. Costo total: ${costo_total_cop:.2f} COP')

with open('/root/hermes-agent/plan_organizacion_drive_jev.json', 'w', encoding='utf-8') as f:
    json.dump({'plan': plan, 'costo_cop': costo_total_cop}, f, indent=2, ensure_ascii=False)

print('Plan guardado en /root/hermes-agent/plan_organizacion_drive_jev.json')
