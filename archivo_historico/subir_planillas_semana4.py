#!/usr/bin/env python3
import os
import json
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

TOKEN_PATH = Path("/root/.hermes/google_token.json")
FICHAS_FOLDER_ID = "1xIxmzFMT4IeyD8d9KC_tqwqEF-A2RQz5"  # Fichas de inspección Técnica
PLANILLAS_DIR = Path("/tmp/planillas_semana4")
OUT_JSON = Path("/root/hermes-agent/planillas_semana4.json")

PAGES_INFO = [
    {"page": "p-1.jpg", "ficha": 35, "cruce": "C14 K66", "name": "Planilla_Escaneada_Ficha35_C14_K66.jpg"},
    {"page": "p-2.jpg", "ficha": 36, "cruce": "C14 K56", "name": "Planilla_Escaneada_Ficha36_C14_K56.jpg"},
    {"page": "p-3.jpg", "ficha": 37, "cruce": "C14 K44", "name": "Planilla_Escaneada_Ficha37_C14_K44.jpg"},
    {"page": "p-4.jpg", "ficha": 38, "cruce": "C14 K39", "name": "Planilla_Escaneada_Ficha38_C14_K39.jpg"},
    {"page": "p-5.jpg", "ficha": 39, "cruce": "C10 K66", "name": "Planilla_Escaneada_Ficha39_C10_K66.jpg"},
    {"page": "p-6.jpg", "ficha": 40, "cruce": "C10 K56", "name": "Planilla_Escaneada_Ficha40_C10_K56.jpg"},
    {"page": "p-7.jpg", "ficha": 41, "cruce": "C10 K39", "name": "Planilla_Escaneada_Ficha41_C10_K39.jpg"},
    {"page": "p-8.jpg", "ficha": 42, "cruce": "C10 K32", "name": "Planilla_Escaneada_Ficha42_C10_K32.jpg"},
]

def main():
    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
    drive = build("drive", "v3", credentials=creds)

    results = {}
    for item in PAGES_INFO:
        local_file = PLANILLAS_DIR / item["page"]
        drive_name = item["name"]

        ex = drive.files().list(
            q=f"'{FICHAS_FOLDER_ID}' in parents and name='{drive_name}' and trashed=false",
            fields="files(id, name, thumbnailLink, webViewLink)"
        ).execute().get("files", [])

        if ex:
            f = ex[0]
            print(f"Existe: {drive_name} -> {f['id']}")
        else:
            media = MediaFileUpload(str(local_file), mimetype="image/jpeg", resumable=True)
            f = drive.files().create(
                body={"name": drive_name, "parents": [FICHAS_FOLDER_ID]},
                media_body=media,
                fields="id, name, thumbnailLink, webViewLink"
            ).execute()
            print(f"Subido: {drive_name} -> {f['id']}")

        try:
            drive.permissions().create(fileId=f["id"], body={"type": "anyone", "role": "reader"}).execute()
        except Exception:
            pass

        meta = drive.files().get(fileId=f["id"], fields="thumbnailLink, webViewLink").execute()
        tlink = meta.get("thumbnailLink", "")
        if "=s220" in tlink:
            tlink = tlink.replace("=s220", "=s1200")

        results[item["cruce"]] = {
            "ficha": item["ficha"],
            "id": f["id"],
            "name": drive_name,
            "webViewLink": meta.get("webViewLink", ""),
            "thumb": tlink
        }

    with open(OUT_JSON, "w") as fp:
        json.dump(results, fp, indent=2)

    print(f"\n✅ Guardado exitosamente {OUT_JSON} con {len(results)} planillas!")

if __name__ == "__main__":
    main()
