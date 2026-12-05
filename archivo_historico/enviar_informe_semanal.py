#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
enviar_informe_semanal.py
-------------------------
Compila y despacha automáticamente el Informe Ejecutivo Institucional de Vandalismo
y Gestión de Denuncias vía correo electrónico (Gmail API) con el documento PDF adjunto.

Subsecretaría de Movilidad Sostenible y Seguridad Vial / Semaforización Electrónica
Alcaldía de Santiago de Cali.
"""

import os
import sys
import base64
import argparse
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication

# Rutas del entorno
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(CURRENT_DIR)
try:
    from google_tools import get_google_credentials
    from googleapiclient.discovery import build
except ImportError:
    sys.path.append('/root/hermes-agent')
    from google_tools import get_google_credentials
    from googleapiclient.discovery import build

import generar_informe_ejecutivo_pdf as report_gen

def build_email_body_html(data):
    """Construye el cuerpo del correo en HTML con diseño institucional y resumen ejecutivo"""
    fecha_corte = data.get('fecha_generacion', datetime.now().strftime('%d/%m/%Y'))
    total_evs = data.get('total_eventos', 0)
    costo_tot = data.get('costo_total', '$0')
    radicadas_pct = data.get('radicadas_pct', '0%')
    total_rad = data.get('total_radicadas', 0)
    spoa_pct = data.get('spoa_pct', '0%')
    spoa_cnt = data.get('spoa_count', 0)
    prom_dias = data.get('promedio_dias_recientes', 0)

    # Filas del Top 3 crítico para el cuerpo del correo
    top_rows = ""
    for idx, t in enumerate(data.get('top_intersecciones', [])[:3], 1):
        top_rows += f"""
        <tr>
            <td style="padding: 6px 10px; border-bottom: 1px solid #E2E8F0; font-weight: bold; color: #0B3D91;">#{idx} {t['interseccion']}</td>
            <td style="padding: 6px 10px; border-bottom: 1px solid #E2E8F0; text-align: center;">{t['eventos']} eventos</td>
            <td style="padding: 6px 10px; border-bottom: 1px solid #E2E8F0; text-align: right; color: #A61B1B; font-weight: bold;">{t['costo_fmt']}</td>
        </tr>
        """

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
    body {{
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
        color: #1E293B;
        background-color: #F8FAFC;
        margin: 0;
        padding: 20px;
    }}
    .email-container {{
        max-width: 620px;
        margin: 0 auto;
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        overflow: hidden;
        box-shadow: 0 2px 5px rgba(0,0,0,0.05);
    }}
    .email-header {{
        background: #0B3D91;
        color: #FFFFFF;
        padding: 22px 24px;
        border-bottom: 4px solid #C9A227;
    }}
    .email-body {{
        padding: 24px;
    }}
    .kpi-table {{
        width: 100%;
        border-collapse: collapse;
        margin: 18px 0;
    }}
    .kpi-box {{
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 6px;
        padding: 12px;
        text-align: center;
        width: 25%;
    }}
    .kpi-title {{
        font-size: 10px;
        color: #64748B;
        text-transform: uppercase;
        font-weight: 700;
        margin-bottom: 4px;
    }}
    .kpi-num {{
        font-size: 16px;
        font-weight: 800;
        color: #0F172A;
    }}
    .footer-note {{
        font-size: 11px;
        color: #64748B;
        border-top: 1px solid #E2E8F0;
        padding-top: 16px;
        margin-top: 24px;
    }}
</style>
</head>
<body>

<div class="email-container">
    <div class="email-header">
        <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: #E2E8F0; margin-bottom: 4px;">
            Alcaldía de Santiago de Cali | Subsecretaría de Movilidad Sostenible y Seguridad Vial
        </div>
        <h1 style="margin: 0; font-size: 18px; font-weight: 800;">
            Informe Ejecutivo de Vandalismo y Gestión de Denuncias
        </h1>
        <div style="font-size: 12px; margin-top: 6px; color: #E2E8F0;">
            Corte Oficial de Auditoría: <strong>{fecha_corte}</strong>
        </div>
    </div>

    <div class="email-body">
        <p style="font-size: 13.5px; line-height: 1.5; margin-top: 0;">
            Cordial saludo,
        </p>
        <p style="font-size: 13px; line-height: 1.5; color: #334155;">
            Se remite el informe ejecutivo consolidado correspondiente al monitoreo de afectaciones por vandalismo y hurto a la red de semaforización electrónica de Santiago de Cali, junto con el avance en radicación procesal ante la Fiscalía General de la Nación.
        </p>

        <!-- KPIS CLAVE -->
        <table class="kpi-table">
            <tr>
                <td class="kpi-box" style="border-left: 3px solid #A61B1B;">
                    <div class="kpi-title">Eventos 2026</div>
                    <div class="kpi-num">{total_evs}</div>
                </td>
                <td style="width: 8px;"></td>
                <td class="kpi-box" style="border-left: 3px solid #A61B1B;">
                    <div class="kpi-title">Costo Estimado</div>
                    <div class="kpi-num" style="font-size: 13.5px;">{costo_tot}</div>
                </td>
                <td style="width: 8px;"></td>
                <td class="kpi-box" style="border-left: 3px solid #1B7A3D;">
                    <div class="kpi-title">Radicación</div>
                    <div class="kpi-num" style="color: #1B7A3D;">{radicadas_pct}</div>
                </td>
                <td style="width: 8px;"></td>
                <td class="kpi-box" style="border-left: 3px solid #1B7A3D;">
                    <div class="kpi-title">SPOA Fiscal</div>
                    <div class="kpi-num" style="color: #1B7A3D;">{spoa_pct}</div>
                </td>
            </tr>
        </table>

        <!-- PUNTOS CRÍTICOS -->
        <div style="font-size: 12px; font-weight: 800; text-transform: uppercase; color: #0B3D91; margin: 18px 0 8px 0;">
            Intersecciones con Mayor Afectación Patrimonial:
        </div>
        <table style="width: 100%; border-collapse: collapse; font-size: 11.5px;">
            <thead>
                <tr style="background: #F1F5F9;">
                    <th style="padding: 6px 10px; text-align: left; color: #475569;">Cruce</th>
                    <th style="padding: 6px 10px; text-align: center; color: #475569;">Frecuencia</th>
                    <th style="padding: 6px 10px; text-align: right; color: #475569;">Costo Acumulado</th>
                </tr>
            </thead>
            <tbody>
                {top_rows}
            </tbody>
        </table>

        <!-- ADJUNTO ALERTA -->
        <div style="margin-top: 20px; padding: 12px 14px; background: #EFF6FF; border: 1px solid #BFDBFE; border-radius: 6px; font-size: 12px; color: #1E40AF;">
            📎 <strong>Documento Oficial Adjunto:</strong> Se adjunta el informe técnico-jurídico completo de 2 páginas en formato PDF (<em>informe_ejecutivo_vandalismo_cali.pdf</em>), que incluye el desglose por tipologías de daño, evidencias fotográficas de terreno y el estado de trámite de radicaciones.
        </div>

        <!-- FIRMA FORMAL -->
        <div style="margin-top: 25px; padding-top: 14px; border-top: 1px solid #E2E8F0; font-size: 12.5px; color: #1E293B; line-height: 1.5;">
            <strong>JIMMY OPAYOME</strong><br>
            <span style="color: #475569; font-weight: 600;">Contratista</span><br>
            <span style="color: #64748B; font-size: 11px;">Subsecretaría de Movilidad Sostenible y Seguridad Vial / Semaforización Electrónica</span><br>
            <span style="color: #64748B; font-size: 11px;">Alcaldía de Santiago de Cali</span>
        </div>

        <div class="footer-note" style="margin-top: 16px;">
            Este reporte es remitido en cumplimiento de las obligaciones de seguimiento técnico a la infraestructura y gestión de denuncias por vandalismo.
        </div>
    </div>
</div>

</body>
</html>
"""
    return html

