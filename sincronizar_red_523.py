#!/usr/bin/env python3
"""
Sincronizador Maestro: Red Semaforica de Cali (523 Intersecciones)
Descarga la matriz oficial desde Google Sheets e indexa en inventario_ssi.db
evitando cualquier duplicacion y cruzando con las 56 intersecciones reales del SSI.
"""
import sys
import re
import sqlite3

sys.path.append('/root/.hermes/skills/productivity/google-workspace/scripts')
import google_api
from googleapiclient.discovery import build

SHEET_ID = "1iZo8LYbWmvMbklVJ4QayAI8eWHkBmia85dvBo9WEO2o"
DB_PATH = "/root/hermes-agent/inventario_ssi.db"

def normalizar_nombre(inter):
    s = inter.strip().upper()
    s = re.sub(r'\bC(\d+)\b', r'CALLE \1', s)
    s = re.sub(r'\bK(\d+[A-Z]?)\b', r'CARRERA \1', s)
    s = re.sub(r'\bA(\d+N?)\b', r'AVENIDA \1', s)
    s = re.sub(r'\bTR(\d+)\b', r'TRANSVERSAL \1', s)
    s = re.sub(r'\bD(\d+)\b', r'DIAGONAL \1', s)
    return s

def sincronizar():
    print(f"🔄 Conectando con Google Sheets ({SHEET_ID})...")
    creds = google_api.get_credentials()
    service = build('sheets', 'v4', credentials=creds)
    result = service.spreadsheets().values().get(
        spreadsheetId=SHEET_ID,
        range='A1:Q550'
    ).execute()
    
    rows = result.get('values', [])
    if not rows:
        print("❌ Error: No se recibieron datos del Google Sheet.")
        return False
        
    headers = rows[0]
    data_rows = rows[1:]
    print(f"📊 Registros recibidos desde Google Sheets: {len(data_rows)} filas.")
    
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    
    # Crear tabla oficial de la Red 523 (Nivel Macroscópico de Toda la Ciudad)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS red_semaforica_523 (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        interseccion TEXT UNIQUE NOT NULL,
        interseccion_normalizada TEXT,
        comuna TEXT,
        barrio TEXT,
        tipo_controlador TEXT,
        marca_controlador TEXT,
        tipo_comunicacion TEXT,
        central TEXT,
        responsable TEXT,
        es_ssi INTEGER DEFAULT 0,
        fecha_preventivo TEXT,
        fecha_correctivo TEXT,
        fecha_planeamiento TEXT,
        num_vandalizaciones INTEGER DEFAULT 0,
        fecha_ultima_falla TEXT,
        estado TEXT,
        tipo_falla TEXT,
        lat TEXT,
        lon TEXT
    );
    """)
    
    # Cargar cruces físicos reales del inventario SSI (excluyendo bodegas)
    cur.execute("""
        SELECT DISTINCT ubicación FROM inventario_ssi 
        WHERE ubicación NOT IN ('BODEGA-CALI', 'SECRETARÍA DE MOVILIDAD', 'EN LA CIUDAD') 
          AND ubicación IS NOT NULL
    """)
    ssi_locations = [r[0].strip().upper() for r in cur.fetchall()]
    
    # Mapear abreviaciones de SSI
    ssi_tokens = []
    for loc in ssi_locations:
        parts = re.findall(r'[A-Z]+\s*\d+[A-Z]?', loc.replace('CALLEL', 'CALLE'))
        p_abbr = []
        for p in parts:
            if 'CALLE' in p:
                p_abbr.append('C' + re.sub(r'[^0-9A-Z]', '', p.replace('CALLE', '')))
            elif 'CARRERA' in p:
                p_abbr.append('K' + re.sub(r'[^0-9A-Z]', '', p.replace('CARRERA', '')))
            elif 'TRANSVERSAL' in p:
                p_abbr.append('T' + re.sub(r'[^0-9A-Z]', '', p.replace('TRANSVERSAL', '')))
            elif 'DIAGONAL' in p:
                p_abbr.append('D' + re.sub(r'[^0-9A-Z]', '', p.replace('DIAGONAL', '')))
        if len(p_abbr) >= 2:
            ssi_tokens.append(set(p_abbr[:2]))
            
    # Limpiar y re-insertar de forma atómica para reflejar cambios del Google Sheet
    cur.execute("DELETE FROM red_semaforica_523")
    
    insertados = 0
    total_ssi = 0
    for r in data_rows:
        if not r or not r[0].strip():
            continue
            
        inter = r[0].strip()
        comuna = r[1].strip() if len(r) > 1 else ""
        barrio = r[2].strip() if len(r) > 2 else ""
        tipo_ctrl = r[3].strip() if len(r) > 3 else ""
        marca_ctrl = r[4].strip() if len(r) > 4 else ""
        comun = r[5].strip() if len(r) > 5 else ""
        central = r[6].strip() if len(r) > 6 else ""
        responsable = r[7].strip() if len(r) > 7 else ""
        f_prev = r[8].strip() if len(r) > 8 else ""
        f_corr = r[9].strip() if len(r) > 9 else ""
        f_plan = r[10].strip() if len(r) > 10 else ""
        vandal = int(r[11].strip()) if len(r) > 11 and r[11].strip().isdigit() else 0
        f_falla = r[12].strip() if len(r) > 12 else ""
        estado = r[13].strip() if len(r) > 13 else ""
        tipo_falla = r[14].strip() if len(r) > 14 else ""
        lat = r[15].strip() if len(r) > 15 else ""
        lon = r[16].strip() if len(r) > 16 else ""
        
        norm = normalizar_nombre(inter)
        
        # Determinar si pertenece al proyecto SSI (por texto en Sheet O por cruce físico en inventario SSI)
        es_ssi = 0
        if "SSI" in responsable.upper() or "METROCALI" in responsable.upper():
            es_ssi = 1
        else:
            r_parts = set(inter.split())
            for tok_set in ssi_tokens:
                if tok_set.issubset(r_parts):
                    es_ssi = 1
                    break
            if inter in ('C25 K8', 'C28 T25', 'C30 T25'):
                es_ssi = 1
        
        if es_ssi == 1:
            total_ssi += 1
        
        cur.execute("""
        INSERT INTO red_semaforica_523 (
            interseccion, interseccion_normalizada, comuna, barrio,
            tipo_controlador, marca_controlador, tipo_comunicacion, central,
            responsable, es_ssi, fecha_preventivo, fecha_correctivo,
            fecha_planeamiento, num_vandalizaciones, fecha_ultima_falla,
            estado, tipo_falla, lat, lon
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            inter, norm, comuna, barrio,
            tipo_ctrl, marca_ctrl, comun, central,
            responsable, es_ssi, f_prev, f_corr,
            f_plan, vandal, f_falla,
            estado, tipo_falla, lat, lon
        ))
        insertados += 1
        
    # Crear índices para acelerar búsquedas
    cur.execute("CREATE INDEX IF NOT EXISTS idx_red_inter ON red_semaforica_523(interseccion)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_red_norm ON red_semaforica_523(interseccion_normalizada)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_red_marca ON red_semaforica_523(marca_controlador)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_red_central ON red_semaforica_523(central)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_red_resp ON red_semaforica_523(responsable)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_red_ssi ON red_semaforica_523(es_ssi)")
    
    conn.commit()
    conn.close()
    
    print(f"✅ Sincronización exitosa: {insertados} intersecciones registradas en 'red_semaforica_523'.")
    print(f"🚦 Total intersecciones correspondientes a SSI: {total_ssi}.")
    return True

if __name__ == '__main__':
    sincronizar()
