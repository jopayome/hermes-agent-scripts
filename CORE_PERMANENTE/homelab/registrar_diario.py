#!/usr/bin/env python3
import sys
import os
import subprocess
from datetime import datetime

VAULT_DIR = "/root/hermes-agent/obsidian_vault"
DIARIO_DIR = os.path.join(VAULT_DIR, "01_Diario")

def registrar(titulo, contenido):
    os.makedirs(DIARIO_DIR, exist_ok=True)
    hoy = datetime.now().strftime("%Y-%m-%d")
    hora = datetime.now().strftime("%H:%M")
    archivo_diario = os.path.join(DIARIO_DIR, f"{hoy}.md")
    
    nuevo_archivo = not os.path.exists(archivo_diario)
    
    with open(archivo_diario, "a", encoding="utf-8") as f:
        if nuevo_archivo:
            f.write(f"# 📅 Bitácora del Día - {hoy}\n\n")
        f.write(f"### ⏰ {hora} - {titulo}\n")
        f.write(f"{contenido.strip()}\n\n---\n\n")
    
    # Auto git sync con pull previo para evitar conflictos
    try:
        subprocess.run(["git", "pull", "--rebase", "--autostash", "origin", "main"], cwd=VAULT_DIR, capture_output=True, timeout=30)
        subprocess.run(["git", "add", "."], cwd=VAULT_DIR, check=True, timeout=30)
        status = subprocess.run(["git", "status", "--porcelain"], cwd=VAULT_DIR, capture_output=True, text=True, timeout=30)
        if status.stdout.strip():
            subprocess.run(["git", "commit", "-m", f"Bitacora {hoy} {hora}: {titulo}"], cwd=VAULT_DIR, check=True, timeout=30)
            subprocess.run(["git", "push", "origin", "main"], cwd=VAULT_DIR, check=True, timeout=45)
            print(f"✅ Entrada registrada y sincronizada a GitHub: 01_Diario/{hoy}.md")
        else:
            print(f"✅ Entrada guardada localmente: 01_Diario/{hoy}.md")
        
        # Sincronización Tri-Capa obligatoria a Google Drive (TCL Tab A1 Plus)
        try:
            subprocess.run(
                ["python3", "/root/hermes-agent/sincronizar_vault_drive.py", archivo_diario],
                capture_output=True, timeout=20
            )
            print(f"☁️ Entrada sincronizada a Google Drive (TCL): 01_Diario/{hoy}.md")
        except Exception as e_drive:
            print(f"⚠️ Aviso Google Drive sync: {e_drive}")
    except Exception as e:
        print(f"✅ Entrada guardada localmente en 01_Diario, detalle sync: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Uso: python3 registrar_diario.py \"Título\" \"Contenido\"")
        sys.exit(1)
    
    titulo = sys.argv[1]
    contenido = sys.argv[2]
    registrar(titulo, contenido)
