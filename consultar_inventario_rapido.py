#!/usr/bin/env python3
import sys
import sqlite3

DB_PATH = "/root/hermes-agent/inventario_ssi.db"

def obtener_serial(r):
    # r[1] = serial_del_insumo, r[2] = digite_serial_si_es_el_caso
    s2 = str(r[2]).strip() if r[2] is not None else ""
    s1 = str(r[1]).strip() if r[1] is not None else ""
    if s2 and s2.lower() not in ["aplica", "none", "nan", ""]:
        return s2
    if s1 and s1.lower() not in ["aplica", "none", "nan", ""]:
        return s1
    return "S/N"

def buscar(termino):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    t = termino.lower().strip()
    
    # 1. Controladores
    if "controlador" in t:
        if "16" in t:
            cur.execute('SELECT descripción, serial_del_insumo, digite_serial_si_es_el_caso, estado_funcional_del_insumo, observaciones FROM inventario_ssi WHERE descripción LIKE "%16 GRUPOS%" AND ubicación="BODEGA-CALI"')
        elif "32" in t:
            cur.execute('SELECT descripción, serial_del_insumo, digite_serial_si_es_el_caso, estado_funcional_del_insumo, observaciones FROM inventario_ssi WHERE descripción LIKE "%32 GRUPOS%" AND ubicación="BODEGA-CALI"')
        else:
            cur.execute('SELECT descripción, serial_del_insumo, digite_serial_si_es_el_caso, estado_funcional_del_insumo, observaciones FROM inventario_ssi WHERE descripción LIKE "%CONTROLADOR%" AND ubicación="BODEGA-CALI"')
        rows = cur.fetchall()
        if rows:
            res = ["🚦 Controladores en Bodega (Peritaje CCD):"]
            for r in rows:
                serial = obtener_serial(r)
                obs = f"\n   ⚠️ Alerta: {r[4]}" if r[4] else ""
                res.append(f"• {r[0]}:\n   - Serial: `{serial}`\n   - Estado técnico CCD: **{r[3]}**{obs}")
            return "\n\n".join(res)
            
    # 2. Equipos críticos en bodega
    criticos = [
        ("switch", "SWITCH%"),
        ("ups", "UPS%"),
        ("ptz", "%PTZ%"),
        ("anpr", "%ANPR%"),
        ("bluetooth", "%BLUETOOTH%")
    ]
    for palabra, filtro in criticos:
        if palabra in t:
            cur.execute(f'SELECT descripción, serial_del_insumo, digite_serial_si_es_el_caso FROM inventario_ssi WHERE ubicación="BODEGA-CALI" AND descripción LIKE "{filtro}"')
            rows = cur.fetchall()
            if rows:
                seriales = [obtener_serial(r) for r in rows if obtener_serial(r) != "S/N"]
                muestra = ", ".join([f"`{s}`" for s in seriales[:6]])
                extra = f" (+{len(seriales)-6} más)" if len(seriales) > 6 else ""
                return f"📦 **{rows[0][0]} en Bodega:**\n• Total: **{len(rows)} unidades**\n• Seriales CCD: {muestra}{extra}"

    # 3. Búsqueda libre
    cur.execute('SELECT ubicación, descripción, serial_del_insumo, digite_serial_si_es_el_caso, estado_funcional_del_insumo FROM inventario_ssi WHERE digite_serial_si_es_el_caso LIKE ? OR serial_del_insumo LIKE ? OR descripción LIKE ? LIMIT 5', (f"%{termino}%", f"%{termino}%", f"%{termino}%"))
    rows = cur.fetchall()
    if rows:
        res = [f"🔍 Resultados para '{termino}':"]
        for r in rows:
            serial = obtener_serial((r[0], r[2], r[3]))
            res.append(f"• [{r[0]}] {r[1]} | Serial: `{serial}` | Estado: {r[4]}")
        return "\n".join(res)
        
    return f"No se encontraron coincidencias para '{termino}' en el inventario SSI."

if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(buscar(" ".join(sys.argv[1:])))
    else:
        print("Uso: python3 consultar_inventario_rapido.py <termino>")