def send_weekly_report(to_emails, pdf_path, dry_run=False):
    """Envía el correo electrónico con el PDF adjunto a la lista de destinatarios"""
    print(f"Extrayendo y consolidando métricas para el correo...")
    data = report_gen.extract_and_analyze_data()

    # Si no existe el PDF o se requiere compilar
    if not os.path.exists(pdf_path) or os.path.getsize(pdf_path) == 0:
        print(f"Compilando documento PDF oficial en {pdf_path}...")
        html_pdf = report_gen.generate_html_report(data)
        success = report_gen.convert_html_to_pdf(html_pdf, pdf_path)
        if not success:
            raise RuntimeError("Error al compilar el PDF para adjuntar.")

    print(f"Documento PDF verificado ({os.path.getsize(pdf_path):,} bytes).")
    
    # Preparar mensaje MIME
    destinatarios_str = ", ".join(to_emails)
    fecha_corte = data.get('fecha_generacion', datetime.now().strftime('%d/%m/%Y'))
    semana_num = datetime.now().isocalendar()[1]
    asunto = f"[INFORME EJECUTIVO] Vandalismo, Red Semafórica y Gestión de Denuncias - Semana {semana_num} ({fecha_corte})"

    msg = MIMEMultipart('mixed')
    msg['Subject'] = asunto
    msg['From'] = f"JIMMY OPAYOME <me>"
    msg['To'] = destinatarios_str

    # Cuerpo HTML
    html_body = build_email_body_html(data)
    part_html = MIMEText(html_body, 'html', 'utf-8')
    msg.attach(part_html)

    # Adjuntar PDF
    with open(pdf_path, 'rb') as f:
        pdf_attachment = MIMEApplication(f.read(), _subtype='pdf')
        pdf_attachment.add_header('Content-Disposition', 'attachment', filename='informe_ejecutivo_vandalismo_cali.pdf')
        msg.attach(pdf_attachment)

    if dry_run:
        print(f"[MODO DRY-RUN] Correo preparado exitosamente.")
        print(f"Destinatario: {destinatarios_str}")
        print(f"Asunto: {asunto}")
        print(f"Adjunto: {pdf_path} ({os.path.getsize(pdf_path):,} bytes)")
        return True

    print(f"Enviando correo vía Gmail API a: {destinatarios_str}...")
    creds = get_google_credentials()
    service = build('gmail', 'v1', credentials=creds)

    raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode('utf-8')
    send_result = service.users().messages().send(userId='me', body={'raw': raw_message}).execute()
    
    msg_id = send_result.get('id', 'N/A')
    print(f"¡Correo enviado exitosamente! Message ID: {msg_id}")
    return True

def main():
    parser = argparse.ArgumentParser(description="Despachador Semanal del Informe Ejecutivo de Vandalismo por Correo")
    parser.add_argument('--to', type=str, default='jopayome@gmail.com', help="Destinatario(s) separados por coma")
    parser.add_argument('--pdf', type=str, default='/root/hermes-agent/informe_ejecutivo_vandalismo_cali.pdf', help="Ruta del PDF oficial")
    parser.add_argument('--dry-run', action='store_true', help="Prepara el correo sin enviarlo")
    args = parser.parse_args()

    # Si se ejecuta en local Mac y la ruta por defecto del VPS no existe
    pdf_path = args.pdf
    if not os.path.exists(pdf_path):
        local_candidate = os.path.join(CURRENT_DIR, 'informe_ejecutivo_vandalismo_cali.pdf')
        if os.path.exists(local_candidate):
            pdf_path = local_candidate

    to_list = [email.strip() for email in args.to.split(',') if email.strip()]
    
    try:
        success = send_weekly_report(to_list, pdf_path, dry_run=args.dry_run)
        if success:
            print("\nProceso de despacho finalizado con éxito.")
    except Exception as e:
        print(f"\nError durante el despacho del correo: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
