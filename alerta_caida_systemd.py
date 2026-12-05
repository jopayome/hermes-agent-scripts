#!/usr/bin/env python3
"""
🚨 alerta_caida_systemd.py — Notificador de Emergencia OnFailure de Systemd
Disparado automáticamente por Linux únicamente si un servicio crítico colapsa.
"""

import sys
import os
import requests
from datetime import datetime

HERMES_ENV = "/root/.hermes/.env"

def main():
    service_name = sys.argv[1] if len(sys.argv) > 1 else "Servicio Desconocido"
    hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Cargar credenciales Telegram
    env = {}
    if os.path.exists(HERMES_ENV):
        with open(HERMES_ENV, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip("\"'")
                    
    token = env.get("TELEGRAM_BOT_TOKEN")
    allowed_users = env.get("TELEGRAM_ALLOWED_USERS", "").split(",")
    chat_id = allowed_users[0].strip() if allowed_users else None
    
    if not token or not chat_id:
        print("Sin credenciales de Telegram.")
        sys.exit(1)
        
    mensaje = f"""🚨 *ALERTA CRÍTICA VPS — HERMES AGENT*

⚠️ El servicio `{service_name}` ha colapsado o falló repetidamente.
🕒 *Hora:* {hora}
🖥️ *Servidor:* Contabo EU (185.182.187.128)

_Se intentará autorecuperación. Si persiste, verifica en consola con: systemctl status {service_name}_"""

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
            "parse_mode": "Markdown"
        }
        if "message_thread_id" in dest:
            payload["message_thread_id"] = dest["message_thread_id"]
        try:
            requests.post(url, json=payload, timeout=10)
            print(f"Alerta enviada a {dest['chat_id']}.")
        except Exception as e:
            print(f"Error enviando alerta: {e}")

if __name__ == "__main__":
    main()
