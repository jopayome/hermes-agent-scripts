#!/usr/bin/env python3
import os
import json
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

TOKEN_PATH = Path("/root/.hermes/google_token.json")
FICHAS_FOLDER_ID = "1xIxmzFMT4IeyD8d9KC_tqwqEF-A2RQz5" # Fichas de inspección Técnica
PLANILLAS_DIR = Path("/tmp/planillas_semana3")
OUT_JSON = Path("/root/hermes-agent/planillas_semana3.json")

# Map of pages to metadata
PAGES_INFO = [
    {"page": "page-01.jpg", "ficha": 31, "cruce": "C13 C14", "name": "Planilla_Escaneada_Ficha31_C13_C14.jpg"},
    {"page": "page-02.jpg", "ficha": 32, "cruce": "C13 D23", "name": "Planilla_Escaneada_Ficha32_C13_D23.jpg"},
    {"page": "page-03.jpg", "ficha": 33, "cruce": "C13 K23", "name": "Planilla_Escaneada_Ficha33_C13_K23.jpg"},
    {"page": "page-04.jpg", "ficha": 46, "cruce": "C23/25 K23", "name": "Planilla_Escaneada_Ficha46_C23_K23.jpg"},
    {"page": "page-05.jpg", "ficha": 47, "cruce": "C28 TV25", "name": "Planilla_Escaneada_Ficha47_C28_TV25.jpg"},
    {"page": "page-06.jpg", "ficha": 48, "cruce": "T25 K23", "name": "Planilla_Escaneada_Ficha48_T25_K23.jpg"},
    {"page": "page-07.jpg", "ficha": 49, "cruce": "C33C K23", "name": "Planilla_Escaneada_Ficha49_C33C_K23.jpg"},
    {"page": "page-08.jpg", "ficha": 51, "cruce": "C34 K23", "name": "Planilla_Escaneada_Ficha51_C34_K23.jpg"},
    {"page": "page-09.jpg", "ficha": 52, "cruce": "C44 K23", "name": "Planilla_Escaneada_Ficha52_C44_K23.jpg"},
    {"page": "page-10.jpg", "ficha": 53, "cruce": "C52 K23", "name": "Planilla_Escaneada_Ficha53_C52_K23.jpg"},
    {"page": "page-11.jpg", "ficha": 54, "cruce": "C30 TV25", "name": "Planilla_Escaneada_Ficha54_C30_TV25.jpg"},
    {"page": "page-12.jpg", "ficha": 50, "cruce": "T29 K23", "name": "Planilla_Escaneada_Ficha50_T29_K23.jpg"},
    {"page": "page-13.jpg", "ficha": 44, "cruce": "C25 K5", "name": "Planilla_Escaneada_Ficha44_C25_K5.jpg"},
    {"page": "page-14.jpg", "ficha": 45, "cruce": "C25/26 K10", "name": "Planilla_Escaneada_Ficha45_C25_K10.jpg"},
    {"page": "page-15.jpg", "ficha": 34, "cruce": "C13 K20", "name": "Planilla_Escaneada_Ficha34_C13_K20.jpg"},
    {"page": "page-16.jpg", "ficha": 43, "cruce": "C25/26 K8", "name": "Planilla_Escaneada_Ficha43_C25_K8.jpg"}
]

def main():
    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
    drive = build("drive", "v3", credentials=creds)

    results = {}
    for item in PAGES_INFO:
        local_file = PLANILLAS_DIR / item["page"]
        drive_name = item["name"]

        # Check if already exists in FICHAS_FOLDER_ID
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

        # Ensure public read permissions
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
