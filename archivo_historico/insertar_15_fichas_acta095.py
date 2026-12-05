#!/usr/bin/env python3
"""
Inserta las 15 imágenes recortadas en alta resolución de 'fichas Acta 2.pdf'
(Fichas #13, #14, #15, #17, #18, #20..#24, #26..#30) en la celda izquierda de la última
fila de las 15 tablas fotográficas del Acta 095, reemplazando la 'Nota Técnica...'
por la planilla firmada + pie de figura centrado (igual que en Actas 086, 3 y 4).
Re-exporta el PDF oficial y lo actualiza in-place en Google Drive.
"""
import os
import re
import subprocess
import time
import requests
from PIL import Image, ImageChops
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

TOKEN_PATH = "/root/.hermes/google_token.json"
DOC_ID = "1izcy7WPmCJdBAtzEmEmBOY9xTSaFT3PP9KDkHO-iEHs"
PDF_ID = "15In-CDUMcGkD8DQMb70Gw0HSG9tuRLYL"
LOCAL_PDF = "/root/hermes-agent/entregables_binarios/ACTA_095_Corredor_2_Pasoancho.pdf"
SRC_PDF = "/tmp/fichas_acta2.pdf"
WORK_DIR = "/tmp/fichas_095_hr"

BLACK_RGB = {"red": 0.0, "green": 0.0, "blue": 0.0}

# Mapeo exacto: código de cruce en 'Síntesis de Verificación Técnica (CODE)' -> (pág PDF, ficha_label, caption)
CODE_MAP = {
    "C16 K44":  (1,  "Ficha13_C16_K44",  "Ficha de Inspección Técnica #13 suscrita en sitio (C16 K44)."),
    "C16 K39":  (2,  "Ficha14_C16_K39",  "Ficha de Inspección Técnica #14 suscrita en sitio (C16 K39)."),
    "C13 K103": (3,  "Ficha15_C13_K103", "Ficha de Inspección Técnica #15 suscrita en sitio (C13 K103)."),
    "C13 K100": (5,  "Ficha17_C13_K100", "Ficha de Inspección Técnica #17 suscrita en sitio (C13 K100)."),
    "C13 K98":  (6,  "Ficha18_C13_K98",  "Ficha de Inspección Técnica #18 suscrita en sitio (C13 K98; satélite #19 C13 K97 en anexo Planillas PDF)."),
    "C13 K83":  (8,  "Ficha20_C13_K83",  "Ficha de Inspección Técnica #20 suscrita en sitio (C13 K83)."),
    "C13 K70":  (9,  "Ficha21_C13_K70",  "Ficha de Inspección Técnica #21 suscrita en sitio (C13 K70)."),
    "C11A K70": (10, "Ficha22_C11A_K70", "Ficha de Inspección Técnica #22 suscrita en sitio (C11A K70)."),
    "C13 K66":  (11, "Ficha23_C13_K66",  "Ficha de Inspección Técnica #23 suscrita en sitio (C13 K66)."),
    "C13 K56":  (12, "Ficha24_C13_K56",  "Ficha de Inspección Técnica #24 suscrita en sitio (C13 K56; satélite #25 C13E K56 en anexo Planillas PDF)."),
    "C13 K50":  (14, "Ficha26_C13_K50",  "Ficha de Inspección Técnica #26 suscrita en sitio (C13 K50)."),
    "C13 K44":  (15, "Ficha27_C13_K44",  "Ficha de Inspección Técnica #27 suscrita en sitio (C13 K44)."),
    "C13 K39":  (16, "Ficha28_C13_K39",  "Ficha de Inspección Técnica #28 suscrita en sitio (C13 K39)."),
    "C13 K34":  (17, "Ficha29_C13_K34",  "Ficha de Inspección Técnica #29 suscrita en sitio (C13 K34)."),
    "C13 K32":  (18, "Ficha30_C13_K32",  "Ficha de Inspección Técnica #30 suscrita en sitio (C13 K32)."),
}


