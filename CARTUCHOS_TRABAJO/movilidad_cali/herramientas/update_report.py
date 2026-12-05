import os
import sys
import requests
from datetime import datetime
from collections import Counter, defaultdict
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from google_tools import get_google_credentials

def send_telegram_notification(message):
    """Envía una notificación a Telegram usando el comando send de Hermes."""
    import subprocess
    try:
        hermes_bin = "/usr/local/lib/hermes-agent/venv/bin/hermes"
        subprocess.run([hermes_bin, "send", "--to", "telegram", message], check=True, capture_output=True)
        print("Notificación enviada a Telegram.")
    except Exception as e:
        print(f"Error enviando notificación a Telegram: {e}""")


SPREADSHEET_ID = '1BQhVwyZaA2b-6ovgP7d_zOjS5JlrbUY0LJv-gxUkSas'
TAB_REGISTRO = 'Registro Denuncia'
TAB_INFORME = 'Informe Ejecutivo'

MESES_ES = {
    1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril', 
    5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto', 
    9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'
}

def clean_cost(cost_str):
    """Limpia la cadena del costo y la convierte a número entero."""
    if not cost_str:
        return 0
    try:
        # Remover signo $, puntos, espacios y texto de acompañamiento
        cleaned = cost_str.replace('$', '').replace('.', '').strip()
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
        data = response.json()
        detalles = data.get('vandalismo', {}).get('detalles', [])
        for item in detalles:
            if item.get('ticket_id', '').strip() == ticket_id:
                fotos = item.get('fotos_procesadas', [])
                urls = []
                for f in fotos:
                    if f.startswith('/'):
                        urls.append(f"https://moviliadcaliits.com.co{f}")
                    else:
                        urls.append(f"https://moviliadcaliits.com.co/{f}")
                return urls
    except Exception as e:
        print(f"Error al buscar fotos en la API: {e}""")
    return []

