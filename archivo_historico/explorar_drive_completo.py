#!/usr/bin/env python3
"""
Explorador de Google Drive (Mi Unidad + Compartidos Conmigo + Unidades Compartidas)
"""
import sys
import json
sys.path.append('/root/.hermes/skills/productivity/google-workspace/scripts')
from google_api import build_service

def explorar():
    service = build_service('drive', 'v3')

    # 1. Unidades Compartidas
    drives_res = service.drives().list(pageSize=50).execute()
    drives = drives_res.get('drives', [])
    print(f"=== UNIDADES COMPARTIDAS ENCONTRADAS ({len(drives)}) ===")
    for d in drives:
        print(f"🏢 [Shared Drive] {d.get('name')} | ID: {d.get('id')}")

    # 2. Compartidos Conmigo
    shared_res = service.files().list(
        q="sharedWithMe = true and trashed = false",
        pageSize=50,
        fields="files(id, name, mimeType, modifiedTime)"
    ).execute()
    shared_files = shared_res.get('files', [])
    print(f"\n=== COMPARTIDOS CONMIGO ({len(shared_files)}) ===")
    for f in shared_files:
        print(f"📄 [Compartido] {f.get('name')} | Tipo: {f.get('mimeType')}")

if __name__ == '__main__':
    explorar()
