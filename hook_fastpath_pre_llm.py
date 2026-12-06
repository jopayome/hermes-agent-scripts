#!/usr/bin/env python3
"""
⚡ Hook Shell pre_llm_call: Fast-Path N0 y Enrutamiento Jev
Ubicación: /root/hermes-agent/hook_fastpath_pre_llm.py (y local en ia/)
Arquitectura: Jimmy Opayome & Antigravity

Intercepta el turno de conversación justo antes de enviar a Gemini/LLM.
- Limpia cabeceras de respuesta citadas de Telegram ([Replying to: "..."]).
- Si el mensaje es una delegación pesada a Anti Engine ('Anti, ...'), inyecta en <5ms
  la instrucción directa para ejecutar `anti` vía terminal (evitando el timeout de 15s del hook).
- Si es un comando Nivel 0 determinista (incluyendo sincronización de Vault), lo resuelve en <5s.
"""

import sys
import os
import re
import json
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)


def limpiar_reply_telegram(texto: str) -> str:
    """Elimina el bloque [Replying to: "..."] que inyecta Telegram al responder un mensaje."""
    limpio = re.sub(r'^\[Replying to:\s*".*?"\]\s*', '', texto.strip(), flags=re.DOTALL)
    return limpio.strip()


def es_sincronizacion_vault(msg_l: str) -> bool:
    gatillos_sync = [
        "sincronizar el vault", "sincroniza el vault", "sincronizar vault", "sincroniza vault",
        "sincronizar obsidian", "sincroniza obsidian", "sincronizar el segundo cerebro",
        "sincroniza el segundo cerebro", "1cg3n_s90ookpmlzfhqfutny_36emd0yb"
    ]
    return any(g in msg_l for g in gatillos_sync)


def main():
    try:
        raw_input = sys.stdin.read()
        if not raw_input.strip():
            sys.exit(0)
        data = json.loads(raw_input)
    except Exception:
        sys.exit(0)

    user_message = data.get("user_message") or ""
    if not user_message and "extra" in data:
        user_message = data["extra"].get("user_message", "")

    user_message = limpiar_reply_telegram(str(user_message))
    if not user_message:
        sys.exit(0)

    msg_l = user_message.lower()

    # Si es una orden para Anti (y NO es el atajo instantáneo de sincronizar vault),
    # no bloquear el hook de 15s: instruir al agente en 1ms para invocar `anti` por terminal.
    es_orden_anti = bool(
        re.search(r'(?:^|[,;\s])@?anti\b', msg_l) or
        "dile a anti" in msg_l or
        "pidele a anti" in msg_l or
        "pídele a anti" in msg_l
    )
    if es_orden_anti and not es_sincronizacion_vault(msg_l):
        safe_msg = user_message.replace('"', '\\"')
        context_injection = (
            f"🧑‍🍳 [ORDEN DIRECTA PARA ANTI ENGINE]:\n"
            f"Jimmy solicita la intervención de Anti Engine. Ejecuta INMEDIATAMENTE en un solo paso vía `terminal`:\n"
            f"`anti \"{safe_msg}\"`\n"
            f"PROHIBIDO usar `despachador_atajos.py` para este mensaje. Entrega el resultado de `anti` directamente a Jimmy."
        )
        print(json.dumps({"context": context_injection}, ensure_ascii=False))
        sys.exit(0)

    # Si el mensaje contiene una URL web (no Drive), recordar usar extract_url por terminal en vez de web_extract
    m_url = re.search(r"https?://\S+", user_message)
    if m_url and "drive.google.com" not in m_url.group(0) and "docs.google.com" not in m_url.group(0):
        url_clean = m_url.group(0).rstrip(".,);?!")
        ctx = (
            f"🌐 [LECTURA WEB HEADLESS]: El usuario compartió la URL {url_clean}. "
            f"PROHIBIDO llamar a `web_extract` (no funciona con DuckDuckGo). "
            f"Ejecuta `extract_url \"{url_clean}\"` vía `terminal` y responde con base en ese texto."
        )
        print(json.dumps({"context": ctx}, ensure_ascii=False))
        sys.exit(0)

    script_path = os.path.join(BASE_DIR, "despachador_atajos.py")
    if not os.path.exists(script_path):
        script_path = "/root/hermes-agent/despachador_atajos.py"

    if not os.path.exists(script_path):
        sys.exit(0)

    try:
        res = subprocess.run(
            ["python3", script_path, user_message, "--json"],
            capture_output=True,
            text=True,
            timeout=12
        )
        if res.returncode == 0 and res.stdout.strip():
            payload = json.loads(res.stdout.strip())
            if payload.get("status") == "COMPLETED_LOCAL":
                salida = payload.get("respuesta", "").strip()
                if salida:
                    context_injection = (
                        f"⚡ [FAST-PATH N0 EJECUTADO LOCALMENTE]:\n"
                        f"{salida}\n\n"
                        f"INSTRUCCIÓN OBLIGATORIA: El resultado ya fue calculado localmente a $0 tokens. "
                        f"Emite ÚNICAMENTE el resultado anterior tal cual sin llamar a ninguna herramienta."
                    )
                    print(json.dumps({"context": context_injection}, ensure_ascii=False))
                    sys.exit(0)
    except Exception:
        pass

    sys.exit(0)


if __name__ == "__main__":
    main()
