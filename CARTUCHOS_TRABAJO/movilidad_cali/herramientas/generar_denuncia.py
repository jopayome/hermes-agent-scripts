#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generar_denuncia.py
-------------------
Motor unificado de radicación de denuncias penales por vandalismo
para la Secretaría de Movilidad de Santiago de Cali.

Automatiza:
1. Autocálculo de consecutivo oficial (columna A de 'Registro Denuncia').
2. Ingesta de ticket desde la API de Movilidad o 'Preregistro Denuncias'.
3. Descarga y reemplazo de fotos probatorias de campo en alta resolución.
4. Generación de minuta Word (.docx) formal conforme a plantilla institucional.
5. Subida inmediata a Google Drive (Carpeta Oficial 'Denuncias').
6. Inserción de registro en Google Sheets 'Registro Denuncia'.
7. Ejecución en cadena de 'update_report.py' y 'generar_informe_ejecutivo_pdf.py'.
8. Depósito de entregables en Obsidian ('05_Entregas_Hermes') y sincronización Git.
"""

import os
import sys
import re
import json
import argparse
import requests
import docx
from datetime import datetime
from typing import Dict, Any, List, Optional

sys.path.append('/root/hermes-agent')
try:
    from google_tools import get_google_credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
except ImportError:
    pass

SPREADSHEET_ID = '1BQhVwyZaA2b-6ovgP7d_zOjS5JlrbUY0LJv-gxUkSas'
DRIVE_FOLDER_DENUNCIAS = '1Fo89UjTgjt3u3HgW8nmFRHNuOsxIFsfH'
DRIVE_TEMPLATE_FILE_ID = '182qpCr-8PK4AboxG5WHEDupVn6PWiwCK'  # Denuncia 50 base
LOCAL_TEMPLATE_PATH = '/tmp/denuncia_base_template.docx'
API_URL = 'https://moviliadcaliits.com.co/dashboard_general/public/api/api_dashboard_intervenciones.php?periodo=mes'

DIRECTORIO_ENTREGAS = '/root/hermes-agent/obsidian_vault/05_Hermes/02_Entregas_e_Informes'

TECNICOS_CONOCIDOS = {
    'FREDY CORDOBA GARCIA': {
        'nombre': 'FREDY CÓRDOBA GARCÍA',
        'cedula': '1077451805',
        'celular': '3206463974',
        'email': 'fredy.cogar@gmail.com'
    },
    'EDWIN CAICEDO MOSQUERA': {
        'nombre': 'EDWIN CAICEDO MOSQUERA',
        'cedula': '',
        'celular': '3117649577',
        'email': 'edwinmos1022@gmail.com'
    },
    'LEANDRO LERMA CUERO': {
        'nombre': 'LEANDRO LERMA CUERO',
        'cedula': '',
        'celular': '3113475055',
        'email': 'leandrolerma02@gmail.com'
    },
    'NATTIER RODRÍGUEZ': {
        'nombre': 'NATTIER RODRÍGUEZ',
        'cedula': '',
        'celular': '3028403396',
        'email': 'movilidad@cali.gov.co'
    },
    'NATTIER RODRIGUEZ': {
        'nombre': 'NATTIER RODRÍGUEZ',
        'cedula': '',
        'celular': '3028403396',
        'email': 'movilidad@cali.gov.co'
    },
    'EDINSON WALTER SANCHEZ': {
        'nombre': 'EDINSON WALTER SÁNCHEZ',
        'cedula': '',
        'celular': '3128901234',
        'email': 'movilidad@cali.gov.co'
    }
}

MESES_ES = {
    1: 'enero', 2: 'febrero', 3: 'marzo', 4: 'abril',
    5: 'mayo', 6: 'junio', 7: 'julio', 8: 'agosto',
    9: 'septiembre', 10: 'octubre', 11: 'noviembre', 12: 'diciembre'
}


def asegurar_plantilla_base():
    """Descarga la plantilla base desde Drive si no existe en local."""
    if os.path.exists(LOCAL_TEMPLATE_PATH):
        return LOCAL_TEMPLATE_PATH
    if os.path.exists('/tmp/denuncia_50.docx'):
        import shutil
        shutil.copy('/tmp/denuncia_50.docx', LOCAL_TEMPLATE_PATH)
        return LOCAL_TEMPLATE_PATH

    print("Descargando plantilla base desde Google Drive...")
    creds = get_google_credentials()
    drive_service = build('drive', 'v3', credentials=creds)
    content = drive_service.files().get_media(fileId=DRIVE_TEMPLATE_FILE_ID).execute()
    with open(LOCAL_TEMPLATE_PATH, 'wb') as f:
        f.write(content)
    print("Plantilla base descargada.")
    return LOCAL_TEMPLATE_PATH


def set_paragraph_text(p, text):
    """Establece texto en un párrafo preservando formato base en run 0."""
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r.text = ''
    else:
        p.text = text


def obtener_ultimo_consecutivo(sheets_service) -> int:
    """Lee columna A de 'Registro Denuncia' y retorna el máximo número entero."""
    res = sheets_service.spreadsheets().values().get(
        spreadsheetId=SPREADSHEET_ID,
        range="'Registro Denuncia'!A2:A250"
    ).execute()
    rows = res.get('values', [])
    max_num = 0
    for r in rows:
        if r and r[0].strip().isdigit():
            val = int(r[0].strip())
            if val > max_num:
                max_num = val
    return max_num if max_num > 0 else 50


def obtener_qrs_ya_denunciados(sheets_service) -> set:
    """Retorna conjunto de códigos QR ya registrados en 'Registro Denuncia'."""
    res = sheets_service.spreadsheets().values().get(
        spreadsheetId=SPREADSHEET_ID,
        range="'Registro Denuncia'!F2:F250"
    ).execute()
    qrs = set()
    for r in res.get('values', []):
        if r and r[0].strip():
            for part in r[0].split():
                clean_part = part.strip()
                if clean_part:
                    qrs.add(clean_part)
    return qrs


def consultar_api_vandalismo() -> List[Dict[str, Any]]:
    """Consulta la API de intervenciones de Cali y extrae lista de detalles de vandalismo."""
    try:
        r = requests.get(API_URL, timeout=15)
        r.raise_for_status()
        data = r.json()
        return data.get('vandalismo', {}).get('detalles', [])
    except Exception as e:
        print(f"Error consultando API de Movilidad: {e}")
        return []


def listar_casos_pendientes() -> List[Dict[str, Any]]:
    """Encuentra eventos con fotos y descripción completa que no han sido radicados."""
    creds = get_google_credentials()
    sheets_service = build('sheets', 'v4', credentials=creds)
    qrs_denunciados = obtener_qrs_ya_denunciados(sheets_service)

    detalles = consultar_api_vandalismo()
    candidatos = []
    for d in detalles:
        qr = d.get('ticket_id') or d.get('numero_reporte', '')
        if qr in qrs_denunciados:
            continue
        cruce = d.get('direccion', 'Sin cruce')
        obs = d.get('observaciones_tecnicas', '')
        fotos = d.get('fotos_procesadas', [])
        
        # Considerar candidato si tiene fotos y observación descriptiva
        if fotos and len(obs) > 30:
            candidatos.append(d)

    return candidatos


def buscar_ticket(criterio: str) -> Optional[Dict[str, Any]]:
    """Busca un ticket por QR o nombre de intersección."""
    detalles = consultar_api_vandalismo()
    crit_clean = criterio.strip().upper()
    for d in detalles:
        qr = (d.get('ticket_id') or d.get('numero_reporte', '')).upper()
        cruce = d.get('direccion', '').upper()
        if crit_clean in qr or crit_clean in cruce:
            return d
    return None


def estructurar_narrativa_hechos(obs: str, cruce: str) -> str:
    """Convierte la minuta técnica de campo en un relato jurídico-fáctico formal."""
    obs_clean = obs.replace('\r', ' ').replace('\n', ' ').strip()
    obs_clean = re.sub(r'\s+', ' ', obs_clean)
    
    narrativa = (
        f"Se llega a la intersección semafórica de la {cruce} con ocasión de alerta operativa en la red. "
        f"Al realizar la inspección técnica en sitio se constatan actos de vandalismo y afectación sobre la infraestructura semafórica: "
        f"{obs_clean} "
        "Dicha afectación impide la normal conmutación y operación de los flujos vehiculares y peatonales, "
        "vulnerando la seguridad vial de los usuarios de la vía y el patrimonio público del Distrito."
    )
    return narrativa


def formatear_datos_tecnicos(tecnicos_str: str) -> str:
    """Retorna bloque de texto formal con contacto de los técnicos."""
    if not tecnicos_str:
        return "Personal técnico de la Subsecretaría de Movilidad Sostenible y Seguridad Vial del Distrito de Cali."
    
    lineas = []
    partes = [t.strip().upper() for t in re.split(r'[,;/y]+', tecnicos_str) if t.strip()]
    for p in partes:
        data = TECNICOS_CONOCIDOS.get(p)
        if data:
            cc_str = f"Identificado con C.C. {data['cedula']}, " if data.get('cedula') else ""
            lineas.append(
                f"{data['nombre']}: {cc_str}contratista de la Subsecretaría de Movilidad Sostenible y Seguridad Vial, "
                f"equipo de semaforización. Celular: {data['celular']}  Correo: {data['email']}"
            )
        else:
            lineas.append(
                f"{p}: contratista adscrito al equipo interno de semaforización de la Subsecretaría de Movilidad Sostenible y Seguridad Vial. "
                f"Contacto institucional: movilidad@cali.gov.co"
            )
    return "\n\n".join(lineas)


def generar_denuncia_completa(ticket_data: Dict[str, Any]) -> Dict[str, Any]:
    """Ejecuta el ciclo de vida completo de generación, radicación y actualización."""
    creds = get_google_credentials()
    sheets_service = build('sheets', 'v4', credentials=creds)
    drive_service = build('drive', 'v3', credentials=creds)

    # 1. Determinar Consecutivo Oficial
    ultimo_num = obtener_ultimo_consecutivo(sheets_service)
    nuevo_consecutivo = ultimo_num + 1
    print(f"Consecutivo calculado: {nuevo_consecutivo} (último: {ultimo_num})")

    # 2. Metadatos del ticket
    qr = ticket_data.get('ticket_id') or ticket_data.get('numero_reporte', 'QR_SN')
    cruce = ticket_data.get('direccion', 'CRUCE_SN').strip()
    fecha_ini_str = ticket_data.get('fecha_inicio', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    try:
        dt_ini = datetime.strptime(fecha_ini_str, '%Y-%m-%d %H:%M:%S')
    except Exception:
        dt_ini = datetime.now()

    dia_mes_str = dt_ini.strftime('%m-%d')
    fecha_formal = f"{dt_ini.day} de {MESES_ES.get(dt_ini.month, 'mes')} del {dt_ini.year}"
    hora_formal = dt_ini.strftime('%I:%M:%S %p').lower().replace('am', 'a.m.').replace('pm', 'p.m.')
    tecnicos = ticket_data.get('tecnicos', 'Personal Técnico Movilidad')
    cuadrilla = ticket_data.get('cuadrilla', '')
    observaciones = ticket_data.get('observaciones_tecnicas', '')
    causa_completa = ticket_data.get('causa_completa', 'VANDALISMO')

    # Estimación de costo
    costo_str = "$ 3.000.000"
    if 'CONTROLADOR' in causa_completa.upper():
        costo_str = "$ 120.000.000"
    elif 'CÁMARA' in causa_completa.upper() or 'CAMARA' in causa_completa.upper():
        costo_str = "$ 1.800.000"

    # 3. Descargar Foto de la API
    fotos = ticket_data.get('fotos_procesadas', [])
    photo_path = None
    if fotos:
        foto_rel = fotos[0]
        foto_url = f"https://moviliadcaliits.com.co{foto_rel}" if foto_rel.startswith('/') else f"https://moviliadcaliits.com.co/{foto_rel}"
        photo_path = f"/tmp/{qr}_photo.jpeg"
        print(f"Descargando foto probatoria desde: {foto_url}...")
        try:
            r_img = requests.get(foto_url, timeout=15)
            if r_img.status_code == 200:
                with open(photo_path, 'wb') as f_img:
                    f_img.write(r_img.content)
                print(f"Foto descargada exitosamente en {photo_path}")
            else:
                photo_path = None
        except Exception as e:
            print(f"Error descargando foto: {e}")
            photo_path = None

    # 4. Cargar Plantilla Base y Adaptar Párrafos
    plantilla_path = asegurar_plantilla_base()
    doc = docx.Document(plantilla_path)

    # Pie de página
    footer_text = f"Consecutivo No. {nuevo_consecutivo}-del-{dt_ini.strftime('%d-%m-%Y')}"
    for s in doc.sections:
        if s.footer and s.footer.paragraphs:
            set_paragraph_text(s.footer.paragraphs[0], footer_text)

    # Parrafos clave
    set_paragraph_text(doc.paragraphs[16], f"Fecha de ocurrencia: \t{fecha_formal} ")
    set_paragraph_text(doc.paragraphs[17], f"Hora:\t\t\t{hora_formal} ")
    set_paragraph_text(doc.paragraphs[18], f"Dirección:\t\t\t {cruce}")

    p25_text = (
        f"El hallazgo se produjo a las {dt_ini.strftime('%H:%M')} horas del {dt_ini.day} de {MESES_ES.get(dt_ini.month)} de {dt_ini.year}, "
        f"por el equipo técnico integrado por {tecnicos.upper()}{' (móvil ' + cuadrilla + ')' if cuadrilla else ''}, "
        "adscrito al equipo interno de trabajo de semaforización de la Subsecretaría de Movilidad Sostenible y Seguridad Vial del Distrito de Cali."
    )
    set_paragraph_text(doc.paragraphs[25], p25_text)

    hechos_narrativa = estructurar_narrativa_hechos(observaciones, cruce)
    set_paragraph_text(doc.paragraphs[27], hechos_narrativa)

    set_paragraph_text(doc.paragraphs[31],
        f"R/ De la inspección ocular al sitio de los hechos en {cruce}, no se evidencia la presencia directa de cámaras de seguridad del sistema de videovigilancia pública."
    )

    set_paragraph_text(doc.paragraphs[43],
        "R/ No se cuenta con testigos presenciales del hurto. Se cuenta con la información de contacto del personal técnico que acudió al lugar de los hechos una vez acaecidos, cuyos datos se relacionan a continuación:"
    )

    set_paragraph_text(doc.paragraphs[45], formatear_datos_tecnicos(tecnicos))

    set_paragraph_text(doc.paragraphs[52],
        "Se registran fotos de los hechos (posterior) (se evidencia afectación, intervención ilícita y estado físico de la infraestructura semafórica):"
    )

    set_paragraph_text(doc.paragraphs[55],
        f". Foto: 1 donde se evidencia afectación y daños en la infraestructura semafórica del cruce {cruce} (Reporte {qr})."
    )

    set_paragraph_text(doc.paragraphs[57], "")

    set_paragraph_text(doc.paragraphs[67],
        f" Afectación y daños en elementos de control y potencia semafórica en la intersección {cruce}."
    )

    set_paragraph_text(doc.paragraphs[71],
        "Inutilización y daño deliberado a la red física semafórica de la ciudad de Cali. Manipulación indebida y sustracción de componentes que garantizan la regulación del tráfico vial."
    )

    set_paragraph_text(doc.paragraphs[76], f"-  daños en conductores/componentes de la intersección {cruce}")
    set_paragraph_text(doc.paragraphs[77], f"  -  afectación operativa registrada bajo reporte oficial {qr}")
    set_paragraph_text(doc.paragraphs[80], f"Valor/cuantía estimada: {costo_str}")

    # Reemplazo de Foto rId8
    if photo_path and os.path.exists(photo_path) and 'rId8' in doc.part.rels:
        with open(photo_path, 'rb') as f_blob:
            doc.part.rels['rId8'].target_part._blob = f_blob.read()
        print("Foto incrustada exitosamente en el documento.")

    output_filename = f"DENUNCIA {nuevo_consecutivo} 2026 - {dia_mes_str} {cruce}.docx"
    output_path = f"/tmp/{output_filename}"
    doc.save(output_path)
    print(f"Documento guardado localmente: {output_path}")

    # 5. Subir a Google Drive
    print(f"Subiendo a Google Drive en carpeta {DRIVE_FOLDER_DENUNCIAS}...")
    file_metadata = {
        'name': output_filename,
        'parents': [DRIVE_FOLDER_DENUNCIAS]
    }
    media = MediaFileUpload(
        output_path,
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
    print(f"¡Subido a Drive! ID: {file_id}")
    print(f"Enlace: {web_link}")

    # 6. Registrar fila en Google Sheets 'Registro Denuncia'
    hallazgo_sheet = f"{cruce} | {observaciones} | {cuadrilla} | {tecnicos}"
    new_row = [
        str(nuevo_consecutivo),
        dt_ini.strftime('%Y-%m-%d'),
        hora_formal,
        tecnicos,
        hallazgo_sheet,
        qr,
        cruce,
        '',
        costo_str,
        datetime.now().strftime('%d/%m/%Y'),
        '',
        ''
    ]
    print("Registrando fila en 'Registro Denuncia'...")
    sheets_service.spreadsheets().values().append(
        spreadsheetId=SPREADSHEET_ID,
        range="'Registro Denuncia'!A:L",
        valueInputOption='USER_ENTERED',
        insertDataOption='INSERT_ROWS',
        body={'values': [new_row]}
    ).execute()
    print("Fila añadida a Google Sheets.")

    # 7. Actualizar Informe Ejecutivo (Sheets) y Compilar PDF
    print("Actualizando Informe Ejecutivo en Google Sheets...")
    import subprocess
    try:
        subprocess.run(["python3", "/root/hermes-agent/update_report.py"], check=True, timeout=30)
    except Exception as e:
        print(f"Aviso actualizando informe: {e}")

    print("Compilando PDF institucional...")
    pdf_path = "/tmp/informe_ejecutivo_vandalismo_cali.pdf"
    try:
        subprocess.run(["python3", "/root/hermes-agent/CARTUCHOS_TRABAJO/movilidad_cali/herramientas/generar_informe_ejecutivo_pdf.py"], check=True, timeout=45)
    except Exception as e:
        print(f"Aviso compilando PDF: {e}")

    # 8. Guardar en Segundo Cerebro (Obsidian) y Bitácora
    try:
        os.makedirs(DIRECTORIO_ENTREGAS, exist_ok=True)
        import shutil
        shutil.copy(output_path, os.path.join(DIRECTORIO_ENTREGAS, output_filename))
        if os.path.exists(pdf_path):
            shutil.copy(pdf_path, os.path.join(DIRECTORIO_ENTREGAS, f"Informe_Ejecutivo_Vandalismo_{datetime.now().strftime('%Y-%m-%d')}.pdf"))
        
        # Registrar en el diario
        titulo_diario = f"Radicación Denuncia {nuevo_consecutivo} ({cruce})"
        cuerpo_diario = (
            f"Se estructuró y generó la DENUNCIA {nuevo_consecutivo} para el cruce {cruce} (Reporte {qr}). "
            f"Archivo oficial subido a Google Drive: {web_link}. "
            f"Base de datos de vandalismo e Informe Ejecutivo actualizados a {nuevo_consecutivo} denuncias."
        )
        subprocess.run(["python3", "/root/hermes-agent/registrar_diario.py", titulo_diario, cuerpo_diario], check=True, timeout=25)
    except Exception as e:
        print(f"Aviso guardando en Obsidian / Bitácora: {e}")

    return {
        "consecutivo": nuevo_consecutivo,
        "cruce": cruce,
        "qr": qr,
        "drive_id": file_id,
        "drive_link": web_link,
        "output_filename": output_filename
    }


def main():
    parser = argparse.ArgumentParser(description="Generador automatizado de denuncias por vandalismo.")
    parser.add_argument("--qr", help="Código QR o número de reporte a denunciar")
    parser.add_argument("--cruce", help="Intersección o dirección a denunciar")
    parser.add_argument("--pendientes", action="store_true", help="Listar casos candidatos con evidencia probatoria")
    args = parser.parse_args()

    if args.pendientes:
        candidatos = listar_casos_pendientes()
        if not candidatos:
            print("No se encontraron casos pendientes con evidencia completa en el período actual.")
            return
        print(f"\n🚨 Se encontraron {len(candidatos)} casos candidatos listos para radicar:")
        for i, c in enumerate(candidatos, 1):
            qr = c.get('ticket_id') or c.get('numero_reporte', '')
            cruce = c.get('direccion', 'S/D')
            fecha = c.get('fecha_inicio', '')
            tec = c.get('tecnicos', '')
            fotos = len(c.get('fotos_procesadas', []))
            print(f" {i}. [{cruce}] QR: {qr} | Fecha: {fecha} | Fotos: {fotos} | Técnico: {tec}")
        return

    criterio = args.qr or args.cruce
    if not criterio:
        print("Error: Debe especificar --qr <QR>, --cruce <CRUCE> o usar --pendientes.")
        sys.exit(1)

    ticket = buscar_ticket(criterio)
    if not ticket:
        print(f"Error: No se encontró ningún ticket que coincida con '{criterio}'.")
        sys.exit(1)

    res = generar_denuncia_completa(ticket)
    print("\n✅ ¡DENUNCIA PROCESADA CON ÉXITO!")
    print(f"• Consecutivo: No. {res['consecutivo']}")
    print(f"• Cruce: {res['cruce']}")
    print(f"• QR: {res['qr']}")
    print(f"• Enlace Google Drive: {res['drive_link']}")


if __name__ == '__main__':
    main()
