import csv
import sys
import os
import json
import sqlite3
from datetime import datetime
from google.oauth2.credentials import Credentials
import googleapiclient.discovery

TOKEN_PATH = '/root/.hermes/google_token.json'
SPREADSHEET_ID = '1xLPLhhp3LUOQNp-QBoG0-r6UcGgBVwquGqCd0DFZxwg'
DB_PATH = '/root/hermes-agent/inventario_ssi.db'

def get_sheets_service():
    creds = Credentials.from_authorized_user_file(TOKEN_PATH)
    return googleapiclient.discovery.build('sheets', 'v4', credentials=creds)

def init_db(conn):
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS scala_incidentes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT,
            interseccion TEXT,
            tipo_falla TEXT,
            fecha_inicio TEXT,
            fecha_fin TEXT,
            duracion_horas REAL,
            estado_ticket TEXT,
            ultimo_diagnostico TEXT
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS scala_telemetria_historico (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha_reporte TEXT,
            codigo TEXT,
            interseccion TEXT,
            estado_scala TEXT,
            comunicacion TEXT,
            motivo_comms TEXT,
            modo_control TEXT,
            programa TEXT,
            fabricante TEXT,
            tipo_regulador TEXT,
            diagnostico_crudo TEXT
        )
    ''')
    conn.commit()

def clasificar_registro(r):
    estado_scala = r[0].strip()
    codigo = r[1].strip()
    interseccion = r[2].strip()
    programa = r[3].strip()
    nivel_ctrl = r[4].strip()
    metodo = r[5].strip()
    modo = r[6].strip()
    fabricante = r[7].strip()
    tipo_reg = r[8].strip()

    # 1. Conectividad
    if estado_scala == 'Desconocido' or not modo:
        comunicacion = 'DESCONECTADO'
        motivo_comms = 'Sin telemetría / Timeout con Central'
    elif any(k in modo.lower() for k in ['diferencia de tiempo a la central: desconocida', 'fuente de tiempo activo: desconocido']):
        comunicacion = 'DESCONECTADO'
        motivo_comms = 'Pérdida de enlace (Sincronismo desconocido)'
    else:
        comunicacion = 'CONECTADO'
        motivo_comms = 'Enlace y sincronismo activos'

    # 2. Modo de Control
    if 'programa local' in modo.lower() or estado_scala == 'Local':
        control = 'LOCAL'
    elif 'manual' in nivel_ctrl.lower() or estado_scala == 'Manual' or 'interruptor manual' in modo.lower():
        control = 'MANUAL'
    elif 'fechas de centro de control' in nivel_ctrl.lower() or 'comandos de conmutacion centrales' in modo.lower():
        control = 'CENTRALIZADO'
    else:
        control = 'OTRO'

    # 3. Estado Operativo / Salud
    if estado_scala in ['Alarma', 'Error']:
        if any(k in modo.lower() for k in ['apagado', 'oscuro']):
            salud = 'ALARMA: APAGADO / OSCURO'
        elif 'por defecto' in modo.lower():
            salud = 'ALARMA: DEFECTO / FALLA'
        else:
            salud = f'ALARMA: {estado_scala.upper()}'
    elif comunicacion == 'DESCONECTADO':
        salud = 'SIN COMUNICACIÓN'
    elif estado_scala == 'Advertencia':
        salud = 'ADVERTENCIA'
    else:
        salud = 'OPERATIVO NORMAL'

    return {
        'codigo': codigo,
        'interseccion': interseccion,
        'estado_scala': estado_scala,
        'comunicacion': comunicacion,
        'motivo_comms': motivo_comms,
        'salud_operativa': salud,
        'modo_control': control,
        'programa': programa,
        'fabricante': fabricante,
        'tipo_regulador': tipo_reg,
        'diagnostico_crudo': modo
    }

def procesar_archivo(ruta_csv, fecha_hora_str=None):
    if not fecha_hora_str:
        fecha_hora_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    with open(ruta_csv, mode='r', encoding='utf-8', errors='replace') as f:
        reader = csv.reader(f, delimiter=';')
        headers = next(reader)
        raw_rows = [r for r in reader if r]

    registros = [clasificar_registro(r) for r in raw_rows]

    conn = sqlite3.connect(DB_PATH)
    init_db(conn)
    cur = conn.cursor()

    # Guardar en histórico de mediciones
    for reg in registros:
        cur.execute('''
            INSERT INTO scala_telemetria_historico 
            (fecha_reporte, codigo, interseccion, estado_scala, comunicacion, motivo_comms, modo_control, programa, fabricante, tipo_regulador, diagnostico_crudo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            fecha_hora_str, reg['codigo'], reg['interseccion'], reg['estado_scala'], reg['comunicacion'],
            reg['motivo_comms'], reg['modo_control'], reg['programa'], reg['fabricante'], reg['tipo_regulador'],
            reg['diagnostico_crudo']
        ))

    # Trazabilidad de incidentes de desconexión
    cur.execute("SELECT id, codigo, fecha_inicio FROM scala_incidentes WHERE estado_ticket = 'ABIERTO'")
    abiertos = {row[1]: (row[0], row[2]) for row in cur.fetchall()}

    for reg in registros:
        cod = reg['codigo']
        if reg['comunicacion'] == 'DESCONECTADO':
            if cod not in abiertos:
                cur.execute('''
                    INSERT INTO scala_incidentes (codigo, interseccion, tipo_falla, fecha_inicio, estado_ticket, ultimo_diagnostico)
                    VALUES (?, ?, ?, ?, 'ABIERTO', ?)
                ''', (cod, reg['interseccion'], 'PÉRDIDA DE COMUNICACIÓN', fecha_hora_str, reg['motivo_comms']))
            else:
                cur.execute("UPDATE scala_incidentes SET ultimo_diagnostico = ? WHERE id = ?", (reg['motivo_comms'], abiertos[cod][0]))
        else:
            if cod in abiertos:
                inc_id, f_ini = abiertos[cod]
                f_inicio_dt = datetime.strptime(f_ini, '%Y-%m-%d %H:%M:%S')
                f_fin_dt = datetime.strptime(fecha_hora_str, '%Y-%m-%d %H:%M:%S')
                duracion_horas = round((f_fin_dt - f_inicio_dt).total_seconds() / 3600.0, 2)
                cur.execute('''
                    UPDATE scala_incidentes 
                    SET fecha_fin = ?, duracion_horas = ?, estado_ticket = 'RESTABLECIDO'
                    WHERE id = ?
                ''', (fecha_hora_str, duracion_horas, inc_id))

    conn.commit()

    # Cargar en Google Sheets
    service = get_sheets_service()

    # 1. Pestaña: Estado Actual
    valores_actual = [[
        "#", "Código", "Intersección / Dirección", "Estado Conexión (Filtro)", "Causa Técnica Conexión", 
        "Salud Operativa (Filtro)", "Modo de Control (Filtro)", "Programa", "Fabricante", "Tipo Regulador", 
        "Última Actualización", "Diagnóstico Completo SCALA"
    ]]
    for idx, reg in enumerate(registros, start=1):
        valores_actual.append([
            str(idx),
            reg['codigo'],
            reg['interseccion'],
            reg['comunicacion'],
            reg['motivo_comms'],
            reg['salud_operativa'],
            reg['modo_control'],
            reg['programa'],
            reg['fabricante'],
            reg['tipo_regulador'],
            fecha_hora_str,
            reg['diagnostico_crudo']
        ])

    service.spreadsheets().values().update(
        spreadsheetId=SPREADSHEET_ID,
        range="'Estado Actual'!A1:L",
        valueInputOption='RAW',
        body={'values': valores_actual}
    ).execute()

    # 2. Pestaña: Incidentes y Trazabilidad
    cur.execute('''
        SELECT id, codigo, interseccion, tipo_falla, fecha_inicio, IFNULL(fecha_fin, 'EN CURSO'), 
               IFNULL(duracion_horas, '-'), estado_ticket, ultimo_diagnostico 
        FROM scala_incidentes ORDER BY id DESC
    ''')
    filas_incidentes = cur.fetchall()

    valores_incidentes = [[
        "ID Incidente", "Código Cruce", "Intersección", "Tipo de Evento", "Fecha/Hora Reporte Falla", 
        "Fecha/Hora Restablecimiento", "Tiempo Fuera (Horas)", "Estado Ticket (Filtro)", "Último Diagnóstico"
    ]]
    for f in filas_incidentes:
        valores_incidentes.append([str(x) for x in f])

    service.spreadsheets().values().update(
        spreadsheetId=SPREADSHEET_ID,
        range="'Incidentes y Trazabilidad'!A1:I",
        valueInputOption='RAW',
        body={'values': valores_incidentes}
    ).execute()

    # 3. Pestaña: Histórico Diario (Snapshot)
    conectadas_cnt = sum(1 for r in registros if r['comunicacion'] == 'CONECTADO')
    desconectadas_cnt = sum(1 for r in registros if r['comunicacion'] == 'DESCONECTADO')
    alarmas_cnt = sum(1 for r in registros if 'ALARMA' in r['salud_operativa'])
    manuales_cnt = sum(1 for r in registros if r['modo_control'] == 'MANUAL')
    locales_cnt = sum(1 for r in registros if r['modo_control'] == 'LOCAL')

    res_h = service.spreadsheets().values().get(spreadsheetId=SPREADSHEET_ID, range="'Histórico Diario'!A1:I1").execute()
    if 'values' not in res_h or not res_h['values']:
        encabezado_hist = [[
            "Fecha/Hora Snapshot", "Total Cruces", "Conectadas", "% Conectadas", 
            "Desconectadas", "% Desconectadas", "Alarmas Críticas", "En Manual", "En Local"
        ]]
        service.spreadsheets().values().update(
            spreadsheetId=SPREADSHEET_ID, range="'Histórico Diario'!A1:I1", valueInputOption='RAW', body={'values': encabezado_hist}
        ).execute()

    valores_hist_resumen = [[
        fecha_hora_str, len(registros), conectadas_cnt, f"{(conectadas_cnt*100/len(registros)):.1f}%",
        desconectadas_cnt, f"{(desconectadas_cnt*100/len(registros)):.1f}%", alarmas_cnt, manuales_cnt, locales_cnt
    ]]

    service.spreadsheets().values().append(
        spreadsheetId=SPREADSHEET_ID,
        range="'Histórico Diario'!A2",
        valueInputOption='RAW',
        insertDataOption='INSERT_ROWS',
        body={'values': valores_hist_resumen}
    ).execute()

    conn.close()

    return {
        'total': len(registros),
        'conectadas': conectadas_cnt,
        'desconectadas': desconectadas_cnt,
        'alarmas': alarmas_cnt,
        'manuales': manuales_cnt,
        'locales': locales_cnt
    }

if __name__ == '__main__':
    ruta = sys.argv[1] if len(sys.argv) > 1 else '/root/.hermes/cache/documents/doc_9371b40cfed7_Export_NodeList(1).csv'
    res = procesar_archivo(ruta)
    print(f"PROCESAMIENTO COMPLETADO EXITOSAMENTE:")
    print(f"Total: {res['total']} | Conectadas: {res['conectadas']} ({res['conectadas']*100/res['total']:.1f}%) | Desconectadas: {res['desconectadas']} ({res['desconectadas']*100/res['total']:.1f}%) | Alarmas: {res['alarmas']}")