def crop_planilla(png_path, out_jpg):
    im = Image.open(png_path).convert("RGB")
    bw = im.convert("L").point(lambda p: 0 if p < 235 else 255)
    bbox = ImageChops.invert(bw).getbbox()
    if bbox:
        x0, y0, x1, y1 = bbox
        px, py = int(im.width * 0.015), int(im.height * 0.015)
        im = im.crop((max(0, x0 - px), max(0, y0 - py), min(im.width, x1 + px), min(im.height, y1 + py)))
    im.save(out_jpg, format="JPEG", quality=91, optimize=True)
    return im.size


def safe_batch(docs, doc_id, reqs):
    if not reqs:
        return
    for i in range(0, len(reqs), 50):
        chunk = reqs[i : i + 50]
        for att in range(4):
            try:
                docs.documents().batchUpdate(documentId=doc_id, body={"requests": chunk}).execute()
                break
            except Exception as e:
                if att == 3:
                    raise
                print(f"  [retry {att+1}] {e}")
                time.sleep(2 * (att + 1))


def main():
    os.makedirs(WORK_DIR, exist_ok=True)
    print("📄 Renderizando páginas de fichas Acta 2.pdf a 180 DPI...")
    subprocess.check_call(["pdftoppm", "-png", "-r", "180", SRC_PDF, f"{WORK_DIR}/p"])

    creds = Credentials.from_authorized_user_file(TOKEN_PATH)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    docs = build("docs", "v1", credentials=creds)
    drive = build("drive", "v3", credentials=creds)

    # Preparar y subir temporalmente las 15 imágenes a Drive
    temp_ids = []
    uri_by_code = {}
    try:
        for code, (pg, lbl, cap) in CODE_MAP.items():
            raw_png = f"{WORK_DIR}/p-{pg:02d}.png"
            out_jpg = f"{WORK_DIR}/{lbl}.jpg"
            w, h = crop_planilla(raw_png, out_jpg)
            media = MediaFileUpload(out_jpg, mimetype="image/jpeg")
            tid = drive.files().create(body={"name": f"_tmp_095_{lbl}.jpg"}, media_body=media, fields="id").execute()["id"]
            temp_ids.append(tid)
            drive.permissions().create(fileId=tid, body={"type": "anyone", "role": "reader"}).execute()
            uri_by_code[code] = (f"https://drive.google.com/uc?export=view&id={tid}", w, h, cap)
            print(f"  ✓ Lista {lbl} (pág.{pg:2d}) | crop={w}x{h}")

        # Localizar las 15 tablas en el Google Doc de Acta 095
        doc = docs.documents().get(documentId=DOC_ID).execute()
        targets = []
        for el in doc["body"]["content"]:
            if "table" not in el:
                continue
            rows = el["table"]["tableRows"]
            if len(rows[0]["tableCells"]) != 2 or len(rows) < 2:
                continue
            c0 = rows[-1]["tableCells"][0]
            c1 = rows[-1]["tableCells"][1]
            t1 = "".join(
                r.get("textRun", {}).get("content", "")
                for p in c1.get("content", []) if "paragraph" in p
                for r in p["paragraph"].get("elements", [])
            ).strip()
            if "Síntesis de Verificación" not in t1:
                continue
            m = re.search(r"\(([^)]+)\)", t1.splitlines()[0])
            code = m.group(1).strip() if m else None
            if code not in uri_by_code:
                raise RuntimeError(f"Código no mapeado en Acta 095: {code!r}")
            c0_start = c0["content"][0]["startIndex"]
            c0_end_excl_nl = c0["content"][-1]["endIndex"] - 1
            targets.append((c0_start, c0_end_excl_nl, code, c1["startIndex"], c1["endIndex"]))

        print(f"\n🔄 Insertando {len(targets)} planillas escaneadas en Acta 095 (orden inverso)...")
        targets.sort(key=lambda x: x[0], reverse=True)

        # Ejecutar en orden inverso: borrar Nota Técnica en col 0, insertar imagen + pie de figura, y subir fuente de col 1 a 8.0pt
        reqs = []
        for c0_s, c0_e, code, c1_s, c1_e in targets:
            uri, w, h, cap = uri_by_code[code]
            # Ajustar fuente derecha a un tamaño muy legible (8.0pt) ya que ahora la celda izquierda tiene la planilla alta
            reqs.append({
                "updateTextStyle": {
                    "range": {"startIndex": c1_s, "endIndex": c1_e},
                    "textStyle": {"fontSize": {"magnitude": 8.0, "unit": "PT"}},
                    "fields": "fontSize",
                }
            })
            reqs.append({
                "updateParagraphStyle": {
                    "range": {"startIndex": c1_s, "endIndex": c1_e},
                    "paragraphStyle": {"lineSpacing": 100},
                    "fields": "lineSpacing",
                }
            })
            # Borrar contenido anterior de col 0 (Nota Técnica o imagen previa)
            if c0_e > c0_s:
                reqs.append({"deleteContentRange": {"range": {"startIndex": c0_s, "endIndex": c0_e}}})

            # Calcular tamaño limpio: ancho máximo 210pt, alto máximo 240pt respetando proporción
            scale = min(210.0 / w, 240.0 / h)
            img_w = round(w * scale, 1)
            img_h = round(h * scale, 1)

            # Insertar '\n' + pie de figura en c0_s, luego insertar imagen justo en c0_s (antes del '\n')
            cap_txt = "\n" + cap
            reqs.append({"insertText": {"location": {"index": c0_s}, "text": cap_txt}})
            reqs.append({
                "updateTextStyle": {
                    "range": {"startIndex": c0_s + 1, "endIndex": c0_s + len(cap_txt)},
                    "textStyle": {
                        "weightedFontFamily": {"fontFamily": "Arial"},
                        "fontSize": {"magnitude": 7.8, "unit": "PT"},
                        "bold": True,
                        "italic": False,
                        "foregroundColor": {"color": {"rgbColor": BLACK_RGB}},
                    },
                    "fields": "weightedFontFamily,fontSize,bold,italic,foregroundColor",
                }
            })
            reqs.append({
                "insertInlineImage": {
                    "location": {"index": c0_s},
                    "uri": uri,
                    "objectSize": {
                        "width": {"magnitude": img_w, "unit": "PT"},
                        "height": {"magnitude": img_h, "unit": "PT"},
                    },
                }
            })
            # Centrar imagen + pie de figura
            reqs.append({
                "updateParagraphStyle": {
                    "range": {"startIndex": c0_s, "endIndex": c0_s + len(cap_txt) + 2},
                    "paragraphStyle": {
                        "alignment": "CENTER",
                        "spaceAbove": {"magnitude": 1, "unit": "PT"},
                        "spaceBelow": {"magnitude": 1, "unit": "PT"},
                        "lineSpacing": 102,
                    },
                    "fields": "alignment,spaceAbove,spaceBelow,lineSpacing",
                }
            })

        safe_batch(docs, DOC_ID, reqs)
        print("  ✓ ¡Las 15 imágenes de fichas quedaron incrustadas en el Google Doc del Acta 095!")

    finally:
        for tid in temp_ids:
            try:
                drive.files().delete(fileId=tid).execute()
            except Exception:
                pass
        print(f"  ✓ Limpieza Drive: {len(temp_ids)} temporales eliminados.")

    # Exportar PDF oficial y actualizar in-place en Drive
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    r = requests.get(
        f"https://docs.google.com/document/d/{DOC_ID}/export?format=pdf",
        headers={"Authorization": f"Bearer {creds.token}"},
        stream=True,
        timeout=180,
    )
    r.raise_for_status()
    with open(LOCAL_PDF, "wb") as fh:
        for ch in r.iter_content(65536):
            if ch:
                fh.write(ch)

    out = subprocess.check_output(["pdfinfo", LOCAL_PDF], text=True)
    pages = [l for l in out.splitlines() if l.startswith("Pages:")][0]
    sz_mb = os.path.getsize(LOCAL_PDF) / (1024 * 1024)
    print(f"  ✓ PDF Acta 095 exportado: {LOCAL_PDF} ({sz_mb:.2f} MB) | {pages}")

    up = drive.files().update(
        fileId=PDF_ID,
        media_body=MediaFileUpload(LOCAL_PDF, mimetype="application/pdf", resumable=True),
        fields="id, name, webViewLink",
    ).execute()
    print(f"  ✓ PDF Acta 095 actualizado in-place en Drive: {up['id']} ({up['name']})")


if __name__ == "__main__":
    main()
