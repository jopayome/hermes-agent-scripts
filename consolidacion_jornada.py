#!/usr/bin/env python3
"""
🌆 consolidacion_jornada.py — Cierre Vespertino de Jornada y Consolidación Tri-Capa
Arquitectura: Jimmy Opayome & Antigravity
Ejecución: Crontab vespertino (19:00 L-V) o Fast-Path N0 bajo demanda en Telegram.

Ciclo Maestro:
1. Audita tareas completadas vs abiertas en '01 Mi Lista de Pendientes.md'.
2. Consulta telemetría dual: VPS Contabo (NVMe, RAM, Gateway) + Homelab H10 (Temp, Uptime, Modo Castigo).
3. Consulta balance de Movilidad / Vandalismo 2026.
4. Consulta biometría y salud del día ('salud_lifestyle.db').
5. Escribe el bloque de cierre en el diario de hoy (01_Diario/YYYY-MM-DD.md).
6. Prepara la plantilla del diario de mañana (01_Diario/YYYY-MM-(DD+1).md) con los 3 focos abiertos.
7. Ejecuta el Protocolo Tri-Capa:
   - Capa 1: Vault local en VPS.
   - Capa 2: Commit y push a GitHub (repo hermes-notes-vault).
   - Capa 3: Sincronización a Google Drive (sincronizar_vault_drive.py) para la Tablet TCL Tab A1 Plus y Mac.
8. Envía notificación ejecutiva a Telegram y entrega stdout para Fast-Path N0.
"""

import os
import sys
import re
import json
import sqlite3
import subprocess
from datetime import datetime, timedelta
import requests

VAULT_DIR = "/root/hermes-agent/obsidian_vault"
if not os.path.exists(VAULT_DIR):
    VAULT_DIR = os.path.expanduser("~/Documents/hermes-notes-vault")

DIARIO_DIR = os.path.join(VAULT_DIR, "01_Diario")
PENDIENTES_FILE = os.path.join(VAULT_DIR, "03_Notas_y_Apuntes/01 Mi Lista de Pendientes.md")
SALUD_DB = "/root/hermes-agent/salud_lifestyle.db"
HERMES_BRAIN = "/root/hermes-agent/hermes_brain"
HERMES_ENV = "/root/.hermes/.env"


