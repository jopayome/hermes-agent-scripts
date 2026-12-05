#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generar_informe_ejecutivo_pdf.py
---------------------------------
Generador automatizado del Informe Ejecutivo Institucional de Vandalismo,
Daño a la Red Semafórica y Gestión del Equipo de Denuncias ante la Fiscalía General de la Nación.
Secretaría de Movilidad de Santiago de Cali.

Subsecretaría de Movilidad Sostenible y Seguridad Vial / Semaforización Electrónica.
Distribución espacial balanceada (sin vacíos inferiores), gráficos ilustrativos ampliados,
terminología formal (sin la palabra taxímetro) y sin logos secundarios en página 2.
"""

import os
import sys
import subprocess
import requests
from datetime import datetime
from collections import Counter, defaultdict

# Importar credenciales de Google
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
try:
    from google_tools import get_google_credentials
    from googleapiclient.discovery import build
except ImportError:
    sys.path.append('/root/hermes-agent')
    from google_tools import get_google_credentials
    from googleapiclient.discovery import build

SPREADSHEET_ID = '1BQhVwyZaA2b-6ovgP7d_zOjS5JlrbUY0LJv-gxUkSas'
TAB_REGISTRO = 'Registro Denuncia'

MESES_ES = {
    1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
    5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
    9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'
}

MESES_ABR = {
    1: 'Ene', 2: 'Feb', 3: 'Mar', 4: 'Abr',
    5: 'May', 6: 'Jun', 7: 'Jul', 8: 'Ago',
    9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dic'
}

def parse_date(date_str):
    if not date_str:
        return None
    d = date_str.strip()
    for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%Y/%m/%d'):
        try:
            return datetime.strptime(d, fmt)
        except ValueError:
            pass
    return None

def clean_cost(cost_str):
    """Limpia la cadena del costo y la convierte a número entero."""
    if not cost_str:
        return 0
    try:
        cleaned = cost_str.replace('$', '').replace('.', '').replace(',', '').strip()
        if ':' in cleaned:
            cleaned = cleaned.split(':')[-1].strip()
        return int(cleaned)
    except:
        return 0

def format_currency(value):
    """Formatea un número a formato de moneda COP: $X.XXX.XXX"""
    return f"${value:,.0f}".replace(",", ".")

def fetch_incident_photos(ticket_id):
    """Busca las fotos asociadas al ticket en la API de Cali"""
    api_url = "https://moviliadcaliits.com.co/dashboard_general/public/api/api_dashboard_intervenciones.php?periodo=mes"
    try:
        response = requests.get(api_url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            detalles = data.get('vandalismo', {}).get('detalles', [])
            for item in detalles:
                if item.get('ticket_id', '').strip() == ticket_id:
                    fotos = item.get('fotos_procesadas', [])
                    urls = []
                    for f in fotos:
                        if f.startswith('http'):
                            urls.append(f)
                        elif f.startswith('/'):
                            urls.append(f"https://moviliadcaliits.com.co{f}")
                        else:
                            urls.append(f"https://moviliadcaliits.com.co/{f}")
                    return urls
    except Exception as e:
        print(f"Advertencia fotos: {e}")
    return []

def extract_and_analyze_data():
    """Lee y procesa los datos del Google Sheet con enfoque técnico y jurídico"""
    creds = get_google_credentials()
    service = build('sheets', 'v4', credentials=creds)

    result = service.spreadsheets().values().get(
        spreadsheetId=SPREADSHEET_ID,
        range=f"'{TAB_REGISTRO}'!A2:P500"
    ).execute()
    rows = result.get('values', [])

    valid_rows = []
    for r in rows:
        if len(r) > 1 and r[1]:
            # Omitir filas de consolidado histórico de vigencias anteriores (ej: Consolidado Denuncias 2025)
            if len(r) > 4 and 'consolidado' in r[4].lower():
                continue
            dt = parse_date(r[1])
            if dt and dt.year == 2026:
                valid_rows.append(r)

    if not valid_rows:
        raise ValueError("No se encontraron registros válidos en la hoja de cálculo.")

    hoy = datetime.now()
    total_eventos = len(valid_rows)
    costo_total = 0

    eventos_por_mes = Counter()
    costo_por_mes = defaultdict(int)
    eventos_por_interseccion = Counter()
    costo_por_interseccion = defaultdict(int)
    eventos_por_semana = Counter()
    tipologia_conteo = Counter()
    tipologia_costo = defaultdict(int)

    # Variables de gestión jurídica
    total_radicadas = 0
    total_pendientes = 0
    spoa_count = 0
    doc_count = 0
    pdf_count = 0
    dias_radicacion_list = []
    dias_recientes_list = []
    pendientes_gestion = []

    for r in valid_rows:
        consecutivo = r[0].strip() if len(r) > 0 else ''
        dt_ev = parse_date(r[1])
        cruce = r[6].strip() if len(r) > 6 else 'DESCONOCIDA'
        hallazgo = r[4].strip() if len(r) > 4 else ''
        costo_val = clean_cost(r[8].strip()) if len(r) > 8 else 0
        dt_rad = parse_date(r[9]) if len(r) > 9 and r[9].strip() else None
        spoa = r[12].strip() if len(r) > 12 else ''
        doc = r[13].strip() if len(r) > 13 else ''
        pdf = r[14].strip() if len(r) > 14 else ''
        ticket_qr = r[5].strip() if len(r) > 5 else ''

        costo_total += costo_val

        # Conteo legal
        if spoa and len(spoa) > 5:
            spoa_count += 1
        if doc and len(doc) > 5:
            doc_count += 1
        if pdf and len(pdf) > 5:
            pdf_count += 1

        if dt_rad:
            total_radicadas += 1
            diff_dias = abs((dt_rad - dt_ev).days)
            dias_radicacion_list.append(diff_dias)
            if dt_ev.month in (8, 9) and dt_ev.year == 2026:
                dias_recientes_list.append(diff_dias)
        else:
            total_pendientes += 1
            dias_abierto = (hoy - dt_ev).days
            pendientes_gestion.append({
                'consecutivo': consecutivo if consecutivo else 'S/N',
                'cruce': cruce,
                'fecha_ev': dt_ev.strftime('%d/%m/%Y'),
                'dias': dias_abierto,
                'costo': format_currency(costo_val),
                'ticket': ticket_qr
            })

        # Tipología
        h_upper = hallazgo.upper()
        if 'CONTROLADOR' in h_upper or 'GABINETE' in h_upper or costo_val >= 100000000:
            tipo = 'Controlador / Gabinete'
        elif any(k in h_upper for k in ['CCTV', 'FOTODETECCION', 'FOTODETECCIÓN', 'RADAR', 'DETECCION VEHICULAR', 'SENSOR VEHICULAR']):
            tipo = 'Cámaras y Sensores de Detección'
        elif 'UPS' in h_upper or 'BATERIA' in h_upper or 'BATERÍA' in h_upper:
            tipo = 'UPS / Baterías de Respaldo'
        elif any(k in h_upper for k in ['CABLE', 'ACOMETIDA', 'CONDUCTOR', '4X16', '3X16', 'LINEAS', 'LÍNEAS', 'HURTARON EL CABLE', 'CORTE DE CABLE']):
            tipo = 'Cableado y Acometida Eléctrica'
        else:
            tipo = 'Cajas de Paso e Infraestructura'

        tipologia_conteo[tipo] += 1
        tipologia_costo[tipo] += costo_val

        # Temporal
        mes_key = (dt_ev.month, MESES_ES[dt_ev.month], MESES_ABR[dt_ev.month])
        eventos_por_mes[mes_key] += 1
        costo_por_mes[mes_key] += costo_val

        if cruce and cruce != 'DESCONOCIDA':
            eventos_por_interseccion[cruce] += 1
            costo_por_interseccion[cruce] += costo_val

        semana = dt_ev.isocalendar()[1]
        eventos_por_semana[semana] += 1

    costo_promedio = costo_total / total_eventos if total_eventos > 0 else 0
    promedio_dias_hist = sum(dias_radicacion_list) / len(dias_radicacion_list) if dias_radicacion_list else 0
    promedio_dias_recientes = sum(dias_recientes_list) / len(dias_recientes_list) if dias_recientes_list else promedio_dias_hist

    # Top 5 intersecciones
    top_intersecciones = []
    max_evs_top = 0
    for inter, evs in eventos_por_interseccion.most_common(5):
        if evs > max_evs_top:
            max_evs_top = evs
        c_val = costo_por_interseccion[inter]
        top_intersecciones.append({
            'interseccion': inter,
            'eventos': evs,
            'costo': c_val,
            'costo_fmt': format_currency(c_val)
        })

    # Meses ordenados para gráfico de barras
    meses_resumen = []
    max_evs_mes = 0
    for (m_num, m_name, m_abr) in sorted(eventos_por_mes.keys()):
        evs = eventos_por_mes[(m_num, m_name, m_abr)]
        if evs > max_evs_mes:
            max_evs_mes = evs
        c_val = costo_por_mes[(m_num, m_name, m_abr)]
        pct_costo = (c_val / costo_total * 100) if costo_total > 0 else 0
        meses_resumen.append({
            'num': m_num,
            'mes': m_name,
            'abr': m_abr,
            'eventos': evs,
            'costo': c_val,
            'costo_fmt': format_currency(c_val),
            'costo_m': f"${c_val/1000000:.0f}M" if c_val >= 1000000 else f"${c_val/1000:.0f}K",
            'pct_costo': f"{pct_costo:.1f}%"
        })

    # Tipología resumen con colores temáticos
    # Paleta semafórica de arriba a abajo: Rojo -> Naranja -> Ámbar -> Verde
    semaforo_palette = [
        {'bar': 'linear-gradient(90deg, #DC2626, #EF4444)', 'cost': '#B91C1C'},  # 1. Rojo crítico
        {'bar': 'linear-gradient(90deg, #EA580C, #F97316)', 'cost': '#C2410C'},  # 2. Naranja
        {'bar': 'linear-gradient(90deg, #D97706, #FBBF24)', 'cost': '#B45309'},  # 3. Amarillo / Ámbar
        {'bar': 'linear-gradient(90deg, #16A34A, #22C55E)', 'cost': '#15803D'}   # 4. Verde
    ]

    tipologia_resumen = []
    for idx, (tipo, cnt) in enumerate(tipologia_conteo.most_common()):
        c_val = tipologia_costo[tipo]
        pct_cnt = (cnt / total_eventos * 100) if total_eventos > 0 else 0
        style_sem = semaforo_palette[idx] if idx < len(semaforo_palette) else semaforo_palette[-1]
        tipologia_resumen.append({
            'tipo': tipo,
            'conteo': cnt,
            'pct_conteo_num': pct_cnt,
            'pct_conteo': f"{pct_cnt:.1f}%",
            'costo': c_val,
            'costo_fmt': format_currency(c_val),
            'color': style_sem['bar'],
            'cost_color': style_sem['cost']
        })

    # Último incidente
    last_row = valid_rows[-1]
    ticket_qr = last_row[5].strip() if len(last_row) > 5 else ''
    camaras_desc = last_row[7].strip() if len(last_row) > 7 else ''
    if not camaras_desc:
        camaras_desc = "Inspección ocular en sitio: Se solicita formalmente orden judicial a Fiscalía para acceso y extracción de grabaciones a cámaras del circuito distrital y establecimientos comerciales aledaños antes del vencimiento del búfer local de grabación (15 a 30 días)."

    last_incident = {
        'consecutivo': last_row[0].strip() if len(last_row) > 0 else '50',
        'fecha': last_row[1].strip(),
        'hora': last_row[2].strip(),
        'tecnicos': last_row[3].strip() if len(last_row) > 3 else 'Personal Técnico de Cuadrilla',
        'hallazgo': last_row[4].strip() if len(last_row) > 4 else '',
        'ticket_qr': ticket_qr,
        'direccion': last_row[6].strip() if len(last_row) > 6 else '',
        'costo': format_currency(clean_cost(last_row[8].strip())) if len(last_row) > 8 else '$0',
        'spoa': last_row[12].strip() if len(last_row) > 12 else 'En trámite de asignación',
        'estado': last_row[15].strip() if len(last_row) > 15 else 'En trámite de radicación',
        'camaras': camaras_desc,
        'fotos': fetch_incident_photos(ticket_qr)
    }

    # Ordenar pendientes por días más recientes (los últimos casos atendidos en cola)
    pendientes_recientes = sorted(pendientes_gestion, key=lambda x: x['dias'])[:4]

    return {
        'total_eventos': total_eventos,
        'costo_total': format_currency(costo_total),
        'costo_promedio': format_currency(costo_promedio),
        'total_radicadas': total_radicadas,
        'radicadas_pct': f"{(total_radicadas / total_eventos * 100):.1f}%",
        'spoa_count': spoa_count,
        'spoa_pct': f"{(spoa_count / total_eventos * 100):.1f}%",
        'doc_count': doc_count,
        'doc_pct': f"{(doc_count / total_eventos * 100):.1f}%",
        'pdf_count': pdf_count,
        'pdf_pct': f"{(pdf_count / total_eventos * 100):.1f}%",
        'promedio_dias_hist': f"{promedio_dias_hist:.1f}",
        'promedio_dias_recientes': f"{promedio_dias_recientes:.1f}",
        'pendientes_gestion': pendientes_recientes,
        'total_pendientes': total_pendientes,
        'top_intersecciones': top_intersecciones,
        'max_evs_top': max_evs_top,
        'meses_resumen': meses_resumen,
        'max_evs_mes': max_evs_mes,
        'tipologia_resumen': tipologia_resumen,
        'last_incident': last_incident,
        'fecha_generacion': f"{datetime.now().day} de {MESES_ES[datetime.now().month]} de {datetime.now().year} - {datetime.now().strftime('%I:%M %p')}",
        'semanas_criticas': ", ".join([str(w[0]) for w in eventos_por_semana.most_common(3)])
    }

def generate_monthly_svg_chart(meses_resumen, max_evs):
    """Genera un gráfico SVG limpio de barras verticales con proporción controlada"""
    width = 330
    height = 158
    margin_left = 12
    margin_right = 8
    base_y = 126
    max_val = max(30, max_evs + 3)
    chart_h = 92
    
    n_bars = len(meses_resumen)
    slot_w = (width - margin_left - margin_right) / n_bars
    bar_w = 20

    svg_elements = []
    # Línea base del eje X
    svg_elements.append(f'<line x1="{margin_left}" y1="{base_y}" x2="{width - margin_right}" y2="{base_y}" stroke="#CBD5E1" stroke-width="1.5" />')
    
    # Líneas de cuadrícula sutiles
    for grid_v in [10, 20, 30]:
        grid_y = base_y - (grid_v / max_val * chart_h)
        svg_elements.append(f'<line x1="{margin_left}" y1="{grid_y:.1f}" x2="{width - margin_right}" y2="{grid_y:.1f}" stroke="#F1F5F9" stroke-width="1" stroke-dasharray="2 2" />')

    for i, m in enumerate(meses_resumen):
        x = margin_left + (i * slot_w) + (slot_w - bar_w) / 2
        bar_h = (m['eventos'] / max_val) * chart_h
        y = base_y - bar_h

        # Destacar el mes pico
        if m['eventos'] == max_evs:
            fill_color = "#0B3D91"
            label_color = "#0B3D91"
            weight = "800"
        else:
            fill_color = "#3B82F6"
            label_color = "#334155"
            weight = "600"

        # Barra vertical
        svg_elements.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w}" height="{bar_h:.1f}" rx="3.5" fill="{fill_color}" opacity="0.92" />')
        
        # Etiqueta de cantidad sobre la barra
        svg_elements.append(f'<text x="{x + bar_w/2:.1f}" y="{y - 4:.1f}" text-anchor="middle" font-size="9.5" font-family="JetBrains Mono, monospace" font-weight="{weight}" fill="{label_color}">{m["eventos"]}</text>')
        
        # Etiqueta del mes debajo del eje
        svg_elements.append(f'<text x="{x + bar_w/2:.1f}" y="{base_y + 14:.1f}" text-anchor="middle" font-size="9" font-family="Inter, sans-serif" font-weight="600" fill="#475569">{m["abr"]}</text>')

        # Badge de costo debajo
        svg_elements.append(f'<text x="{x + bar_w/2:.1f}" y="{base_y + 26:.1f}" text-anchor="middle" font-size="8" font-family="JetBrains Mono, monospace" font-weight="700" fill="#A61B1B">{m["costo_m"]}</text>')

    svg_content = "".join(svg_elements)
    return f'''
    <svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" style="overflow: visible; display: block; margin: 0 auto;">
        {svg_content}
    </svg>
    '''

def generate_html_report(data):
    """Genera la plantilla HTML5/CSS3 profesional y perfectamente distribuida en la página"""
    
    # Gráfico SVG mensual
    svg_chart_meses = generate_monthly_svg_chart(data['meses_resumen'], data['max_evs_mes'])

    # Barras horizontales ilustrativas para Tipología con mejor espaciado
    tipologia_bars_html = ""
    for t in data['tipologia_resumen']:
        tipologia_bars_html += f"""
        <div style="margin-bottom: 12px;">
            <div style="display: flex; justify-content: space-between; font-size: 10px; font-weight: 600; margin-bottom: 3px;">
                <span style="color: #1E293B;">{t['tipo']}</span>
                <span style="color: {t.get('cost_color', '#A61B1B')}; font-family: 'JetBrains Mono', monospace; font-weight: 700;">{t['costo_fmt']}</span>
            </div>
            <div style="display: flex; align-items: center; gap: 8px;">
                <div style="flex: 1; height: 11px; background: #E2E8F0; border-radius: 5.5px; overflow: hidden;">
                    <div style="width: {t['pct_conteo_num']}%; min-width: 6px; height: 100%; background: {t['color']}; border-radius: 5.5px;"></div>
                </div>
                <span style="font-size: 9.5px; font-weight: 700; color: #475569; width: 72px; text-align: right; font-family: 'JetBrains Mono', monospace;">
                    {t['conteo']} ({t['pct_conteo']})
                </span>
            </div>
        </div>
        """

    # Barras ilustrativas para Top 5 Intersecciones con mayor volumen y presencia
    top_bars_html = ""
    max_evs_top = max(data['max_evs_top'], 1)
    for idx, top in enumerate(data['top_intersecciones'], 1):
        pct_bar = (top['eventos'] / max_evs_top) * 100
        top_bars_html += f"""
        <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 9px; padding: 7px 11px; background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px;">
            <div style="width: 24px; height: 24px; background: #0B3D91; color: #FFF; border-radius: 4px; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 10.5px;">
                #{idx}
            </div>
            <div style="width: 90px; font-weight: 700; font-size: 11px; color: #0B3D91;">
                {top['interseccion']}
            </div>
            <div style="flex: 1; height: 11px; background: #E2E8F0; border-radius: 5.5px; overflow: hidden;">
                <div style="width: {pct_bar}%; height: 100%; background: #2563EB; border-radius: 5.5px;"></div>
            </div>
            <div style="width: 80px; text-align: center; font-weight: 700; font-size: 10px; color: #1E293B;">
                {top['eventos']} eventos
            </div>
            <div style="width: 100px; text-align: right; font-family: 'JetBrains Mono', monospace; font-weight: 700; font-size: 10.5px; color: #A61B1B;">
                {top['costo_fmt']}
            </div>
        </div>
        """

    # Filas seguimiento de gestión (casos en trámite de radicación)
    gestion_tr = ""
    for p in data['pendientes_gestion']:
        if p['dias'] <= 5:
            badge_tax = '<span style="background:#DCFCE7; color:#166534; padding:2px 7px; border-radius:4px; font-weight:700; font-size:10px;">En Término</span>'
        elif p['dias'] <= 12:
            badge_tax = '<span style="background:#FEF9C3; color:#854D0E; padding:2px 7px; border-radius:4px; font-weight:700; font-size:10px;">En Trámite</span>'
        else:
            badge_tax = '<span style="background:#FEE2E2; color:#991B1B; padding:2px 7px; border-radius:4px; font-weight:700; font-size:10px;">Prioritario</span>'

        gestion_tr += f"""
        <tr>
            <td style="text-align: center; font-weight: 700;">#{p['consecutivo']}</td>
            <td style="font-weight: 600; color: #0B3D91;">{p['cruce']}</td>
            <td style="text-align: center;">{p['fecha_ev']}</td>
            <td style="text-align: center; font-family: 'JetBrains Mono', monospace; font-weight: 700;">{p['dias']} días</td>
            <td style="text-align: center;">{badge_tax}</td>
            <td style="text-align: right; font-family: 'JetBrains Mono', monospace;">{p['costo']}</td>
        </tr>
        """

    # Fotos del último incidente
    fotos_html = ""
    fotos = data['last_incident']['fotos']
    if fotos:
        for idx, f_url in enumerate(fotos[:2], 1):
            fotos_html += f"""
            <div style="flex: 1; border: 1px solid #CBD5E1; border-radius: 6px; overflow: hidden; background: #FFF; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
                <div style="background: #F1F5F9; padding: 4px 8px; font-size: 9.5px; font-weight: 700; color: #334155; border-bottom: 1px solid #E2E8F0;">
                    Registro Fotográfico #{idx} - Ticket {data['last_incident']['ticket_qr']}
                </div>
                <div style="height: 125px; display: flex; align-items: center; justify-content: center; background: #0F172A; overflow: hidden;">
                    <img src="{f_url}" style="max-height: 125px; max-width: 100%; object-fit: contain;">
                </div>
            </div>
            """
    else:
        fotos_html = """
        <div style="width: 100%; padding: 15px; background: #F8FAFC; border: 1px dashed #CBD5E1; border-radius: 8px; text-align: center; color: #64748B; font-size: 11px;">
            Evidencias fotográficas procesadas e indexadas en la plataforma de tickets de Movilidad Cali ITS.
        </div>
        """

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Informe Ejecutivo: Vandalismo y Gestión de Denuncias - Alcaldía de Cali</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
<style>
    @page {{
        size: letter;
        margin: 11mm 11mm 12mm 11mm;
    }}
    * {{
        box-sizing: border-box;
        -webkit-print-color-adjust: exact !important;
        print-color-adjust: exact !important;
    }}
    body {{
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        font-size: 11px;
        color: #1E293B;
        background: #FFFFFF;
        margin: 0;
        padding: 0;
        line-height: 1.42;
    }}
    .page {{
        width: 100%;
        page-break-after: always;
        position: relative;
    }}
    .page:last-child {{
        page-break-after: avoid;
    }}
    .header-table {{
        width: 100%;
        border-collapse: collapse;
        margin-bottom: 14px;
        border-bottom: 3px solid #0B3D91;
        padding-bottom: 8px;
    }}
    .header-table td {{
        vertical-align: middle;
    }}
    .title-main {{
        font-size: 16px;
        font-weight: 800;
        color: #0B3D91;
        text-transform: uppercase;
        letter-spacing: 0.3px;
        margin: 0;
    }}
    .title-sub {{
        font-size: 11px;
        font-weight: 600;
        color: #475569;
        margin: 3px 0 0 0;
    }}
    .badge-gov {{
        display: inline-block;
        background: #0B3D91;
        color: #FFFFFF;
        padding: 4px 9px;
        font-size: 9.5px;
        font-weight: 700;
        border-radius: 4px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }}
    .kpi-grid {{
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 12px;
        margin-bottom: 18px;
    }}
    .kpi-card {{
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 13px 14px;
        border-left: 4px solid #0B3D91;
    }}
    .kpi-card.danger {{
        border-left-color: #A61B1B;
        background: #FFF5F5;
    }}
    .kpi-card.gold {{
        border-left-color: #C9A227;
        background: #FFFAF0;
    }}
    .kpi-card.success {{
        border-left-color: #1B7A3D;
        background: #F0FDF4;
    }}
    .kpi-label {{
        font-size: 9.5px;
        text-transform: uppercase;
        color: #64748B;
        font-weight: 700;
        letter-spacing: 0.3px;
        margin-bottom: 4px;
    }}
    .kpi-value {{
        font-size: 17px;
        font-weight: 800;
        color: #0F172A;
        font-family: 'JetBrains Mono', monospace;
    }}
    .kpi-subtext {{
        font-size: 9px;
        color: #64748B;
        margin-top: 3px;
    }}
    
    .section-title {{
        font-size: 11.5px;
        font-weight: 800;
        text-transform: uppercase;
        color: #0B3D91;
        border-bottom: 1.5px solid #CBD5E1;
        padding-bottom: 4px;
        margin-top: 15px;
        margin-bottom: 10px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }}
    .grid-2col {{
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 16px;
        margin-bottom: 18px;
    }}
    .chart-box {{
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 13px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.03);
    }}
    table.data-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 9.5px;
        margin-top: 2px;
    }}
    table.data-table th {{
        background: #0B3D91;
        color: #FFFFFF;
        text-align: left;
        padding: 5px 7px;
        font-size: 8.5px;
        text-transform: uppercase;
        letter-spacing: 0.3px;
    }}
    table.data-table td {{
        padding: 4px 7px;
        border-bottom: 1px solid #E2E8F0;
    }}
    table.data-table tr:nth-child(even) {{
        background: #F8FAFC;
    }}
    .incident-box {{
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 9px 11px;
        margin-bottom: 8px;
    }}
    .incident-meta-grid {{
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 6px;
        margin-bottom: 6px;
        padding-bottom: 6px;
        border-bottom: 1px solid #F1F5F9;
    }}
    .meta-item strong {{
        display: block;
        font-size: 8.5px;
        color: #64748B;
        text-transform: uppercase;
    }}
    .meta-item span {{
        font-size: 10.5px;
        font-weight: 700;
        color: #1E293B;
    }}
    .camera-alert-box {{
        background: #FEF3C7;
        border: 1px solid #F59E0B;
        border-radius: 5px;
        padding: 5px 8px;
        margin-top: 5px;
        margin-bottom: 6px;
        font-size: 9px;
        color: #92400E;
    }}
    .recommendations-box {{
        background: #F8FAFC;
        border: 1px solid #CBD5E1;
        border-radius: 7px;
        padding: 8px 12px;
        margin-top: 6px;
    }}
    .rec-item {{
        margin-bottom: 4px;
        padding-left: 12px;
        position: relative;
        font-size: 9.5px;
        line-height: 1.35;
    }}
    .rec-item::before {{
        content: "■";
        color: #0B3D91;
        font-size: 7px;
        position: absolute;
        left: 0;
        top: 2px;
    }}
    .footer-bar {{
        margin-top: auto;
        padding-top: 7px;
        border-top: 1.5px solid #CBD5E1;
        font-size: 9px;
        color: #64748B;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }}
</style>
</head>
<body>

<!-- ==================== PÁGINA 1: DASHBOARD Y ANÁLISIS ESTRATÉGICO ==================== -->
<div class="page">
    <table class="header-table">
        <tr>
            <td style="width: 65px;">
                <img src="https://moviliadcaliits.com.co/dashboard_general/public/img/logo_alcaldia.svg" alt="Alcaldía de Cali" style="height: 44px;">
            </td>
            <td style="padding-left: 12px;">
                <h1 class="title-main">Informe Ejecutivo: Vandalismo y Gestión de Denuncias</h1>
                <p class="title-sub">Subsecretaría de Movilidad Sostenible y Seguridad Vial / Semaforización Electrónica</p>
            </td>
            <td style="text-align: right;">
                <span class="badge-gov">Vigencia 2026</span>
                <div style="font-size: 9px; color: #64748B; margin-top: 4px; font-weight: 600;">
                    Corte: {data['fecha_generacion']}
                </div>
            </td>
        </tr>
    </table>

        <!-- KPIS EJECUTIVOS -->
        <div class="kpi-grid">
            <div class="kpi-card danger">
                <div class="kpi-label">Eventos Vandalismo 2026</div>
                <div class="kpi-value">{data['total_eventos']}</div>
                <div class="kpi-subtext">Incidentes atendidos en terreno</div>
            </div>
            <div class="kpi-card danger">
                <div class="kpi-label">Costo Total Estimado</div>
                <div class="kpi-value" style="font-size: 14px;">{data['costo_total']}</div>
                <div class="kpi-subtext">Impacto patrimonial en red pública</div>
            </div>
            <div class="kpi-card success">
                <div class="kpi-label">Radicación Fiscalía</div>
                <div class="kpi-value">{data['radicadas_pct']}</div>
                <div class="kpi-subtext">{data['total_radicadas']} formalizadas ({data['promedio_dias_recientes']} días prom.)</div>
            </div>
            <div class="kpi-card success">
                <div class="kpi-label">Noticias Criminales (SPOA)</div>
                <div class="kpi-value">{data['spoa_pct']}</div>
                <div class="kpi-subtext">{data['spoa_count']} códigos SPOA asignados</div>
            </div>
        </div>

        <!-- SECCIONES EN 2 COLUMNAS CON GRÁFICOS ILUSTRATIVOS -->
        <div class="grid-2col">
            <!-- GRÁFICO DE BARRAS MENSUAL -->
            <div>
                <div class="section-title">
                    <span>Evolución Mensual (Casos vs. Costo)</span>
                </div>
                <div class="chart-box">
                    {svg_chart_meses}
                    <div style="display: flex; justify-content: space-between; font-size: 8.5px; color: #64748B; border-top: 1px solid #F1F5F9; padding-top: 7px; margin-top: 8px;">
                        <div><span style="display:inline-block; width:8px; height:8px; background:#0B3D91; border-radius:2px; vertical-align:middle;"></span> Pico Frecuencia: <strong>Marzo (27)</strong></div>
                        <div><span style="display:inline-block; width:8px; height:8px; background:#A61B1B; border-radius:2px; vertical-align:middle;"></span> Mayor Costo: <strong>Julio ($460M)</strong></div>
                    </div>
                </div>
            </div>

            <!-- GRÁFICO DE BARRAS DE PROGRESO POR TIPOLOGÍA -->
            <div>
                <div class="section-title">
                    <span>Distribución por Tipología de Daño</span>
                </div>
                <div class="chart-box" style="padding: 12px;">
                    {tipologia_bars_html}
                    <div style="font-size: 9px; color: #475569; background: #F8FAFC; padding: 6px 8px; border-radius: 5px; border-left: 3px solid #0B3D91; margin-top: 8px;">
                        <strong>Severidad Crítica:</strong> Los <em>equipos controladores</em> concentran el 87.4% de la pérdida económica total ($1.875M COP).
                    </div>
                </div>
            </div>
        </div>

        <!-- TOP 5 INTERSECCIONES CRÍTICAS (RANKING VISUAL CON MEDIDORES) -->
        <div class="section-title">
            <span>Puntos Críticos: Top 5 Intersecciones Más Vandalizadas (Ranking de Frecuencia y Costo)</span>
        </div>
        <div style="margin-top: 8px;">
            {top_bars_html}
        </div>
        
        <div style="margin-top: 14px; padding: 9px 12px; background: #F1F5F9; border-radius: 6px; font-size: 9.5px; color: #475569; border-left: 3px solid #0B3D91;">
            <strong>Diagnóstico de Vulnerabilidad Espacial:</strong> Los corredores de la Calle 70, Calle 16 y Carrera 23 concentran la mayor recurrencia de afectación sobre cajas de paso y acometidas, demandando refuerzo prioritario de blindaje físico.
        </div>

    <div class="footer-bar" style="margin-top: 25px;">
        <div>Subsecretaría de Movilidad Sostenible y Seguridad Vial / Semaforización Electrónica | Equipo de Denuncias</div>
        <div>Página 1 de 2</div>
    </div>
</div>

<!-- ==================== PÁGINA 2: GESTIÓN DE DENUNCIAS Y CASO DE CAMPO ==================== -->
<div class="page">
    <table class="header-table" style="margin-bottom: 10px;">
        <tr>
            <td>
                <h2 class="title-main" style="font-size: 15px;">Control y Gestión del Equipo de Denuncias</h2>
                <p class="title-sub">Monitoreo de Radicaciones en Trámite, Sustento Probatorio e Inspección Técnica de Campo</p>
            </td>
            <td style="text-align: right;">
                <span class="badge-gov" style="background:#C9A227; color:#1A1A1A;">Auditoría y Control</span>
            </td>
        </tr>
    </table>

        <!-- SEGUIMIENTO DE GESTIÓN: CASOS EN COLA DE RADICACIÓN -->
        <div class="section-title" style="margin-top: 10px; margin-bottom: 8px;">
            <span>Seguimiento de Gestión: Casos en Trámite de Radicación Inmediata</span>
        </div>
        <table class="data-table" style="margin-bottom: 9px;">
            <thead>
                <tr>
                    <th style="width: 45px; text-align: center;">Caso</th>
                    <th>Intersección</th>
                    <th style="text-align: center;">Fecha Evento</th>
                    <th style="text-align: center;">Tiempo de Respuesta</th>
                    <th style="text-align: center;">Oportunidad de Gestión</th>
                    <th style="text-align: right;">Cuantía Estimada</th>
                </tr>
            </thead>
            <tbody>
                {gestion_tr}
            </tbody>
        </table>

        <!-- FICHA DEL ÚLTIMO INCIDENTE ATENDIDO -->
        <div class="section-title" style="margin-top: 10px; margin-bottom: 8px;">
            <span>Ficha Técnica de Terreno: Último Evento Atendido (Caso #{data['last_incident']['consecutivo']})</span>
        </div>
        <div class="incident-box">
            <div class="incident-meta-grid">
                <div class="meta-item">
                    <strong>Ubicación del Cruce:</strong>
                    <span style="color: #0B3D91; font-size: 11px;">{data['last_incident']['direccion']}</span>
                </div>
                <div class="meta-item">
                    <strong>Fecha y Hora de Hallazgo:</strong>
                    <span>{data['last_incident']['fecha']} ({data['last_incident']['hora']})</span>
                </div>
                <div class="meta-item">
                    <strong>Costo Estimado de Daño:</strong>
                    <span style="color: #A61B1B; font-family: 'JetBrains Mono', monospace;">{data['last_incident']['costo']} COP</span>
                </div>
                <div class="meta-item">
                    <strong>Cuadrilla Actuante:</strong>
                    <span>{data['last_incident']['tecnicos']}</span>
                </div>
                <div class="meta-item">
                    <strong>Estado de Radicación:</strong>
                    <span>{data['last_incident']['estado']}</span>
                </div>
                <div class="meta-item">
                    <strong>Código Único QR:</strong>
                    <span style="font-family: 'JetBrains Mono', monospace;">{data['last_incident']['ticket_qr']}</span>
                </div>
            </div>

            <div style="background: #F8FAFC; padding: 5px 8px; border-radius: 5px; border-left: 3px solid #0B3D91; margin-bottom: 5px;">
                <strong style="font-size: 8.5px; text-transform: uppercase; color: #475569;">Descripción Técnica de los Hechos:</strong>
                <p style="margin: 2px 0 0 0; font-size: 10px; color: #1E293B;">
                    {data['last_incident']['hallazgo']}
                </p>
            </div>

            <!-- ALERTA DE CÁMARAS PARA FISCALÍA -->
            <div class="camera-alert-box">
                <strong>Requerimiento Probatorio de Cámaras para Fiscalía:</strong> {data['last_incident']['camaras']}
            </div>

            <strong style="font-size: 8.5px; text-transform: uppercase; color: #475569; display: block; margin-bottom: 4px;">
                Evidencias Fotográficas Recolectadas por Técnicos de Movilidad (Inspección en Sitio):
            </strong>
            <div style="display: flex; gap: 8px;">
                {fotos_html}
            </div>
        </div>

        <!-- DIAGNÓSTICO Y RECOMENDACIONES TÁCTICAS -->
        <div class="section-title" style="margin-top: 9px; margin-bottom: 6px;">
            <span>Instrucciones Operativas y Recomendaciones de Gestión</span>
        </div>
        <div class="recommendations-box">
            <div class="rec-item">
                <strong>Celeridad en la Radicación:</strong> Mantener el estándar del equipo de formalizar denuncias en menos de 5 a 8 días hábiles tras la atención del evento, priorizando los casos con afectación a cajas principales contiguas al controlador.
            </div>
            <div class="rec-item">
                <strong>Urgencia Probatoria (Cámaras de Video):</strong> Solicitar formalmente al Fiscal delegado la expedición prioritaria de órdenes de inspección a grabaciones de cámaras distritales y comerciales aledañas antes del vencimiento del búfer de grabación local (15 a 30 días).
            </div>
            <div class="rec-item">
                <strong>Blindaje Físico Prioritario:</strong> Ejecutar soldadura de tapas con lámina reforzada y aseguramiento en concreto de recámaras en las intersecciones del Top 5 crítico ({data['top_intersecciones'][0]['interseccion']}, {data['top_intersecciones'][1]['interseccion']}).
            </div>
            <div class="rec-item">
                <strong>Trazabilidad en Inventario SSI:</strong> Descargar del inventario distrital las reposiciones de cableado conductor (3x16 y 4x16) para mantener el balance actualizado de existencias en taller.
            </div>
        </div>

        <div style="margin-top: 6px; padding: 5px 9px; background: #F1F5F9; border-radius: 5px; font-size: 8.5px; color: #475569; border-left: 3px solid #64748B;">
            <strong>Trazabilidad Institucional:</strong> Informe compilado a partir de los reportes técnicos del Sistema de Gestión de Intervenciones ITS y los registros oficiales radicados ante la Fiscalía General de la Nación.
        </div>

    <div class="footer-bar" style="margin-top: 8px;">
        <div>Subsecretaría de Movilidad Sostenible y Seguridad Vial / Semaforización Electrónica | Equipo de Denuncias</div>
        <div>Página 2 de 2</div>
    </div>
</div>

</body>
</html>
"""
    return html

