#!/usr/bin/env python3
"""
1. Toma 'Ficha_16_C13_K102_Acta3.pdf' (desde Planillas PDF/Temporal) + 'fichas Acta 3.pdf',
   elimina la pág. 17 en blanco, ordena las 17 fichas en orden estrictamente correlativo
   (#16, #31, #32, #33, #34, #43, #44, #45, #46, #47, #48, #49, #50, #51, #52, #53, #54)
   y actualiza 'fichas Acta 3.pdf' in-place en Google Drive.
2. Renderiza las 17 páginas ordenadas a 200 DPI, recorta márgenes blancos al ratio exacto
   de cada inlineObject del Acta 3 y ejecuta replaceImage in-place en el Google Doc del Acta 3
   (conservando exactamente las 52 páginas).
3. Re-exporta el PDF del Acta 3 y actualiza in-place los 2 espejos en Drive (Actas + Obligación 02).
"""
import os
import subprocess
import requests
from PIL import Image, ImageChops
from pypdf import PdfReader, PdfWriter
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload

TOKEN_PATH = "/root/.hermes/google_token.json"
FICHAS3_ID = "1D3oxzrRn7Lb-DOBN6OhAhrsPVboKoblr"
FICHA16_ID = "1wYs1HgWK0GPhVp4c7zitagOLn_fQ1SDO"
DOC3_ID = "1Rqs_8MOEzFTOgbqoxxT_C8ErVcWu_hHmD9Ku4cYwOPg"
PDF3_IDS = ["1-ckHypJ6l_l8GaYwhZ6lk_J5kWBtoF8z", "1R8KpFxrft8tu1qXi8C89me624uTJ3OUS"]
LOCAL_PDF3 = "/root/hermes-agent/entregables_binarios/ACTA_Tercera_Verificacion_Campo_SSI_Corredores_2_5_y_6.pdf"

SRC3_RAW = "/tmp/fichas_acta3.pdf"
SRC16_RAW = "/tmp/ficha16_temporal.pdf"
OUT3_ORDERED = "/tmp/fichas_Acta_3_ordenado_17p.pdf"
WORK_DIR = "/tmp/fichas_03_hr"

# Orden exacto de las 17 fichas y sus inlineObjectIds verificados en Acta 3:
# (source_tag, 1-indexed_page, label, inlineObjectId)
ORDER_MAP = [
    ("f16", 1,  "Ficha16_C13_K102",   "kix.eecp0l63umhz"),
    ("f3",  1,  "Ficha31_C13_C14",    "kix.b4lkh9iovv6j"),
    ("f3",  2,  "Ficha32_C13_D23",    "kix.vu4q3uvr6nxr"),
    ("f3",  3,  "Ficha33_C13_K23",    "kix.fo3i65gpjwzn"),
    ("f3",  4,  "Ficha34_C13_K20",    "kix.ubv3r67r122p"),
    ("f3",  7,  "Ficha43_C25_26_K8",  "kix.p4gmswkdfmh9"),
    ("f3",  6,  "Ficha44_C25_K5",     "kix.xcdppu1ss67n"),
    ("f3",  5,  "Ficha45_C25_26_K10", "kix.pulhyhs0fn4x"),
    ("f3",  8,  "Ficha46_C23_25_K23", "kix.s8dilnwnhm86"),
    ("f3",  9,  "Ficha47_C28_TV25",   "kix.ug75596s2c6m"),
    ("f3",  10, "Ficha48_T25_K23",    "kix.4km2dmrw4h38"),
    ("f3",  11, "Ficha49_C33C_K23",   "kix.ag5u7sujoqze"),
    ("f3",  16, "Ficha50_T29_K23",    "kix.l2512lxqrigp"),
    ("f3",  12, "Ficha51_C34_K23",    "kix.8ixxqtgzcezx"),
    ("f3",  13, "Ficha52_C44_K23",    "kix.a6j9s4yiesse"),
    ("f3",  14, "Ficha53_C52_K23",    "kix.zf42wpbefj93"),
    ("f3",  15, "Ficha54_C30_TV25",   "kix.9qx05tvo8nn3"),
]


