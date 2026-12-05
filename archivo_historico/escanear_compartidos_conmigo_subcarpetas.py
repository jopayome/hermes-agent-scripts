#!/usr/bin/env python3
"""
Escaneo profundo de 'Compartidos Conmigo' y sus subcarpetas
Muestra el árbol de carpetas de Julián Isaza y demás colaboradores de Movilidad.
"""
import sys
import json
sys.path.append('/root/.hermes/skills/productivity/google-workspace/scripts')
from google_api import build_service

def escanear():
    service = build_service('drive', 'v3')

    # Obtener todas las carpetas y archivos compartidos conmigo
    res = service.files().list(
        q="sharedWithMe = true and trashed = false",
        pageSize=100,
        fields="files(id, name, mimeType, owners, modifiedTime)"
    ).execute()

    items = res.get("files", [])
    print(f"Total elementos raíz en 'Compartidos Conmigo': {len(items)}")

    reporte = {
        "movilidad_compartidos": [],
        "personal_o_externo": []
    }

    carpetas_a_explorar = []

    for item in items:
        name = item.get("name", "")
        mime = item.get("mimeType", "")
        fid = item.get("id")
        owners = [o.get("displayName", o.get("emailAddress", "")) for o in item.get("owners", [])]
        owner_name = ", ".join(owners)

        # Clasificación inicial
        es_personal = any(k in name.lower() for k in ["backtesting", "fotos samuel", "fotos familia", "ecom legends", "menú bbx", "linkeding", "cop16"])
        
        if es_personal:
            reporte["personal_o_externo"].append({"id": fid, "name": name, "owner": owner_name})
        else:
            reporte["movilidad_compartidos"].append({
                "id": fid,
                "name": name,
                "mimeType": mime,
                "owner": owner_name
            })
            if mime == "application/vnd.google-apps.folder":
                carpetas_a_explorar.append({"id": fid, "name": name, "owner": owner_name})

    print(f"\nCarpetas de Movilidad para explorar subcarpetas: {len(carpetas_a_explorar)}")
    
    arbol_subcarpetas = {}

    for c in carpetas_a_explorar:
        cid = c["id"]
        cname = c["name"]
        try:
            sub_res = service.files().list(
                q=f"'{cid}' in parents and trashed = false",
                pageSize=50,
                fields="files(id, name, mimeType, size, modifiedTime)"
            ).execute()
            sub_items = sub_res.get("files", [])
            print(f"📁 [{c['owner']}] {cname} -> {len(sub_items)} elementos internos")
            arbol_subcarpetas[cname] = {
                "id": cid,
                "owner": c["owner"],
                "total": len(sub_items),
                "elementos": [{"id": si.get("id"), "name": si.get("name"), "mimeType": si.get("mimeType")} for si in sub_items]
            }
        except Exception as e:
            print(f"   [Error en {cname}]: {e}")

    out_file = "/root/hermes-agent/arbol_compartidos_conmigo.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump({"resumen": reporte, "subcarpetas": arbol_subcarpetas}, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Análisis profundo guardado en: {out_file}")

if __name__ == '__main__':
    escanear()
