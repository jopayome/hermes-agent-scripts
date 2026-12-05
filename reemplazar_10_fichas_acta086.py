#!/usr/bin/env python3
"""
Renderiza las 10 páginas del PDF actualizado de Fichas de Inspección del Acta 1 (086),
recorta el espacio blanco sobrante manteniendo proporción limpia y nítida,
reemplaza las 10 imágenes in-place en el Google Doc del Acta 086 (conservando exactamente
las mismas 38 páginas y sin alterar el diseño) y actualiza el PDF oficial en Google Drive.
"""
import os
import subprocess
from PIL import Image, ImageChops
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

TOKEN_PATH = "/root/.hermes/google_token.json"
PDF_IN = "/tmp/fichas_acta086_ajustadas.pdf"
WORK_DIR = "/tmp/fichas_086_png"
DOC_ID = "1n7HBHNU2lyDjdsDRtf_OYZy2nHEbmnjkC9kh5nQbLUY"
PDF_ID = "1OeoraxqVHszxvTSxf9XD9bIkGgo7Fhs6"
LOCAL_PDF = "/root/hermes-agent/entregables_binarios/Acta_Consolidada_086_Corredor_1_10_Intersecciones.pdf"

# Mapeo verificado visualmente (OJO: Pág 2 del PDF es Ficha #03 C19 K100 y Pág 3 es Ficha #02 C16 K100)
MAPPING = [
    (1,  "Anexo01_C16_K105", "kix.y2k3x6i421x"),
    (3,  "Anexo02_C16_K100", "kix.i5ppewn5zku5"),
    (2,  "Anexo03_C19_K100", "kix.e25z9iz82pv3"),
    (4,  "Anexo04_C16_K98",  "kix.9hr5pgabelcf"),
    (5,  "Anexo05_C16_K86",  "kix.h3aqpdw76zgn"),
    (6,  "Anexo06_C16_K80",  "kix.7b0yosdp47p4"),
    (7,  "Anexo07_C16_K70",  "kix.t8b5f07cn0ik"),
    (8,  "Anexo08_C16_K66",  "kix.966fcj3ykgum"),
    (9,  "Anexo09_C16_K56",  "kix.ln78aoep0omd"),
    (10, "Anexo10_C16_K50",  "kix.jwcrnmb52wub"),
]


def smart_crop_to_aspect(img_path, out_path, target_ratio):
    """
    Recorta márgenes blancos sobrantes (especialmente la zona blanca inferior bajo las firmas)
    y ajusta con relleno blanco mínimo al ratio exacto del inlineObject en Google Docs para que
    CENTER_CROP no recorte ni un milímetro del encabezado ni de las firmas.
    """
    im = Image.open(img_path).convert("RGB")
    # Detectar bounding box del contenido no blanco (umbral suave para ignorar ruido del escáner)
    gray = im.convert("L")
    bw = gray.point(lambda p: 0 if p < 235 else 255)
    inv = ImageChops.invert(bw)
    bbox = inv.getbbox()
    if bbox:
        x0, y0, x1, y1 = bbox
        pad_x = int(im.width * 0.02)
        pad_y = int(im.height * 0.02)
        x0 = max(0, x0 - pad_x)
        y0 = max(0, y0 - pad_y)
        x1 = min(im.width, x1 + pad_x)
        y1 = min(im.height, y1 + pad_y)
        im = im.crop((x0, y0, x1, y1))

    w, h = im.size
    cur_ratio = w / h
    # Ajustar canvas blanco exacto al target_ratio sin cortar contenido
    if cur_ratio > target_ratio:
        new_h = int(round(w / target_ratio))
        canvas = Image.new("RGB", (w, new_h), (255, 255, 255))
        canvas.paste(im, (0, (new_h - h) // 2))
    else:
        new_w = int(round(h * target_ratio))
        canvas = Image.new("RGB", (new_w, h), (255, 255, 255))
        canvas.paste(im, ((new_w - w) // 2, 0))

    canvas.save(out_path, format="JPEG", quality=92, optimize=True)
    return canvas.size


def main():
    os.makedirs(WORK_DIR, exist_ok=True)
    subprocess.check_call(["pdftoppm", "-png", "-r", "200", PDF_IN, f"{WORK_DIR}/page"])

    creds = Credentials.from_authorized_user_file(TOKEN_PATH)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    docs = build("docs", "v1", credentials=creds)
    drive = build("drive", "v3", credentials=creds)

    # Leer dimensiones exactas de los 10 inlineObjects en Acta 086
    doc = docs.documents().get(documentId=DOC_ID).execute()
    inline_objs = doc.get("inlineObjects", {})

    temp_drive_ids = []
    replace_reqs = []

    try:
        for pdf_page, label, obj_id in MAPPING:
            # Detectar relación de aspecto exacta del inlineObject actual
            props = inline_objs[obj_id]["inlineObjectProperties"]["embeddedObject"]
            sz = props.get("size", {})
            ow = sz.get("width", {}).get("magnitude", 210)
            oh = sz.get("height", {}).get("magnitude", 260)
            ratio = ow / oh

            raw_png = f"{WORK_DIR}/page-{pdf_page:02d}.png"
            if not os.path.exists(raw_png):
                raw_png = f"{WORK_DIR}/page-{pdf_page}.png"
            crop_jpg = f"{WORK_DIR}/{label}_crop.jpg"
            c_sz = smart_crop_to_aspect(raw_png, crop_jpg, ratio)

            # Subir temporalmente a Drive con lectura pública para replaceImage
            media = MediaFileUpload(crop_jpg, mimetype="image/jpeg")
            fmeta = drive.files().create(body={"name": f"_tmp_{label}.jpg"}, media_body=media, fields="id").execute()
            tid = fmeta["id"]
            temp_drive_ids.append(tid)
            drive.permissions().create(fileId=tid, body={"type": "anyone", "role": "reader"}).execute()
            uri = f"https://drive.google.com/uc?export=view&id={tid}"

            replace_reqs.append({
                "replaceImage": {
                    "imageObjectId": obj_id,
                    "uri": uri,
                    "imageReplaceMethod": "CENTER_CROP",
                }
            })
            print(f"  ✓ Preparada {label} (PDF pág.{pdf_page:2d}) -> obj={obj_id} | ratio={ratio:.3f} | img={c_sz}")

        print("\n🔄 Ejecutando replaceImage in-place para las 10 planillas en Acta 086...")
        docs.documents().batchUpdate(documentId=DOC_ID, body={"requests": replace_reqs}).execute()
        print("  ✓ ¡Las 10 imágenes de fichas fueron reemplazadas in-place en Google Docs!")

    finally:
        # Limpiar imágenes temporales de Drive (Google Docs ya guardó copia interna)
        for tid in temp_drive_ids:
            try:
                drive.files().delete(fileId=tid).execute()
            except Exception:
                pass
        print(f"  ✓ Limpieza Drive: {len(temp_drive_ids)} archivos temporales eliminados.")

    # Exportar PDF actualizado y subir in-place a Drive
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
    print(f"  ✓ PDF re-exportado: {LOCAL_PDF} ({sz_mb:.2f} MB) | {pages}")

    media_pdf = MediaFileUpload(LOCAL_PDF, mimetype="application/pdf", resumable=True)
    up = drive.files().update(fileId=PDF_ID, media_body=media_pdf, fields="id, name, webViewLink").execute()
    print(f"  ✓ PDF Acta 086 actualizado in-place en Drive: {up['id']} ({up['name']})")


if __name__ == "__main__":
    main()