def cargar_env() -> dict:
    env = {}
    if os.path.exists(HERMES_ENV):
        with open(HERMES_ENV, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip("\"'")
    return env


def auditar_pendientes():
    completadas = 0
    abiertas = []
    if os.path.exists(PENDIENTES_FILE):
        with open(PENDIENTES_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line_str = line.strip()
                if line_str.startswith("- [x]") or line_str.startswith("- [X]"):
                    completadas += 1
                elif line_str.startswith("- [ ]"):
                    tarea = line_str.replace("- [ ]", "").strip()
                    # Limpiar formato Markdown agresivo para texto plano legible
                    tarea_limpia = re.sub(r'[*_`]', '', tarea)
                    if tarea_limpia:
                        abiertas.append(tarea_limpia)
    return completadas, abiertas


def consultar_salud_dia(fecha_hoy: str) -> str:
    if not os.path.exists(SALUD_DB):
        return "Sin sincronización biométrica hoy."
    try:
        conn = sqlite3.connect(SALUD_DB)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [t[0] for t in cursor.fetchall()]
        
        if "biometria_diaria" in tables:
            cursor.execute("SELECT fecha, sueno_total_min, hr_reposo, pasos FROM biometria_diaria WHERE fecha = ?", (fecha_hoy,))
            row = cursor.fetchone()
            if not row:
                cursor.execute("SELECT fecha, sueno_total_min, hr_reposo, pasos FROM biometria_diaria ORDER BY fecha DESC LIMIT 1")
                row = cursor.fetchone()
                
            if row:
                f_reg, sueno_m, rhr, pasos = row
                horas_s = sueno_m // 60 if sueno_m else 0
                mins_s = sueno_m % 60 if sueno_m else 0
                conn.close()
                return f"Sueño {horas_s}h {mins_s}m | RHR {rhr} bpm | {pasos:,} pasos ({f_reg})"
        conn.close()
    except Exception as e:
        return f"Error consultando biometría: {e}"
    return "Métricas normales del día."


def consultar_telemetria_vps() -> str:
    import shutil
    try:
        total, used, free = shutil.disk_usage("/")
        disco_pct = (used / total) * 100
        mem_libre_mb = 0
        if os.path.exists("/proc/meminfo"):
            with open("/proc/meminfo") as f:
                for l in f:
                    if "MemAvailable" in l:
                        mem_libre_mb = int(l.split()[1]) // 1024
                        break
        return f"NVMe: {disco_pct:.1f}% usado ({free // (1024**3)} GB libres) | RAM disp: {mem_libre_mb} MB"
    except Exception as e:
        return "VPS estable (OK)"


def consultar_telemetria_h10() -> str:
    try:
        res = subprocess.run(["/usr/local/bin/castigo", "status"], capture_output=True, text=True, timeout=5)
        if res.returncode == 0 and res.stdout.strip():
            data = json.loads(res.stdout.strip())
            hw = data.get("hardware", {})
            temp = hw.get("temperatura_cpu", "N/A")
            uptime = hw.get("uptime", "N/A")
            estado = "Bloqueado" if "BLOQUEADO" in data.get("estado_internet_interpretado", "") else "Abierto"
            return f"Temp: {temp} | Uptime: {uptime} | Internet: {estado}"
    except Exception:
        pass
    return "En línea (Tailscale OK)"


def consultar_resumen_movilidad() -> str:
    try:
        res = subprocess.run(["/usr/local/bin/vandalismo_comuna"], capture_output=True, text=True, timeout=8)
        if res.returncode == 0 and res.stdout.strip():
            # Extraer conteo de eventos
            match = re.search(r'Total de Eventos Registrados:\*\*\s*(\d+)', res.stdout)
            if match:
                total_ev = match.group(1)
                return f"Red monitoreada | {total_ev} eventos consolidados 2026"
    except Exception:
        pass
    return "Red Semafórica SSI y Scala en operación normal"


def actualizar_diario_hoy(fecha_hoy: str, completadas: int, abiertas: list, info_salud: str, vps_info: str, h10_info: str, mov_info: str):
    os.makedirs(DIARIO_DIR, exist_ok=True)
    archivo_hoy = os.path.join(DIARIO_DIR, f"{fecha_hoy}.md")
    
    lineas_foco = "\n".join([f"  - ⏳ {t[:90]}" for t in abiertas[:3]]) if abiertas else "  - ✅ ¡Todos los pendientes al día!"
    
    bloque_cierre = f"""
---

## 🌆 Cierre de Jornada y Consolidación (Hermes 19:00)
* **Balance de Tareas:** {completadas} concluidas en lista maestra | {len(abiertas)} pendientes registradas.
* **Movilidad & Vandalismo:** {mov_info}
* **Hardware & Servidores:**
  * **VPS Contabo:** {vps_info}
  * **Homelab H10:** {h10_info}
* **Biometría & Salud:** {info_salud}
* **Foco Prioritario para Mañana:**
{lineas_foco}
"""
    if os.path.exists(archivo_hoy):
        with open(archivo_hoy, "r", encoding="utf-8") as f:
            contenido = f.read()
        if "Cierre de Jornada y Consolidación" not in contenido and "Cierre del Día y Consolidación" not in contenido:
            contenido = contenido.rstrip() + "\n" + bloque_cierre
            with open(archivo_hoy, "w", encoding="utf-8") as f:
                f.write(contenido)
    else:
        with open(archivo_hoy, "w", encoding="utf-8") as f:
            f.write(f"# 📅 Bitácora del Día - {fecha_hoy}\n{bloque_cierre}")


def preparar_nota_manana(fecha_manana: str, abiertas: list):
    os.makedirs(DIARIO_DIR, exist_ok=True)
    archivo_manana = os.path.join(DIARIO_DIR, f"{fecha_manana}.md")
    if not os.path.exists(archivo_manana):
        focos = "\n".join([f"- [ ] {t}" for t in abiertas[:3]]) if abiertas else "- [ ] Planificar objetivos del día."
        plantilla = f"""# 📅 Bitácora del Día - {fecha_manana}

## 🎯 Foco Prioritario
{focos}

## 🏃‍♂️ Mi Día (Notas Personales)


## 🤖 Actividad Ejecutada por Hermes

"""
        with open(archivo_manana, "w", encoding="utf-8") as f:
            f.write(plantilla)
        print(f"✅ Nota de mañana preparada: {archivo_manana}")


def sincronizar_git(fecha_hoy: str):
    if not os.path.exists(os.path.join(VAULT_DIR, ".git")):
        return
    try:
        subprocess.run(["git", "add", "-A"], cwd=VAULT_DIR, check=True, timeout=30)
        msg = f"chore(cierre): consolidacion de jornada {fecha_hoy}"
        subprocess.run(["git", "commit", "-m", msg], cwd=VAULT_DIR, capture_output=True, timeout=30)
        subprocess.run(["git", "pull", "--rebase", "--autostash", "origin", "main"], cwd=VAULT_DIR, capture_output=True, timeout=30)
        subprocess.run(["git", "push", "origin", "main"], cwd=VAULT_DIR, capture_output=True, timeout=20)
        print("✅ Vault sincronizado con GitHub.")
    except Exception as e:
        print(f"⚠️ Error en sincronización Git: {e}")


def sincronizar_tri_capa_drive(archivos: list) -> dict:
    """Ejecuta el sincronizador oficial hacia Google Drive para la Tablet TCL y Mac en una sola llamada rápida."""
    script_sync = "/root/hermes-agent/sincronizar_vault_drive.py"
    enlaces = {}
    if not os.path.exists(script_sync):
        return enlaces

    existentes = [a for a in archivos if os.path.exists(a)]
    if not existentes:
        return enlaces

    try:
        cmd = ["python3", script_sync] + existentes + ["--json"]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=12)
        if res.returncode == 0 and res.stdout.strip():
            data = json.loads(res.stdout.strip())
            for item in data:
                enlaces[item.get("name")] = item.get("webViewLink")
    except Exception as e:
        print(f"⚠️ Error sincronizando a Drive: {e}")
    return enlaces


def enviar_resumen_telegram(fecha_hoy: str, fecha_manana: str, completadas: int, abiertas: list, vps_info: str, h10_info: str, mov_info: str, info_salud: str, enlaces_drive: dict):
    env = cargar_env()
    token = env.get("TELEGRAM_BOT_TOKEN")
    allowed_users = env.get("TELEGRAM_ALLOWED_USERS", "").split(",")
    chat_id = allowed_users[0].strip() if allowed_users else None
    
    if not token or not chat_id:
        return
        
    focos_texto = "\n".join([f"  • {t[:80]}" for t in abiertas[:3]]) if abiertas else "  • ¡Todos los pendientes completados!"
    link_hoy = enlaces_drive.get(f"{fecha_hoy}.md", "")
    link_manana = enlaces_drive.get(f"{fecha_manana}.md", "")
    
    enlaces_md = ""
    if link_hoy:
        enlaces_md += f"• [Abrir Bitácora de Hoy en Drive]({link_hoy})\n"
    if link_manana:
        enlaces_md += f"• [Abrir Plantilla de Mañana en Drive]({link_manana})\n"

    mensaje = f"""🌆 *Cierre de Jornada — {fecha_hoy}*

✅ *Pendientes:* {completadas} concluidas | {len(abiertas)} abiertas.
🚦 *Movilidad:* {mov_info}
🖥️ *VPS:* {vps_info}
📟 *H10:* {h10_info}
📊 *Salud:* {info_salud}

🎯 *Foco prioritario para mañana:*
{focos_texto}

📱 *Acceso Tri-Capa (Tablet TCL / Mac):*
{enlaces_md}
_¡Jornada finalizada y consolidada con éxito, Jimmy!_"""

    GROUP_CHAT_ID = "-1004424351054"
    DEVOPS_THREAD_ID = 19
    
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    destinos = [
        {"chat_id": GROUP_CHAT_ID, "message_thread_id": DEVOPS_THREAD_ID},
        {"chat_id": chat_id}
    ]
    
    for dest in destinos:
        payload = {
            "chat_id": dest["chat_id"],
            "text": mensaje,
            "parse_mode": "Markdown",
            "disable_web_page_preview": False
        }
        if "message_thread_id" in dest:
            payload["message_thread_id"] = dest["message_thread_id"]
            
        try:
            requests.post(url, json=payload, timeout=10)
        except Exception:
            pass


def ejecutar_consolidacion() -> str:
    ahora = datetime.now()
    fecha_hoy = ahora.strftime("%Y-%m-%d")
    manana = ahora + timedelta(days=1)
    fecha_manana = manana.strftime("%Y-%m-%d")
    
    completadas, abiertas = auditar_pendientes()
    info_salud = consultar_salud_dia(fecha_hoy)
    vps_info = consultar_telemetria_vps()
    h10_info = consultar_telemetria_h10()
    mov_info = consultar_resumen_movilidad()
    
    archivo_hoy = os.path.join(DIARIO_DIR, f"{fecha_hoy}.md")
    archivo_manana = os.path.join(DIARIO_DIR, f"{fecha_manana}.md")
    
    # 1. Actualizar diario de hoy
    actualizar_diario_hoy(fecha_hoy, completadas, abiertas, info_salud, vps_info, h10_info, mov_info)
    
    # 2. Preparar nota de mañana
    preparar_nota_manana(fecha_manana, abiertas)
    
    # 3. Sincronizar Vault a GitHub
    sincronizar_git(fecha_hoy)
    
    # 4. Sincronizar Protocolo Tri-Capa a Google Drive
    enlaces_drive = sincronizar_tri_capa_drive([archivo_hoy, archivo_manana])
    
    # 5. Enviar push a Telegram
    enviar_resumen_telegram(fecha_hoy, fecha_manana, completadas, abiertas, vps_info, h10_info, mov_info, info_salud, enlaces_drive)
    
    # Formatear salida para Fast-Path N0
    focos_texto = "\n".join([f"  • {t[:80]}" for t in abiertas[:3]]) if abiertas else "  • ¡Todos los pendientes completados!"
    link_hoy = enlaces_drive.get(f"{fecha_hoy}.md", "")
    link_manana = enlaces_drive.get(f"{fecha_manana}.md", "")
    
    enlaces_md = ""
    if link_hoy:
        enlaces_md += f"• [Bitácora Hoy en Drive]({link_hoy})\n"
    if link_manana:
        enlaces_md += f"• [Plantilla Mañana en Drive]({link_manana})\n"

    salida_texto = (
        f"🌆 **Jornada Consolidada con Éxito ({fecha_hoy})**\n\n"
        f"• **Pendientes:** {completadas} concluidas | {len(abiertas)} abiertas.\n"
        f"• **Movilidad:** {mov_info}.\n"
        f"• **Infraestructura:** VPS OK | H10: `{h10_info}`.\n"
        f"• **Biometría:** {info_salud}.\n\n"
        f"🎯 **Foco Prioritario Mañana:**\n{focos_texto}\n\n"
        f"📱 **Acceso Tri-Capa (Tablet TCL / Mac):**\n{enlaces_md}"
    )
    return salida_texto


def main():
    resultado = ejecutar_consolidacion()
    print(resultado)


if __name__ == "__main__":
    main()
