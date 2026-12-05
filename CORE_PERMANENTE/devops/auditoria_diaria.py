#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de Auditoría Diaria Automatizada - Hermes Agent
Ejecutado a las 5:00 AM vía crontab en VPS.
Costo: 0 tokens (No invoca LLM, solo infraestructura y APIs directas).
"""

import subprocess
import datetime
import sys

def run_cmd(cmd, timeout=30):
    try:
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return res.returncode == 0, res.stdout.strip(), res.stderr.strip()
    except Exception as e:
        return False, "", str(e)

def notificar_telegram(mensaje):
    try:
        hermes_bin = "/usr/local/lib/hermes-agent/venv/bin/hermes"
        subprocess.run([hermes_bin, "send", "--to", "telegram", mensaje], capture_output=True, text=True, timeout=15)
        print("Notificación enviada a Telegram.")
    except Exception as e:
        print(f"Error enviando a Telegram: {e}")

def main():
    hora_inicio = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"=== INICIANDO SUPER AUDITORÍA MATUTINA ({hora_inicio}) ===")
    
    resultados = []
    todos_ok = True

    # 1. Hermes Doctor
    ok_doc, out_doc, _ = run_cmd("hermes doctor")
    if ok_doc:
        resultados.append(("🩺 Hermes Doctor", "✅ OK"))
    else:
        todos_ok = False
        resultados.append(("🩺 Hermes Doctor", "❌ FALLO"))

    # 2. Gmail CLI
    ok_gmail, out_gmail, _ = run_cmd("python3 /root/.hermes/skills/productivity/google-workspace/scripts/google_api.py gmail search 'is:inbox' --max 1")
    if ok_gmail and "id" in out_gmail:
        resultados.append(("📧 Gmail CLI", "✅ OK"))
    else:
        todos_ok = False
        resultados.append(("📧 Gmail CLI", "❌ ERROR AUTH"))

    # 3. Sheets CLI
    ok_sheets, out_sheets, _ = run_cmd("python3 /root/.hermes/skills/productivity/google-workspace/scripts/google_api.py sheets get 1w1c4Gp5DBQaiiFmZKi_d4DQaMdBDtQYH6swP5amXcRY A1:B1")
    if ok_sheets and "[" in out_sheets:
        resultados.append(("📊 Google Sheets CLI", "✅ OK"))
    else:
        todos_ok = False
        resultados.append(("📊 Google Sheets CLI", "❌ ERROR"))

    # 4. Drive CLI
    ok_drive, out_drive, _ = run_cmd("python3 /root/.hermes/skills/productivity/google-workspace/scripts/google_api.py drive search \"'11nt6-eNXufUPXPCp6XaJAQxeKydhZan_' in parents\" --raw-query")
    if ok_drive and "mimeType" in out_drive:
        resultados.append(("🗂️ Google Drive CLI", "✅ OK"))
    else:
        todos_ok = False
        resultados.append(("🗂️ Google Drive CLI", "❌ ERROR"))

    # 5. Inventario SSI SQLite
    ok_sql, out_sql, _ = run_cmd("python3 /root/hermes-agent/consultar_inventario.py 'SELECT count(*) FROM inventario_ssi'")
    if ok_sql and "3917" in out_sql:
        resultados.append(("🗄️ Inventario SSI (3,917)", "✅ OK"))
    else:
        todos_ok = False
        resultados.append(("🗄️ Inventario SSI", "❌ ERROR"))

    # 6. NotebookLM
    ok_nlm, out_nlm, _ = run_cmd("notebooklm status")
    if ok_nlm and "Conectado" in out_nlm:
        resultados.append(("📚 Google NotebookLM Pro", "✅ OK"))
    else:
        todos_ok = False
        resultados.append(("📚 Google NotebookLM Pro", "❌ ERROR"))

    # 7. Extracción Web (Trafilatura)
    ok_web, out_web, _ = run_cmd("extract_url https://example.com")
    if ok_web and "documentation" in out_web.lower():
        resultados.append(("🌐 Extracción Web", "✅ OK"))
    else:
        todos_ok = False
        resultados.append(("🌐 Extracción Web", "❌ ERROR"))

    # 8. TTS Voz
    ok_tts, out_tts, _ = run_cmd("/usr/local/lib/hermes-agent/venv/bin/python3 -c 'import edge_tts; print(edge_tts.__version__)'")
    if ok_tts and out_tts:
        resultados.append(("🎙️ Síntesis Voz (TTS)", "✅ OK"))
    else:
        todos_ok = False
        resultados.append(("🎙️ Síntesis Voz (TTS)", "❌ ERROR"))

    # 9. Limpieza de Caché y Mantenimiento NVMe (Purga > 7 días)
    run_cmd("find /root/.hermes/cache/images_archivadas -type f -mtime +7 -delete 2>/dev/null")
    run_cmd("find /root/.hermes/cache/audio -type f -mtime +7 -delete 2>/dev/null")
    
    # 10. Chequeo de Espacio en Disco NVMe
    ok_disk, out_disk, _ = run_cmd("df -h / | awk 'NR==2 {print $4 \" libres (\" $5 \" usado)\"}'")
    disco_info = out_disk if ok_disk else "N/D"
    resultados.append(("💾 Disco NVMe (100 GB)", f"✅ {disco_info}"))

    # Formatear Mensaje para Telegram
    estado_banner = "🛡️ *SISTEMA 100% OPERATIVO Y BLINDADO*" if todos_ok else "⚠️ *ATENCIÓN: DETECTADA NOVEDAD EN SUBSISTEMA*"
    
    lineas = [
        f"🩺 *Super Auditoría Matutina - Hermes Agent*",
        f"📅 _{hora_inicio} (Hora Colombia)_",
        "━━━━━━━━━━━━━━━━━━━━━━",
        estado_banner,
        "━━━━━━━━━━━━━━━━━━━━━━"
    ]
    for nombre, est in resultados:
        lineas.append(f"• {nombre}: {est}")
    
    lineas.append("━━━━━━━━━━━━━━━━━━━━━━")
    lineas.append("⚡ _Auditoría ejecutada a $0 USD (0 tokens)._")

    mensaje_final = "\n".join(lineas)
    print(mensaje_final)
    
    # Enviar a Telegram
    notificar_telegram(mensaje_final)

if __name__ == '__main__':
    main()
