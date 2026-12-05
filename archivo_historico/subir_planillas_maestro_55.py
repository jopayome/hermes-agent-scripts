#!/usr/bin/env python3
import sys
import os
from pathlib import Path

# Setup paths for Google API
sys.path.insert(0, "/root/.hermes/skills/productivity/google-workspace/scripts")
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from _hermes_home import get_hermes_home

def main():
    docx_path = "/tmp/Planillas_Campo_Maestro_55_Intersecciones.docx"
    if not os.path.exists(docx_path):
        print(f"Error: {docx_path} no existe.")
        sys.exit(1)

    token_path = get_hermes_home() / "google_token.json"
    creds = Credentials.from_authorized_user_file(str(token_path))
    drive_service = build("drive", "v3", credentials=creds)

    folder_ssi_id = "1zqlvg4sPr66o0_DS1VS3zuqusfmEjX-B"
    existing_doc_id = "1dUlnl6XBdcrg7eeXkzL7aFq8wh5UIiS3xJNHCPrY8vc"

    media = MediaFileUpload(
        docx_path,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        resumable=True
    )

    if "--new" not in sys.argv and existing_doc_id:
        print(f"Actualizando y reconvirtiendo el Google Doc existente (ID: {existing_doc_id})...")
        doc_file = drive_service.files().update(
            fileId=existing_doc_id,
            media_body=media,
            fields="id, name, webViewLink"
        ).execute()
    else:
        file_metadata = {
            "name": "PLANILLAS DE CAMPO IMPRIMIBLES (DOSSIER MAESTRO 55 INTERSECCIONES) — SSI Cali",
            "mimeType": "application/vnd.google-apps.document",
            "parents": [folder_ssi_id]
        }
        print("Subiendo y convirtiendo a Google Docs el Dossier Maestro de 55 Intersecciones...")
        doc_file = drive_service.files().create(
            body=file_metadata,
            media_body=media,
            fields="id, name, webViewLink"
        ).execute()

    doc_id = doc_file.get("id")
    web_link = doc_file.get("webViewLink")
    pdf_download_link = f"https://docs.google.com/document/d/{doc_id}/export?format=pdf"

    print(f"✅ ¡Dossier Maestro creado exitosamente!")
    print(f"📄 ID: {doc_id}")
    print(f"🔗 Enlace Google Docs: {web_link}")
    print(f"📥 Enlace Descarga Directa PDF: {pdf_download_link}")

    try:
        drive_service.permissions().create(fileId=doc_id, body={'type': 'anyone', 'role': 'reader'}).execute()
        print("🔓 Permiso de lectura pública con enlace habilitado.")
    except Exception as e:
        print(f"Nota permisos: {e}")

    result = {
        "doc_id": doc_id,
        "web_link": web_link,
        "pdf_link": pdf_download_link
    }
    with open("/tmp/planillas_maestro_info.json", "w") as f:
        import json
        json.dump(result, f, indent=2)

if __name__ == "__main__":
    main()