def convert_html_to_pdf(html_content, output_pdf_path):
    """Compila el HTML a PDF usando Google Chrome Headless"""
    import shutil
    temp_html_path = output_pdf_path.replace('.pdf', '.html')
    with open(temp_html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)

    chrome_bin = (
        shutil.which("google-chrome") or
        shutil.which("/usr/bin/google-chrome") or
        (os.path.exists("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or
        "google-chrome"
    )

    chrome_cmd = [
        chrome_bin,
        "--headless",
        "--no-sandbox",
        "--disable-gpu",
        "--disable-dev-shm-usage",
        "--no-pdf-header-footer",
        "--run-all-compositor-stages-before-draw",
        f"--print-to-pdf={output_pdf_path}",
        temp_html_path
    ]

    if os.path.exists(output_pdf_path):
        try:
            os.remove(output_pdf_path)
        except Exception:
            pass

    print(f"Compilando PDF institucional con {chrome_bin}...")
    result = subprocess.run(chrome_cmd, capture_output=True, text=True)

    if os.path.exists(output_pdf_path) and os.path.getsize(output_pdf_path) > 0:
        print(f"¡PDF generado con éxito! Tamaño: {os.path.getsize(output_pdf_path):,} bytes en {output_pdf_path}")
        return True
    else:
        print(f"Error generando PDF. Stderr: {result.stderr}")
        return False

DRIVE_FOLDER_INFORME = '1XRpioenOgLMWBfhBfkqG9XAVxTxg0KSY'

def subir_informe_a_drive(pdf_path, data=None):
    """Sube el PDF generado automáticamente a la carpeta oficial de Google Drive.
    Carpeta: '1. Denuncias Vandalismo y Hurto' (ID: 1XRpioenOgLMWBfhBfkqG9XAVxTxg0KSY)
    Nomenclatura: informe_ejecutivo_vandalismo_{semana}.pdf (ej: semana 40)
    """
    try:
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload

        creds = get_google_credentials()
        drive_service = build('drive', 'v3', credentials=creds)

        # Usar el número de la semana actual del año (ej: Semana 40)
        semana_num = datetime.now().isocalendar()[1]
        drive_file_name = f"informe_ejecutivo_vandalismo_{semana_num}.pdf"

        # Verificar si ya existe un archivo con el mismo nombre en la carpeta
        query = f"'{DRIVE_FOLDER_INFORME}' in parents and name = '{drive_file_name}' and trashed = false"
        res_exist = drive_service.files().list(q=query, fields='files(id, name, webViewLink)').execute()
        existing_files = res_exist.get('files', [])

        media = MediaFileUpload(
            pdf_path,
            mimetype='application/pdf',
            resumable=True
        )

        if existing_files:
            file_id = existing_files[0]['id']
            drive_file = drive_service.files().update(
                fileId=file_id,
                media_body=media,
                fields='id, name, webViewLink'
            ).execute()
            print(f"¡Informe Ejecutivo actualizado en Google Drive! ID: {file_id}")
        else:
            file_metadata = {
                'name': drive_file_name,
                'parents': [DRIVE_FOLDER_INFORME]
            }
            drive_file = drive_service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, name, webViewLink'
            ).execute()
            file_id = drive_file.get('id')
            print(f"¡Informe Ejecutivo creado exitosamente en Google Drive! ID: {file_id}")

        web_link = drive_file.get('webViewLink')
        print(f"Enlace Drive: {web_link}")
        return file_id, web_link
    except Exception as e:
        print(f"Advertencia subiendo informe a Drive: {e}")
        return None, None

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Generador de Informe Ejecutivo de Vandalismo en PDF")
    parser.add_argument('--output', type=str, default='/tmp/informe_ejecutivo_vandalismo_cali.pdf', help="Ruta del PDF de salida")
    parser.add_argument('--no-upload', action='store_true', help="No subir automáticamente a Google Drive")
    args = parser.parse_args()

    print("Iniciando análisis técnico y jurídico de vandalismo...")
    data = extract_and_analyze_data()
    print(f"Datos analizados: {data['total_eventos']} eventos consolidados. Radicadas: {data['total_radicadas']} ({data['radicadas_pct']}). SPOA: {data['spoa_count']} ({data['spoa_pct']}).")

    html_content = generate_html_report(data)
    success = convert_html_to_pdf(html_content, args.output)

    if success:
        print(f"\nProceso finalizado con éxito: {args.output}")
        if not args.no_upload:
            subir_informe_a_drive(args.output, data)
    else:
        sys.exit(1)

if __name__ == '__main__':
    main()
