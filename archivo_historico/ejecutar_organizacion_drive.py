import sys
import os
import json
import time

sys.path.append('/root/.hermes/skills/productivity/google-workspace/scripts')
from google_api import build_service

service = build_service('drive', 'v3')

plan_file = '/root/hermes-agent/plan_organizacion_drive_jev.json'
if not os.path.exists(plan_file):
    print(f"Error: no existe {plan_file}")
    sys.exit(1)

with open(plan_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

plan = data.get('plan', [])
print(f"=== EJECUTANDO MOVIMIENTO DE {len(plan)} ARCHIVOS CLASIFICADOS POR JEV ===")

exitos = 0
errores = 0

for idx, item in enumerate(plan, 1):
    file_id = item['id']
    name = item['name']
    target_id = item['destino_id']
    target_folder = item['destino_carpeta']
    
    try:
        # Obtener los padres actuales
        f_meta = service.files().get(fileId=file_id, fields='id, name, parents').execute()
        current_parents = f_meta.get('parents', [])
        
        if target_id in current_parents:
            print(f"[{idx}/{len(plan)}] ℹ️ Ya está en destino: '{name}'")
            exitos += 1
            continue
            
        remove_parents_str = ",".join(current_parents) if current_parents else None
        
        # Mover archivo
        if remove_parents_str:
            service.files().update(
                fileId=file_id,
                addParents=target_id,
                removeParents=remove_parents_str,
                fields='id, parents',
                supportsAllDrives=True
            ).execute()
        else:
            service.files().update(
                fileId=file_id,
                addParents=target_id,
                fields='id, parents',
                supportsAllDrives=True
            ).execute()
            
        print(f"[{idx}/{len(plan)}] ✅ Movido con éxito: '{name}' -> 📁 {target_folder}")
        exitos += 1
    except Exception as e:
        print(f"[{idx}/{len(plan)}] ❌ Error moviendo '{name}': {e}")
        errores += 1

print(f"\n=== RESUMEN EJECUCIÓN ===")
print(f"Total procesados: {len(plan)}")
print(f"Exitosos: {exitos}")
print(f"Errores: {errores}")
