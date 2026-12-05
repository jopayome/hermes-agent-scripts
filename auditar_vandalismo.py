import os, sys, re, sqlite3
from googleapiclient.discovery import build

sys.path.append("/root/hermes-agent")
from google_tools import get_google_credentials

creds = get_google_credentials()
service = build('sheets', 'v4', credentials=creds)
SPREADSHEET_ID = "1BQhVwyZaA2b-6ovgP7d_zOjS5JlrbUY0LJv-gxUkSas"

# 1. Leer Informe Ejecutivo
res_ejecutivo = service.spreadsheets().values().get(
    spreadsheetId=SPREADSHEET_ID,
    range="'Informe Ejecutivo'!A1:B30"
).execute()
filas_ejecutivo = res_ejecutivo.get("values", [])

print("======================================================================")
print("📊 RESUMEN OFICIAL DE LA PESTAÑA 'INFORME EJECUTIVO' (SHEETS)")
print("======================================================================")
for r in filas_ejecutivo:
    if len(r) >= 2 and any(r):
        print(f"  {r[0]:<45} : {r[1]}")

# 2. Leer Registro Denuncia
res_denuncias = service.spreadsheets().values().get(
    spreadsheetId=SPREADSHEET_ID,
    range="'Registro Denuncia'!A1:M300"
).execute()
filas_denuncias = res_denuncias.get("values", [])
datos = filas_denuncias[1:]

# 3. Leer cruces de Comuna 3 en SQLite
conn = sqlite3.connect("/root/hermes-agent/inventario_ssi.db")
cur = conn.cursor()
cur.execute("SELECT interseccion, interseccion_normalizada, barrio FROM red_semaforica_523 WHERE comuna = '3'")
cruces_c3 = cur.fetchall()
conn.close()

# Normalizar lista Comuna 3
c3_patterns = []
for c_cod, c_norm, barrio in cruces_c3:
    nums = sorted([int(n) for n in re.findall(r"\b\d+\b", c_norm)])
    if len(nums) >= 2:
        c3_patterns.append((tuple(nums[:2]), c_norm, barrio))

eventos_2026 = []
eventos_c3 = []
costo_total_2026 = 0

for r in datos:
    if len(r) < 9:
        continue
    consecutivo = r[0]
    fecha = r[1]
    hallazgo = r[4] if len(r) > 4 else ""
    ubicacion = r[6] if len(r) > 6 else ""
    costo_str = r[8] if len(r) > 8 else "0"
    
    # Excluir acumulado 2025
    if "Consolidado Denuncias 2025" in hallazgo or str(fecha).startswith("2025"):
        continue
        
    c_clean = re.sub(r"[^0-9]", "", str(costo_str))
    costo = float(c_clean) if c_clean else 0.0
    costo_total_2026 += costo
    
    evento = {
        "consecutivo": consecutivo,
        "fecha": fecha,
        "ubicacion": ubicacion,
        "hallazgo": hallazgo,
        "costo": costo
    }
    eventos_2026.append(evento)
    
    # Match con Comuna 3
    ub_nums = sorted([int(n) for n in re.findall(r"\b\d+\b", ubicacion.upper())])
    match_c3 = False
    if len(ub_nums) >= 2:
        ub_pair = tuple(ub_nums[:2])
        for p_pair, c_norm, barrio in c3_patterns:
            if ub_pair == p_pair:
                evento["cruce_oficial"] = c_norm
                evento["barrio"] = barrio
                eventos_c3.append(evento)
                match_c3 = True
                break
    if not match_c3:
        for p_pair, c_norm, barrio in c3_patterns:
            if c_norm in ubicacion.upper():
                evento["cruce_oficial"] = c_norm
                evento["barrio"] = barrio
                eventos_c3.append(evento)
                break

print("\n======================================================================")
print("🔍 BALANCE DETALLADO AÑO 2026 (DENUNCIAS RADICADAS)")
print("======================================================================")
print(f"  • Total Denuncias / Eventos 2026: {len(eventos_2026)}")
print(f"  • Costo Total Acumulado 2026:    ${costo_total_2026:,.2f} COP")
prom = costo_total_2026 / len(eventos_2026) if eventos_2026 else 0
print(f"  • Costo Promedio por Evento:     ${prom:,.2f} COP")

print("\n======================================================================")
print(f"📍 AFECTACIONES EN COMUNA 3 ({len(eventos_c3)} Casos Detectados)")
print("======================================================================")
costo_c3 = sum(e["costo"] for e in eventos_c3)
for e in eventos_c3:
    print(f"  • Denuncia #{e['consecutivo']} | {e['fecha']} | {e['ubicacion']} | Barrio: {e.get('barrio', 'Centro')} | ${e['costo']:,.2f} COP")
    print(f"    Daño: {e['hallazgo'][:70]}...")
print("----------------------------------------------------------------------")
print(f"  💰 Costo Total de Vandalismo en Comuna 3: ${costo_c3:,.2f} COP")
prom_c3 = costo_c3 / len(eventos_c3) if eventos_c3 else 0
print(f"  📊 Costo Promedio en Comuna 3:            ${prom_c3:,.2f} COP")
print("======================================================================")
