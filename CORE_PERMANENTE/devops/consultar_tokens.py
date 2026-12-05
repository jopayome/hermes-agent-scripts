#!/usr/bin/env python3
"""
consultar_tokens.py - Telemetría Integral de Hermes Agent:
1. Estado Financiero en Vivo de Google Cloud (Ciclo día 12, saldo de $10 USD y semáforo).
2. Telemetría de Sesión y Base de Datos Interna (/root/.hermes/state.db).
"""

import sys
import json
import sqlite3
from datetime import datetime

# Importar el auditor de Google Cloud
try:
    import consultar_consumo_gcp as gcp_monitor
except ImportError:
    gcp_monitor = None

DB_PATH = "/root/.hermes/state.db"
TRM_COP = 4200.0

def obtener_datos_locales():
    try:
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        cursor = conn.cursor()
        
        # Sesion reciente
        cursor.execute("""
            SELECT id, source, model, input_tokens, output_tokens, estimated_cost_usd, started_at
            FROM sessions
            ORDER BY started_at DESC
            LIMIT 1
        """)
        row = cursor.fetchone()
        sesion_actual = None
        if row:
            sesion_actual = {
                "session_id": row[0],
                "source": row[1],
                "model": row[2] or "gemini-2.5-flash",
                "input_tokens": row[3] or 0,
                "output_tokens": row[4] or 0,
                "total_tokens": (row[3] or 0) + (row[4] or 0),
                "cost_usd": round(row[5] or 0.0, 4),
                "started_at": datetime.fromtimestamp(row[6]).strftime("%Y-%m-%d %H:%M:%S") if row[6] else "N/A"
            }
            
        cursor.execute("""
            SELECT COUNT(*), SUM(input_tokens), SUM(output_tokens), SUM(estimated_cost_usd)
            FROM sessions
        """)
        tot = cursor.fetchone()
        acumulado = {
            "total_sesiones": tot[0] or 0,
            "total_tokens": (tot[1] or 0) + (tot[2] or 0),
            "total_cost_usd": round(tot[3] or 0.0, 4)
        }
        conn.close()
        return {"sesion_reciente": sesion_actual, "acumulado": acumulado}
    except Exception as e:
        return {"error": str(e)}

def main():
    as_json = "--json" in sys.argv
    gcp_data = gcp_monitor.consultar_metricas_completas() if gcp_monitor else None
    local_data = obtener_datos_locales()

    if as_json:
        res = {"gcp": gcp_data, "local": local_data}
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return

    # Si hay datos de GCP, imprimimos el tablero ejecutivo oficial
    if gcp_data:
        gcp_monitor.imprimir_reporte(gcp_data)
    else:
        print("⚠️ No se pudieron obtener las métricas remotas de Google Cloud.")

    # Complemento de la sesión activa de Hermes
    print(" 🖥️  TELEMETRÍA INTERNA DE HERMES (VPS):")
    if local_data and "sesion_reciente" in local_data and local_data["sesion_reciente"]:
        s = local_data["sesion_reciente"]
        print(f"    • Sesión activa: `{s['session_id'][:8]}...` ({s['source'].upper()}) | Modelo: `{s['model']}`")
        print(f"    • Tokens en sesión: {s['total_tokens']:,} (In: {s['input_tokens']:,} | Out: {s['output_tokens']:,})")
    print("=" * 70)

if __name__ == "__main__":
    main()