def smart_crop_to_aspect(img_path, out_jpg, target_ratio):
    im = Image.open(img_path).convert("RGB")
    bw = im.convert("L").point(lambda p: 0 if p < 235 else 255)
    bbox = ImageChops.invert(bw).getbbox()
    if bbox:
        x0, y0, x1, y1 = bbox
        px, py = int(im.width * 0.02), int(im.height * 0.02)
        im = im.crop((max(0, x0 - px), max(0, y0 - py), min(im.width, x1 + px), min(im.height, y1 + py)))
    w, h = im.size
    if w / h > target_ratio:
        nh = int(round(w / target_ratio))
        canvas = Image.new("RGB", (w, nh), (255, 255, 255))
        canvas.paste(im, (0, (nh - h) // 2))
    else:
        nw = int(round(h * target_ratio))
        canvas = Image.new("RGB", (nw, h), (255, 255, 255))
        canvas.paste(im, ((nw - w) // 2, 0))
    canvas.save(out_jpg, format="JPEG", quality=92, optimize=True)
    return canvas.size


def main():
    creds = Credentials.from_authorized_user_file(TOKEN_PATH)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    drive = build("drive", "v3", credentials=creds)
    docs = build("docs", "v1", credentials=creds)

    # 1. Descargar Ficha #16 de Temporal (y asegurar SRC3_RAW)
    req16 = drive.files().get_media(fileId=FICHA16_ID)
    with open(SRC16_RAW, "wb") as fh:
        dl = MediaIoBaseDownload(fh, req16)
        done = False
        while not done:
            _, done = dl.next_chunk()

    r16 = PdfReader(SRC16_RAW)
    r3 = PdfReader(SRC3_RAW)
    w_out = PdfWriter()
    for src_tag, pg, lbl, _ in ORDER_MAP:
        page_obj = r16.pages[pg - 1] if src_tag == "f16" else r3.pages[pg - 1]
        w_out.add_page(page_obj)
    with open(OUT3_ORDERED, "wb") as fh:
        w_out.write(fh)

    # Actualizar fichas Acta 3.pdf in-place en Planillas PDF (17 págs ordenadas, sin pág. en blanco, con #16 incluida)
    up3 = drive.files().update(
        fileId=FICHAS3_ID,
        media_body=MediaFileUpload(OUT3_ORDERED, mimetype="application/pdf", resumable=True),
        fields="id, name",
    ).execute()
    print(f"✓ fichas Acta 3.pdf ordenado y limpio (17 págs exactas, #16 incluida, sin hoja en blanco): {up3['id']}")

    # 2. Renderizar el PDF limpio y ordenado a 200 DPI
    os.makedirs(WORK_DIR, exist_ok=True)
    for fn in os.listdir(WORK_DIR):
        os.remove(os.path.join(WORK_DIR, fn))
    subprocess.check_call(["pdftoppm", "-png", "-r", "200", OUT3_ORDERED, f"{WORK_DIR}/p"])

    doc = docs.documents().get(documentId=DOC3_ID).execute()
    inline_objs = doc.get("inlineObjects", {})

    temp_ids = []
    replace_reqs = []
    try:
        for idx, (_, _, lbl, obj_id) in enumerate(ORDER_MAP, 1):
            sz = inline_objs[obj_id]["inlineObjectProperties"]["embeddedObject"]["size"]
            ratio = sz["width"]["magnitude"] / sz["height"]["magnitude"]
            raw_png = f"{WORK_DIR}/p-{idx:02d}.png"
            out_jpg = f"{WORK_DIR}/{lbl}.jpg"
            c_sz = smart_crop_to_aspect(raw_png, out_jpg, ratio)

            tid = drive.files().create(
                body={"name": f"_tmp_a3_{lbl}.jpg"},
                media_body=MediaFileUpload(out_jpg, mimetype="image/jpeg"),
                fields="id",
            ).execute()["id"]
            temp_ids.append(tid)
            drive.permissions().create(fileId=tid, body={"type": "anyone", "role": "reader"}).execute()

            replace_reqs.append({
                "replaceImage": {
                    "imageObjectId": obj_id,
                    "uri": f"https://drive.google.com/uc?export=view&id={tid}",
                    "imageReplaceMethod": "CENTER_CROP",
                }
            })
            print(f"  ✓ Preparada {lbl:20s} (pág.{idx:2d}) -> obj={obj_id} | ratio={ratio:.3f} | img={c_sz}")

        print("\n🔄 Ejecutando replaceImage in-place para las 17 planillas en Acta 3...")
        docs.documents().batchUpdate(documentId=DOC3_ID, body={"requests": replace_reqs}).execute()
        print("  ✓ ¡Las 17 planillas del Acta 3 quedaron actualizadas in-place en Google Docs!")
    finally:
        for tid in temp_ids:
            try:
                drive.files().delete(fileId=tid).execute()
            except Exception:
                pass
        print(f"  ✓ Limpieza Drive: {len(temp_ids)} temporales eliminados.")

    # 3. Exportar PDF oficial del Acta 3 y actualizar ambos espejos en Drive
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    r = requests.get(
        f"https://docs.google.com/document/d/{DOC3_ID}/export?format=pdf",
        headers={"Authorization": f"Bearer {creds.token}"},
        stream=True,
        timeout=180,
    )
    r.raise_for_status()
    with open(LOCAL_PDF3, "wb") as fh:
        for ch in r.iter_content(65536):
            if ch:
                fh.write(ch)

    out = subprocess.check_output(["pdfinfo", LOCAL_PDF3], text=True)
    pages = [l for l in out.splitlines() if l.startswith("Pages:")][0]
    sz_mb = os.path.getsize(LOCAL_PDF3) / (1024 * 1024)
    print(f"  ✓ PDF Acta 3 exportado: {LOCAL_PDF3} ({sz_mb:.2f} MB) | {pages}")

    for pid in PDF3_IDS:
        up = drive.files().update(
            fileId=pid,
            media_body=MediaFileUpload(LOCAL_PDF3, mimetype="application/pdf", resumable=True),
            fields="id, name",
        ).execute()
        print(f"  ✓ PDF Acta 3 actualizado in-place en Drive: {up['id']} ({up['name']})")


if __name__ == "__main__":
    main()
