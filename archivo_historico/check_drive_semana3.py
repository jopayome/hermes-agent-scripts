import os, sys
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google.auth.transport.requests import Request

TOKEN_PATH = Path("/root/.hermes/google_token.json")
creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
if creds.expired and creds.refresh_token:
    creds.refresh(Request())
drive = build("drive", "v3", credentials=creds)

queries = ["C13", "C25", "C23", "TV", "C34", "C44", "C52"]
for q in queries:
    res = drive.files().list(
        q=f"name contains '{q}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false",
        fields="files(id, name, parents)"
    ).execute()
    files = res.get("files", [])
    print(f"=== Query: {q} ({len(files)} encontrados) ===")
    for f in files:
        fname = f.get("name", "")
        if any(term in fname for term in ["C14", "D23", "K23", "K20", "K5", "K8", "K10", "25", "34", "44", "52", "33", "29"]):
            print(f"  {fname} -> ID: {f.get('id')}")
