#!/usr/bin/env python3
"""
Analizador del Censo de Google Drive
Muestra los archivos clave por cada una de las 5 carpetas destino.
"""
import json

with open("/root/hermes-agent/censo_archivos_drive.json") as f:
    data = json.load(f)

print("="*60)
print("1. CARPETA 01_CONTRATO_ENRUTA_1668 (VISITA ENRUTA)")
print("="*60)
enruta_files = data["shared_drives"]["VISITA ENRUTA"]["archivos"]
for a in enruta_files:
    name = a.get("name")
    mime = a.get("mimeType")
    size = a.get("size", "0")
    print(f"📄 {name} | {mime}")

print("\n" + "="*60)
print("2. CARPETA 02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO (Muestra clave)")
print("="*60)
semaf_files = data["shared_drives"]["SEMAFORIZACION ELECTRONICA"]["archivos"]
# Filtrar documentos, hojas y PDFs relevantes (no imágenes sueltas)
docs_semaf = [f for f in semaf_files if "folder" in f.get("mimeType", "") or "spreadsheet" in f.get("mimeType", "") or "pdf" in f.get("mimeType", "") or "document" in f.get("mimeType", "")]
print(f"Total carpetas, hojas y documentos en SEMAFORIZACION: {len(docs_semaf)} (de {len(semaf_files)})")
for a in docs_semaf[:25]:
    print(f"📁 {a.get('name')} | {a.get('mimeType')}")

print("\n" + "="*60)
print("3. CARPETA 03_CENTRALES_DE_TRAFICO_Y_SISTEMAS")
print("="*60)
centrales = data["shared_drives"]["INFORMACION CENTRALES DE TRAFICO"]["archivos"]
for a in centrales:
    print(f"🖥️ {a.get('name')} | {a.get('mimeType')}")

print("\n" + "="*60)
print("4. COMPARTIDOS CONMIGO (Selección Movilidad de Alto Valor)")
print("="*60)
shared = data["shared_with_me"]
claves = [s for s in shared if any(k in s.get("name", "").lower() for k in ["enruta", "precio", "semafor", "contralor", "serial", "bodega", "lote", "intersecc", "scala", "rts"])]
print(f"Total identificados con palabras clave técnicas: {len(claves)}")
for a in claves[:20]:
    print(f"⭐ {a.get('name')} | {a.get('mimeType')}")
