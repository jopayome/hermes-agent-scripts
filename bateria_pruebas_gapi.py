#!/usr/bin/env python3
"""
🧪 Batería de Pruebas de Blindaje de Sintaxis: Google Workspace CLI
Ubicación: /root/hermes-agent/bateria_pruebas_gapi.py (y local en ia/)
Arquitectura: Jimmy Opayome & Antigravity

Valida en caliente contra las APIs reales de Google:
1. Google Sheets (Posicional Estricto)
2. Google Drive Search (Estándar y Raw-Query)
3. Google Drive List (Parent folder)
4. Google Calendar (List y formato ISO 8601)
5. Gmail (Search con sintaxis limpia)
"""

import sys
import subprocess
import json
import time

GAPI = "/root/.hermes/skills/productivity/google-workspace/scripts/google_api.py"

PRUEBAS = [
    {
        "servicio": "📊 Google Sheets",
        "descripcion": "Lectura posicional estricta de hoja 'Registro Denuncia'",
        "cmd": [
            "python3", GAPI, "sheets", "get",
            "1BQhVwyZaA2b-6ovgP7d_zOjS5JlrbUY0LJv-gxUkSas",
            "'Registro Denuncia'!A1:E3"
        ],
        "validador": lambda res: isinstance(json.loads(res), list) and len(json.loads(res)) > 0
    },
    {
        "servicio": "📂 Google Drive (Search Simple)",
        "descripcion": "Búsqueda textual sin banderas inválidas (--max 3)",
        "cmd": [
            "python3", GAPI, "drive", "search", "MOVILIDAD_CALI_2026", "--max", "3"
        ],
        "validador": lambda res: isinstance(json.loads(res), list)
    },
    {
        "servicio": "📂 Google Drive (Raw Query)",
        "descripcion": "Búsqueda avanzada con --raw-query para PDFs",
        "cmd": [
            "python3", GAPI, "drive", "search",
            "mimeType = 'application/pdf' and trashed = false",
            "--raw-query", "--max", "3"
        ],
        "validador": lambda res: isinstance(json.loads(res), list)
    },
    {
        "servicio": "📂 Google Drive (List)",
        "descripcion": "Listado de carpeta raíz con --max 3",
        "cmd": [
            "python3", GAPI, "drive", "list", "--max", "3"
        ],
        "validador": lambda res: isinstance(json.loads(res), list)
    },
    {
        "servicio": "📅 Google Calendar",
        "descripcion": "Listado de eventos con formato nativo (--max 3)",
        "cmd": [
            "python3", GAPI, "calendar", "list", "--max", "3"
        ],
        "validador": lambda res: isinstance(json.loads(res), list)
    },
    {
        "servicio": "✉️ Gmail",
        "descripcion": "Búsqueda de correos en bandeja de entrada (--max 2)",
        "cmd": [
            "python3", GAPI, "gmail", "search", "label:INBOX", "--max", "2"
        ],
        "validador": lambda res: isinstance(json.loads(res), list)
    }
]

def ejecutar_bateria():
    print("=" * 70)
    print("🧪 INICIANDO BATERÍA DE PRUEBAS DE BLINDAJE CLI GOOGLE WORKSPACE")
    print(f"📍 Script evaluado: {GAPI}")
    print("=" * 70)

    total = len(PRUEBAS)
    exitos = 0
    tiempos = []

    for idx, p in enumerate(PRUEBAS, 1):
        srv = p["servicio"]
        desc = p["descripcion"]
        cmd = p["cmd"]
        cmd_str = " ".join(cmd)
        print(f"\n[{idx}/{total}] {srv} ➔ {desc}")
        print(f"     Comando: `{cmd_str}`")

        t0 = time.time()
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
            dt = time.time() - t0
            tiempos.append(dt)

            if res.returncode == 0:
                try:
                    ok = p["validador"](res.stdout.strip())
                    if ok:
                        print(f"     ✅ ÉXITO ({dt:.2f}s) - Payload JSON estructurado válido recibido.")
                        exitos += 1
                    else:
                        print(f"     ❌ FALLO ({dt:.2f}s) - Salida JSON no pasó el validador.")
                        print(f"     Salida: {res.stdout[:150]}...")
                except Exception as je:
                    print(f"     ❌ FALLO PARSER ({dt:.2f}s) - {je}")
                    print(f"     Salida cruda: {res.stdout[:150]}...")
            else:
                print(f"     ❌ ERROR CLI (Exit Code {res.returncode}):")
                print(f"     STDERR: {res.stderr.strip()[:200]}")
                print(f"     STDOUT: {res.stdout.strip()[:200]}")
        except subprocess.TimeoutExpired:
            print(f"     ⏱️ TIMEOUT - Comando superó los 25 segundos.")
        except Exception as e:
            print(f"     ⚠️ EXCEPCIÓN: {e}")

    print("\n" + "=" * 70)
    print(f"📊 RESULTADO FINAL: {exitos}/{total} pruebas superadas exitosamente.")
    if exitos == total:
        print("🛡️ BLINDAJE CONFIRMADO: La sintaxis posicional y banderas son 100% estables.")
    else:
        print("⚠️ ALERTA: Algunas llamadas fallaron. Revisar el reporte anterior.")
    print("=" * 70)

if __name__ == "__main__":
    ejecutar_bateria()
