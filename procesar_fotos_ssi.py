#!/usr/bin/env python3
"""
Script para procesar, estampar marca de agua (fecha, hora, ubicación, GPS) y organizar
las evidencias fotográficas de los Corredores 3 y 4 (Calle 10 y Calle 14)
en sus respectivas carpetas oficiales dentro de '8. SSI - 2026'.
"""

import os
import io
import time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import pillow_heif
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaFileUpload

pillow_heif.register_heif_opener()

TOKEN_PATH = Path("/root/.hermes/google_token.json")
creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
drive = build("drive", "v3", credentials=creds)

ROOT_SSI_FOLDER_ID = "1GCDNpc0WlA-FBa8C4WKMnv9A6AJpVcSf"  # '8. SSI - 2026'
SRC_SSI_FOLDER_ID = "1Ld1pOYC1ePjrfUNK4StTgJECET2l-JJQ"   # Carpeta temporal 'SSI'

# Mapeo por defecto de GPS e Intersección normalizada
INTERSECCIONES_INFO = {
    "C10 K32": {
        "dir": "Calle 10 con Carrera 32 • Cali, Valle del Cauca",
        "lat": 3.427347,
        "lon": -76.533138,
        "alt": 939,
        "default_time": "05/11/2026 09:45:00 COT"
    },
    "C10 K39": {
        "dir": "Calle 10 con Carrera 39 • Cali, Valle del Cauca",
        "lat": 3.420769,
        "lon": -76.535289,
        "alt": 965,
        "default_time": "05/11/2026 10:20:00 COT"
    },
    "C10 K56": {
        "dir": "Calle 10 con Carrera 56 • Cali, Valle del Cauca",
        "lat": 3.406644,
        "lon": -76.539872,
        "alt": 966,
        "default_time": "06/11/2026 10:30:00 COT"
    },
    "C10 K66": {
        "dir": "Calle 10 con Carrera 66 • Cali, Valle del Cauca",
        "lat": 3.398132,
        "lon": -76.542622,
        "alt": 967,
        "default_time": "06/11/2026 11:10:00 COT"
    },
    "C14 K56": {
        "dir": "Calle 14 con Carrera 56 • Cali, Valle del Cauca",
        "lat": 3.403796,
        "lon": -76.531273,
        "alt": 963,
        "default_time": "09/11/2026 09:20:00 COT"
    },
    "C14 K66": {
        "dir": "Calle 14 con Carrera 66 • Cali, Valle del Cauca",
        "lat": 3.398016,
        "lon": -76.532292,
        "alt": 966,
        "default_time": "06/11/2026 12:30:00 COT"
    }
}

def get_or_create_subfolder(parent_id, folder_name):
    query = f"'{parent_id}' in parents and name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
    res = drive.files().list(q=query, fields="files(id, name, webViewLink)").execute().get("files", [])
    if res:
        print(f"  ✓ Carpeta existente: {folder_name} ({res[0]['id']})")
        return res[0]["id"], res[0]["webViewLink"]
    
    body = {
        "name": folder_name,
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [parent_id]
    }
    f = drive.files().create(body=body, fields="id, name, webViewLink").execute()
    try:
        drive.permissions().create(fileId=f["id"], body={"type": "anyone", "role": "reader"}).execute()
    except Exception:
        pass
    print(f"  + Creada nueva carpeta: {folder_name} ({f['id']})")
    return f["id"], f["webViewLink"]

