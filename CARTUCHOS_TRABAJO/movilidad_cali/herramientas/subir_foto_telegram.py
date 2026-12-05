import sys, os, glob, subprocess, json
from datetime import datetime

CACHE_DIR = "/root/.hermes/cache/images"
PARENT_FOLDER_ID = "1aIh8s2t3vUD-6K5_SRj5WDPCbvy4vzcC" # Evidencias 2026

def procesar_ultima_foto(titulo_descriptivo="Evidencia_Campo"):
    # Obtener la foto más reciente recibida en Telegram
    archivos = glob.glob(os.path.join(CACHE_DIR, "*.jpg")) + glob.glob(os.path.join(CACHE_DIR, "*.png"))
    if not archivos:
        print("No se encontraron fotos en el cache de Telegram.")
        return
    
    archivos.sort(key=os.path.getmtime, reverse=True)
    ultima_foto = archivos[0]
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    nombre_limpio = f"{timestamp}_{titulo_descriptivo.replace(' ', '_')}.jpg"
    
    cmd = [
        "python3", "/root/.hermes/skills/productivity/google-workspace/scripts/google_api.py",
        "drive", "upload", ultima_foto,
        "--parent", PARENT_FOLDER_ID,
        "--name", nombre_limpio
    ]
    
    res = subprocess.run(cmd, capture_output=True, text=True)
    try:
        data = json.loads(res.stdout)
        print(f"✅ Foto subida exitosamente a Google Drive!")
        print(f"📁 Nombre: {nombre_limpio}")
        print(f"🔗 Enlace: {data.get('webViewLink', '')}")
        return data
    except Exception as e:
        print("Salida:", res.stdout)
        print("Error:", res.stderr)

if __name__ == "__main__":
    titulo = sys.argv[1] if len(sys.argv) > 1 else "Evidencia_C14_K44_reparacion_cable"
    procesar_ultima_foto(titulo)
