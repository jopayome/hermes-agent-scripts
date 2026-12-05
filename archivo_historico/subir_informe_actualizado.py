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

drive = build("drive", "v3", credentials=creds)

DOCX_LOCAL = "/tmp/Informe_SSI_2026_11_11_Actualizado.docx"
GDOC_ID = "1ncmtqgNCeNwZ_6dHvxHNe0FubZU4i3ZlUO4r9yuZOGA"
PDF_ID = "16tNzdBO6wvE4mGTUwNFYmHUQVMMFMvfA"
RAW_DOCX_ID = "1PBwmItvCOL3j1OnFEcfqzlgt_5YMeqpT"

doc_name = "Informe de Seguimiento y Recepción de Elementos SSI - 2026 11 11 (Actualizado 55 Cruces)"
pdf_name = "Informe de Seguimiento y Recepción de Elementos SSI - 2026 11 11 (Actualizado 55 Cruces).pdf"

# 1. Update Google Doc in-place from .docx
print("📄 Actualizando Google Doc en sitio...")
media_docx = MediaFileUpload(
    DOCX_LOCAL,
    mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    resumable=True
)

gdoc = drive.files().update(
    fileId=GDOC_ID,
    body={"name": doc_name},
    media_body=media_docx,
    fields="id, name, webViewLink"
).execute()

print(f"✅ Google Doc Actualizado: {gdoc['name']}")
print(f"  • ID: {gdoc['id']}")
print(f"  • Link: {gdoc['webViewLink']}")

# 2. Export as PDF
print("📄 Exportando PDF vía stream HTTP...")
if creds.expired and creds.refresh_token:
    creds.refresh(Request())

export_url = f"https://docs.google.com/document/d/{GDOC_ID}/export?format=pdf"
r = requests.get(export_url, headers={"Authorization": f"Bearer {creds.token}"}, stream=True)
r.raise_for_status()

local_pdf = f"/tmp/{pdf_name}"
with open(local_pdf, "wb") as f:
    for chunk in r.iter_content(chunk_size=65536):
        if chunk:
            f.write(chunk)

pdf_size_mb = os.path.getsize(local_pdf) / (1024 * 1024)
print(f"  ✓ PDF generado: {local_pdf} ({pdf_size_mb:.2f} MB)")

# 3. Update PDF in-place on Drive
media_pdf = MediaFileUpload(local_pdf, mimetype="application/pdf", resumable=True)
pdf_file = drive.files().update(
    fileId=PDF_ID,
    body={"name": pdf_name},
    media_body=media_pdf,
    fields="id, name, webViewLink"
).execute()

print(f"✅ PDF Oficial Actualizado: {pdf_file['name']}")
print(f"  • ID: {pdf_file['id']}")
print(f"  • Link: {pdf_file['webViewLink']}")

# 4. Update raw .docx in-place on Drive
media_raw_docx = MediaFileUpload(
    DOCX_LOCAL,
    mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    resumable=True
)
raw_docx = drive.files().update(
    fileId=RAW_DOCX_ID,
    body={"name": "Informe SSI - 2026 11 11 (Completado Tabla 5.4).docx"},
    media_body=media_raw_docx,
    fields="id, name, webViewLink"
).execute()

print(f"✅ Word .docx Actualizado en Drive: {raw_docx['name']}")
print(f"  • ID: {raw_docx['id']}")
print(f"  • Link: {raw_docx['webViewLink']}")