def main():
    try:
        creds = get_google_credentials()
        service = build('sheets', 'v4', credentials=creds)
        
        # 1. Leer toda la base de datos de 'Registro Denuncia' para el análisis
        print("Leyendo base de datos 'Registro Denuncia'...")
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID,
            range=f"'{TAB_REGISTRO}'!A2:L500"
        ).execute()
        rows = result.get('values', [])
        
        # Filtrar filas válidas que tengan fecha
        valid_rows = []
        for r in rows:
            if len(r) > 1 and r[1]:  # Columna B tiene FECHA
                if len(r) > 4 and 'consolidado' in r[4].lower():
                    continue
                fecha_str = r[1].strip()
                try:
                    dt_check = datetime.strptime(fecha_str, "%Y-%m-%d")
                    if dt_check.year == 2026:
                        valid_rows.append(r)
                except ValueError:
                    continue

        if not valid_rows:
            print("No se encontraron registros válidos para analizar.")
            sys.exit(1)

        print(f"Registros válidos cargados para análisis: {len(valid_rows)}")

        # --- CÁLCULO DE MÉTRICAS Y ESTADÍSTICAS ---
        total_eventos = len(valid_rows)
        costo_total = 0
        
        eventos_por_mes = Counter()
        costo_por_mes = defaultdict(int)
        eventos_por_interseccion = Counter()
        costo_por_interseccion = defaultdict(int)
        eventos_por_semana = Counter()
        
        for r in valid_rows:
            fecha_val = r[1].strip()
            costo_val = clean_cost(r[8].strip()) if len(r) > 8 else 0
            interseccion = r[6].strip() if len(r) > 6 else 'DESCONOCIDA'
            
            costo_total += costo_val
            
            dt = datetime.strptime(fecha_val, "%Y-%m-%d")
            mes_num = dt.month
            año_num = dt.year
            mes_key = f"{MESES_ES[mes_num]} {año_num}" if año_num != 2026 else MESES_ES[mes_num]
            
            eventos_por_mes[mes_key] += 1
            costo_por_mes[mes_key] += costo_val
            
            if interseccion and interseccion != 'DESCONOCIDA':
                eventos_por_interseccion[interseccion] += 1
                costo_por_interseccion[interseccion] += costo_val
                
            # Calcular semana del año
            semana = dt.isocalendar()[1]
            eventos_por_semana[semana] += 1

        # Mes con mayor impacto (Eventos)
        mes_max_eventos, max_eventos_count = eventos_por_mes.most_common(1)[0]
        
        # Mes con mayor impacto (Costo)
        mes_max_costo = max(costo_por_mes, key=costo_por_mes.get)
        max_costo_val = costo_por_mes[mes_max_costo]

        # Top 10 Intersecciones por costo
        top_cost_intersections = sorted(costo_por_interseccion.items(), key=lambda x: x[1], reverse=True)[:2]
        
        # Top Intersecciones por frecuencia
        top_freq_intersections = eventos_por_interseccion.most_common(2)

        # Semanas críticas
        top_semanas = [str(w[0]) for w in eventos_por_semana.most_common(3)]
        semanas_str = ", ".join(top_semanas[:-1]) + f" y {top_semanas[-1]}" if len(top_semanas) > 1 else top_semanas[0]

        # Último incidente válido (última fila de la base de datos)
        last_incident = valid_rows[-1]
        
        qr_code = last_incident[5].strip() if len(last_incident) > 5 else ''
        fecha_incidente = last_incident[1].strip()
        hora_incidente = last_incident[2].strip()
        direccion_incidente = last_incident[6].strip() if len(last_incident) > 6 else ''
        costo_incidente = last_incident[8].strip() if len(last_incident) > 8 else ''
        hallazgo_incidente = last_incident[4].strip() if len(last_incident) > 4 else ''
        
        elemento_hurtado = "CABLEADO"
        if "CONTROLADOR" in hallazgo_incidente.upper():
            elemento_hurtado = "GABINETE CONTROLADOR"
        elif "CAMARA" in hallazgo_incidente.upper() or "CÁMARA" in hallazgo_incidente.upper():
            elemento_hurtado = "CAMARAS"
        elif "UPS" in hallazgo_incidente.upper() or "BATERIA" in hallazgo_incidente.upper():
            elemento_hurtado = "UPS/BATERIAS"

        # --- PREPARACIÓN DE LAS ACTUALIZACIONES DE CELDAS ---
        updates = []

        # 1. Resumen General
        updates.append({'range': f"'{TAB_INFORME}'!B5", 'values': [[f"• Total de Eventos: {total_eventos}"]]})
        updates.append({'range': f"'{TAB_INFORME}'!B6", 'values': [[f"• Costo Total Estimado: {format_currency(costo_total)} COP"]]})
        updates.append({'range': f"'{TAB_INFORME}'!B7", 'values': [[f"• Mes con Mayor Impacto (Eventos): {mes_max_eventos} ({max_eventos_count} eventos)"]]})
        updates.append({'range': f"'{TAB_INFORME}'!B8", 'values': [[f"• Mes con Mayor Impacto (Costo): {mes_max_costo} ({format_currency(max_costo_val)} COP)"]]})

        # 2. Último Evento de Vandalismo
        updates.append({'range': f"'{TAB_INFORME}'!B11", 'values': [[f"• Dirección: {direccion_incidente}"]]})
        updates.append({'range': f"'{TAB_INFORME}'!B12", 'values': [[f"• Responsable: SSI"]]})
        updates.append({'range': f"'{TAB_INFORME}'!B13", 'values': [[f"• Fecha: {fecha_incidente} {hora_incidente}"]]})
        updates.append({'range': f"'{TAB_INFORME}'!B14", 'values': [[f"• Elemento Hurtado: {elemento_hurtado}"]]})
        updates.append({'range': f"'{TAB_INFORME}'!B15", 'values': [[f"• Costo aproximado: {costo_incidente}"]]})
        updates.append({'range': f"'{TAB_INFORME}'!B16", 'values': [[f"• Ticket: {qr_code}"]]})

        # Fotos (Fila 19)
        fotos = fetch_incident_photos(qr_code)
        foto_formula_1 = ""
        foto_formula_2 = ""
        if len(fotos) > 0:
            foto_formula_1 = f'=IMAGE("{fotos[0]}")'
        if len(fotos) > 1:
            foto_formula_2 = f'=IMAGE("{fotos[1]}")'
            
        updates.append({'range': f"'{TAB_INFORME}'!B19", 'values': [[foto_formula_1]]})
        updates.append({'range': f"'{TAB_INFORME}'!E19", 'values': [[foto_formula_2]]})

        # 3. Observaciones
        obs_1 = f"• Se observa un pico significativo de vandalismo en el mes de {mes_max_eventos.lower()} ({max_eventos_count} eventos)."
        # Formatear el costo de mayor impacto de manera abreviada ej: $460M COP
        costo_abreviado = f"${max_costo_val/1000000:.0f}M COP" if max_costo_val >= 1000000 else format_currency(max_costo_val)
        obs_2 = f"• El costo de reparación fue excepcionalmente alto en {mes_max_costo.lower()} ({costo_abreviado}) a pesar de tener menos eventos."
        obs_3 = f"• Las semanas {semanas_str} presentaron la mayor frecuencia de incidentes a nivel semanal."
        
        updates.append({'range': f"'{TAB_INFORME}'!B22", 'values': [[obs_1]]})
        updates.append({'range': f"'{TAB_INFORME}'!B23", 'values': [[obs_2]]})
        updates.append({'range': f"'{TAB_INFORME}'!B24", 'values': [[obs_3]]})

        # 4. Puntos Críticos
        # Obtener los nombres de las intersecciones más costosas
        int_cost_1, val_cost_1 = top_cost_intersections[0]
        int_cost_2, val_cost_2 = top_cost_intersections[1]
        cost_int_1_str = f"${val_cost_1/1000000:.1f}M COP"
        cost_int_2_str = f"${val_cost_2/1000000:.1f}M COP"
        
        crit_1 = f"• Las intersecciones {int_cost_1} y {int_cost_2} registran los costos acumulados más altos ({cost_int_1_str} cada una)."
        
        int_freq_1, val_freq_1 = top_freq_intersections[0]
        int_freq_2, val_freq_2 = top_freq_intersections[1]
        crit_2 = f"• Las intersecciones {int_freq_1} y {int_freq_2} son las más frecuentemente vandalizadas ({val_freq_1} eventos cada una)."
        crit_3 = "• Se recomienda priorizar estas ubicaciones para medidas preventivas inmediatas."

        updates.append({'range': f"'{TAB_INFORME}'!B45", 'values': [[crit_1]]})
        updates.append({'range': f"'{TAB_INFORME}'!B46", 'values': [[crit_2]]})
        updates.append({'range': f"'{TAB_INFORME}'!B47", 'values': [[crit_3]]})

        # 5. Recomendaciones Sugeridas
        rec_1 = f"• Implementar medidas de vigilancia en las intersecciones del Top 10, especialmente en {int_cost_1}, {int_cost_2}, {int_freq_1} y {int_freq_2}."
        rec_2 = f"• Implementar medidas físicas de protección en la infraestructura semafórica de los puntos más críticos, ejemplo gabinetes antivandalicos."

        updates.append({'range': f"'{TAB_INFORME}'!B68", 'values': [[rec_1]]})
        updates.append({'range': f"'{TAB_INFORME}'!B69", 'values': [[rec_2]]})

        # 6. Ejecutar la actualización en lote en Google Sheets
        print("Actualizando las celdas individuales en la pestaña 'Informe Ejecutivo'...")
        body = {
            'valueInputOption': 'USER_ENTERED',
            'data': updates
        }
        service.spreadsheets().values().batchUpdate(
            spreadsheetId=SPREADSHEET_ID,
            body=body
        ).execute()
        
        print("¡El Informe Ejecutivo ha sido automatizado y actualizado celda por celda con total éxito!")
        
        # 7. Invalidar y refrescar caché de vandalismo por comuna
        try:
            cache_file = "/root/hermes-agent/CARTUCHOS_TRABAJO/movilidad_cali/data/denuncias_cache.json"
            if os.path.exists(cache_file):
                os.remove(cache_file)
            # Re-generar caché en segundo plano
            import subprocess
            subprocess.run(["/usr/local/bin/vandalismo_comuna", "--json"], capture_output=True, timeout=10)
        except Exception:
            pass

        send_telegram_notification("""📊 *Informe Ejecutivo (Cali)*
¡El Informe Ejecutivo de Movilidad ha sido automatizado y actualizado celda por celda con total éxito en Google Sheets!""")

    except HttpError as err:
        print(f"Error de Google Sheets API: {err}""")
        send_telegram_notification(f"""⚠️ *ERROR - Informe Ejecutivo (Cali)*
Ocurrió un error con la API de Google Sheets: {err}""")
        sys.exit(1)
    except Exception as e:
        print(f"Error general: {e}""")
        send_telegram_notification(f"""⚠️ *ERROR - Informe Ejecutivo (Cali)*
Ocurrió un error general: {e}""")
        sys.exit(1)

if __name__ == '__main__':
    main()
