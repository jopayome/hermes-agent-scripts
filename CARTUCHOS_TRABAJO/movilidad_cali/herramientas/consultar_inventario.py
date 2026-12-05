#!/usr/bin/env python3
import sys
import sqlite3
import re
import json

DB_PATH = "/root/hermes-agent/inventario_ssi.db"

def consultar(sql, as_json=False, mostrar_todos=False):
    try:
        conn = sqlite3.connect(DB_PATH)
        if as_json:
            conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        
        if sql.strip().lower() in ["schema", "--schema", "columnas", "columns", "tablas"]:
            cur.execute("PRAGMA table_info(red_semaforica_523);")
            cols_red = cur.fetchall()
            cur.execute("PRAGMA table_info(inventario_ssi);")
            cols_ssi = cur.fetchall()
            
            if as_json:
                res = {
                    "red_semaforica_523": [{"name": c[1], "type": c[2]} for c in cols_red],
                    "inventario_ssi": [{"name": c[1], "type": c[2]} for c in cols_ssi]
                }
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                print("=================================================================")
                print("🏛️ TABLA 1: red_semaforica_523 (523 intersecciones de toda Cali)")
                print("   Uso: Consultas de red, cruces, comunas, marcas de control,")
                print("        central (SCALA/RTS/LOCAL), responsable (Secretaría/SSI).")
                for c in cols_red:
                    print(f"   • {c[1]} ({c[2]})")
                print("\n📦 TABLA 2: inventario_ssi (3.917 insumos y seriales del proyecto SSI)")
                print("   Uso: Consultas de insumos detallados (tarjetas, switches,")
                print("        UPS APC, gabinetes, seriales de fábrica).")
                for c in cols_ssi:
                    nota = ""
                    if c[1] == "digite_serial_si_es_el_caso":
                        nota = "  <-- ⭐ SERIAL REAL (Cámaras FLIR, radares, periféricos)"
                    elif c[1] == "serial_del_insumo":
                        nota = "  <-- (Atención: para cámaras y algunos equipos dice 'Aplica')"
                    print(f"   • {c[1]} ({c[2]}){nota}")
                print("=================================================================")
            conn.close()
            return

        sql_fixed = sql
        for sin_tilde, con_tilde in [("ubicacion", "[ubicación]"), ("descripcion", "[descripción]"), ("codigo", "[código]")]:
            sql_fixed = re.sub(r"\b" + sin_tilde + r"\b", con_tilde, sql_fixed, flags=re.IGNORECASE)
        
        cur.execute(sql_fixed)
        if as_json:
            filas = [dict(row) for row in cur.fetchall()]
            conn.close()
            print(json.dumps(filas, ensure_ascii=False, indent=2))
        else:
            filas = cur.fetchall()
            conn.close()
            print(f"✅ Consulta ejecutada con éxito ({len(filas)} resultados):")
            limite = len(filas) if (len(filas) <= 100 or mostrar_todos) else 50
            for f in filas[:limite]:
                print("  •", f)
            if len(filas) > limite:
                print(f"  ... y {len(filas) - limite} registros más (usa --all para ver todos o LIMIT en el SQL).")
    except Exception as e:
        if as_json:
            print(json.dumps({"error": str(e)}, ensure_ascii=False), file=sys.stderr)
            sys.exit(1)
        else:
            print(f"❌ Error ejecutando SQL: {e}")
            sys.exit(1)

if __name__ == "__main__":
    as_json = "--json" in sys.argv[1:]
    mostrar_todos = "--all" in sys.argv[1:] or "--todos" in sys.argv[1:]
    args = [a for a in sys.argv[1:] if a not in ("--json", "--all", "--todos")]
    
    if not args:
        if as_json:
            print(json.dumps({"error": "Falta la consulta SQL"}))
        else:
            print("Uso: python3 /root/hermes-agent/consultar_inventario.py \"SELECT ...\" [--json] [--all]")
            print("Ver esquema: python3 /root/hermes-agent/consultar_inventario.py schema")
        sys.exit(1)
    
    consulta_sql = args[0]
    consultar(consulta_sql, as_json=as_json, mostrar_todos=mostrar_todos)
