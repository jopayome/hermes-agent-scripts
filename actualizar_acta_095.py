#!/usr/bin/env python3
import os, sys, requests
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request

TOKEN_PATH = Path("/root/.hermes/google_token.json")
creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
if creds.expired and creds.refresh_token:
    creds.refresh(Request())

docs = build("docs", "v1", credentials=creds)
drive = build("drive", "v3", credentials=creds)

DOC_ID = "1izcy7WPmCJdBAtzEmEmBOY9xTSaFT3PP9KDkHO-iEHs"
PDF_ID = "15In-CDUMcGkD8DQMb70Gw0HSG9tuRLYL"
DEST_FOLDER_ID = "1FHgNwNYF0B-hGRWN-hDyJ7ssefPNhM3B"

print("🔄 Actualizando consecutivo oficial en Google Doc...")

# 1. Replace text in Google Doc
doc = docs.documents().get(documentId=DOC_ID).execute()

# Search for the exact string in the header cell
target_str = None
for el in doc.get("body", {}).get("content", []):
    if "table" in el:
        for r in el["table"].get("tableRows", []):
            for cell in r.get("tableCells", []):
                for cel in cell.get("content", []):
                    if "paragraph" in cel:
                        t = "".join(e.get("textRun", {}).get("content", "") for e in cel["paragraph"].get("elements", []))
                        if "ACTA No." in t and ("087" in t or "096" in t or "4152" in t):
                            target_str = t.strip()
                            print(f"  Encontrado en celda: {repr(target_str)}")
                            break

reqs = []
if target_str:
    reqs.append({
        "replaceAllText": {
            "containsText": {"text": target_str, "matchCase": False},
            "replaceText": "ACTA No. 4152.010.14.12.095."
        }
    })
else:
    # Generic replacement
    reqs.append({
        "replaceAllText": {
            "containsText": {"text": "4152.010.14.12.0.096", "matchCase": False},
            "replaceText": "4152.010.14.12.095."
        }
    })
    reqs.append({
        "replaceAllText": {
            "containsText": {"text": "4152.010.14.12.087", "matchCase": False},
            "replaceText": "4152.010.14.12.095."
        }
    })

res = docs.documents().batchUpdate(documentId=DOC_ID, body={"requests": reqs}).execute()
print("✅ Consecutivo actualizado a ACTA No. 4152.010.14.12.095. en Google Doc.")

# 2. Export updated PDF via stream HTTP
print("📄 Exportando nuevo PDF con consecutivo 095...")
if creds.expired and creds.refresh_token:
    creds.refresh(Request())
export_url = f"https://docs.google.com/document/d/{DOC_ID}/export?format=pdf"
r = requests.get(export_url, headers={"Authorization": f"Bearer {creds.token}"}, stream=True)
r.raise_for_status()

new_pdf_name = "ACTA 095 - Verificación en Campo Inventario SSI Corredor 2 y Remanentes (14 Fichas Técnicas con Diagnóstico de Mantenimiento).pdf"
local_pdf = f"/tmp/{new_pdf_name}"
with open(local_pdf, "wb") as fh:
    for chunk in r.iter_content(chunk_size=65536):
        if chunk:
            fh.write(chunk)

pdf_size_mb = os.path.getsize(local_pdf) / (1024 * 1024)
print(f"  ✓ PDF generado: {local_pdf} ({pdf_size_mb:.2f} MB)")

# 3. Update existing PDF in Drive (keeps ID and updates binary and name)
print("⬆️ Actualizando archivo PDF en Google Drive...")
media = MediaFileUpload(local_pdf, mimetype="application/pdf", resumable=True)
updated_pdf = drive.files().update(
    fileId=PDF_ID,
    body={"name": new_pdf_name},
    media_body=media,
    fields="id, name, webViewLink"
).execute()

print(f"✅ PDF Actualizado exitosamente:")
print(f"  • Nombre: {updated_pdf['name']}")
print(f"  • ID: {updated_pdf['id']}")
print(f"  • Link: {updated_pdf['webViewLink']}")