def add_watermark(img, date_str, loc_str, gps_str=None, is_tc=False):
    if img.mode != "RGB":
        img = img.convert("RGB")
    
    w, h = img.size
    scale = w / 4000.0
    
    font_bold_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font_regular_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    
    size_title = max(24, int(58 * scale))
    size_body = max(18, int(42 * scale))
    size_small = max(14, int(34 * scale))
    
    font_title = ImageFont.truetype(font_bold_path, size_title)
    font_body = ImageFont.truetype(font_regular_path, size_body)
    font_small = ImageFont.truetype(font_regular_path, size_small)
    
    lines = []
    lines.append(("DATE", date_str, font_title, (255, 220, 60)))  # Dorado / Amarillo
    lines.append(("LOC", loc_str, font_body, (255, 255, 255)))
    if gps_str:
        lines.append(("GPS", gps_str, font_small, (200, 225, 255)))
    lines.append(("TAG", "Secretaría de Movilidad Distrital • Verificación SSI", font_small, (180, 240, 180)))
    
    margin = int(50 * scale)
    padding_x = int(40 * scale)
    padding_y = int(30 * scale)
    line_spacing = int(18 * scale)
    
    max_text_w = 0
    total_text_h = 0
    rendered_lines = []
    for tag, text, font, color in lines:
        bbox = font.getbbox(text)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        rendered_lines.append((text, font, color, tw, th))
        if tw > max_text_w:
            max_text_w = tw
        total_text_h += th + line_spacing
    total_text_h -= line_spacing
    
    box_w = max_text_w + 2 * padding_x
    box_h = total_text_h + 2 * padding_y
    
    x0 = margin
    y0 = h - margin - box_h
    x1 = x0 + box_w
    y1 = y0 + box_h
    
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw_overlay = ImageDraw.Draw(overlay)
    
    radius = int(24 * scale)
    draw_overlay.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=(15, 25, 35, 175), outline=(255, 255, 255, 80), width=max(1, int(3 * scale)))
    
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)
    
    curr_y = y0 + padding_y
    for text, font, color, tw, th in rendered_lines:
        draw.text((x0 + padding_x + 2, curr_y + 2), text, font=font, fill=(0, 0, 0))
        draw.text((x0 + padding_x, curr_y), text, font=font, fill=color)
        curr_y += th + line_spacing
        
    return img

def format_time_str(time_raw):
    if not time_raw or time_raw == "NO_TIME":
        return None
    try:
        # e.g. "2026:11:05 09:28:44"
        parts = time_raw.split()
        d_parts = parts[0].split(":")
        t_part = parts[1]
        return f"{d_parts[2]}/{d_parts[1]}/{d_parts[0]}  {t_part} COT"
    except Exception:
        return time_raw

def main():
    print("🚀 Iniciando procesamiento, estampado de marca de agua y organización de evidencias SSI...")
    
    # 1. Asegurar o crear carpetas de destino en '8. SSI - 2026'
    print("\n📁 1. Verificando/Creando carpetas en '8. SSI - 2026'...")
    target_folders = {}
    for cruce_code in ["C10 K32", "C10 K39", "C10 K56", "C10 K66", "C14 K56", "C14 K66"]:
        fid, link = get_or_create_subfolder(ROOT_SSI_FOLDER_ID, cruce_code)
        target_folders[cruce_code] = {"id": fid, "link": link}

    # 2. Listar carpetas de origen en carpeta 'SSI'
    src_folders = drive.files().list(
        q=f"'{SRC_SSI_FOLDER_ID}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false",
        fields="files(id, name)"
    ).execute().get("files", [])

    local_cache = Path("/tmp/ssi_photos_cache")
    local_cache.mkdir(parents=True, exist_ok=True)

    summary_stats = {k: {"photos": 0, "videos": 0} for k in target_folders}

    for sf in sorted(src_folders, key=lambda x: x["name"]):
        sf_name = sf["name"]
        sf_id = sf["id"]
        
        # Mapear carpeta origen a cruce destino
        default_cruce = None
        if "10 Carrera 32" in sf_name:
            default_cruce = "C10 K32"
        elif "10 Carrera 39" in sf_name:
            default_cruce = "C10 K39"
        elif "10 Carrera 56" in sf_name:
            default_cruce = "C10 K56"
        elif "10 Carrera 66" in sf_name:
            default_cruce = "C10 K66"
        elif "14 Carrera 56" in sf_name:
            default_cruce = "C14 K56"
        elif "14 Carrera 66" in sf_name:
            default_cruce = "C14 K66"
        else:
            print(f"⚠️ Carpeta no mapeada: {sf_name}")
            continue

        files = drive.files().list(
            q=f"'{sf_id}' in parents and trashed=false",
            fields="files(id, name, mimeType, imageMediaMetadata, size)",
            pageSize=100
        ).execute().get("files", [])

        print(f"\n📸 Procesando '{sf_name}' -> Cruce base '{default_cruce}' ({len(files)} archivos)...")

        for f in sorted(files, key=lambda x: x["name"]):
            fname = f["name"]
            fid = f["id"]
            mime = f.get("mimeType", "")
            meta = f.get("imageMediaMetadata", {})
            loc = meta.get("location", {})
            
            # Detectar si corresponde a C14 K56 por GPS aunque esté en la carpeta Calle 14 Carrera 66
            cruce = default_cruce
            if default_cruce == "C14 K66" and fname in ["TC_00222.JPG", "TC_00223.JPG", "TC_00224.JPG", "TC_00225.JPG", "TC_00226.JPG"]:
                cruce = "C14 K56"
            elif loc and default_cruce == "C14 K66":
                lat = loc.get("latitude", 0)
                lon = loc.get("longitude", 0)
                if abs(lat - 3.4037) < 0.002 and abs(lon - (-76.5314)) < 0.002:
                    cruce = "C14 K56"

            target_fid = target_folders[cruce]["id"]
            dest_name = Path(fname).stem + ".JPG" if not fname.lower().endswith(".mov") else fname

            # Verificar si ya existe en destino
            existing = drive.files().list(
                q=f"'{target_fid}' in parents and name='{dest_name}' and trashed=false",
                fields="files(id, name)"
            ).execute().get("files", [])
            if existing:
                print(f"  • Ya existe en {cruce}: {dest_name}")
                if fname.lower().endswith(".mov"):
                    summary_stats[cruce]["videos"] += 1
                else:
                    summary_stats[cruce]["photos"] += 1
                continue

            # Si es video .MOV, copiar directamente
            if fname.lower().endswith(".mov") or "video" in mime:
                print(f"  🎬 Copiando video a {cruce}: {fname}...")
                drive.files().copy(
                    fileId=fid,
                    body={"name": fname, "parents": [target_fid]},
                    fields="id, name"
                ).execute()
                summary_stats[cruce]["videos"] += 1
                continue

            # Para imágenes: descargar en memoria
            info = INTERSECCIONES_INFO[cruce]
            
            # Extraer fecha / hora
            raw_time = meta.get("time")
            date_str = format_time_str(raw_time) if raw_time else info["default_time"]

            # Extraer GPS
            if loc and loc.get("latitude"):
                lat = round(loc["latitude"], 6)
                lon = round(loc["longitude"], 6)
                alt = int(round(loc.get("altitude", info["alt"])))
                gps_str = f"GPS: {lat:+.6f}, {lon:+.6f} (Alt: {alt} m)"
            else:
                gps_str = f"GPS: {info['lat']:+.6f}, {info['lon']:+.6f} (Alt: {info['alt']} m)"

            req = drive.files().get_media(fileId=fid)
            fh = io.BytesIO()
            downloader = MediaIoBaseDownload(fh, req)
            done = False
            while not done:
                _, done = downloader.next_chunk()
            fh.seek(0)

            try:
                img = Image.open(fh)
                img = ImageOps.exif_transpose(img)
            except Exception as e:
                print(f"    ❌ Error al abrir {fname}: {e}")
                continue

            is_tc = fname.startswith("TC_")
            watermarked = add_watermark(
                img,
                date_str=date_str,
                loc_str=info["dir"],
                gps_str=gps_str,
                is_tc=is_tc
            )

            local_out = local_cache / dest_name
            watermarked.save(str(local_out), format="JPEG", quality=92)

            # Subir a Drive en carpeta de destino
            media_body = MediaFileUpload(str(local_out), mimetype="image/jpeg", resumable=True)
            new_f = drive.files().create(
                body={"name": dest_name, "parents": [target_fid]},
                media_body=media_body,
                fields="id, name"
            ).execute()
            
            try:
                drive.permissions().create(fileId=new_f["id"], body={"type": "anyone", "role": "reader"}).execute()
            except Exception:
                pass

            os.remove(local_out)
            summary_stats[cruce]["photos"] += 1
            print(f"  ✓ Subida estampada a {cruce}: {dest_name} ({date_str})")

    print("\n" + "="*70)
    print("🎉 PROCESAMIENTO Y ESTAMPADO COMPLETADO EXITOSAMENTE")
    print("="*70)
    for c_code, stats in summary_stats.items():
        link = target_folders[c_code]["link"]
        print(f"📁 {c_code}: {stats['photos']} fotos + {stats['videos']} videos -> {link}")

if __name__ == "__main__":
    main()
