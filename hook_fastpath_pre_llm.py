#!/usr/bin/env python3
"""
⚡ Hook Shell pre_llm_call: Fast-Path Minimalista N0 (Opción 1)
Solo intercepta comandos cortos e inequívocos (Domótica, H10/Castigo,
Tokens, Cierre de jornada, Sync Vault, Anti y URLs -> extract_url).
Todo lo demás (ENRUTA, SSI, Drive, Obsidian, NotebookLM, preguntas abiertas)
pasa libre a Hermes v0.23.6 + Skills bajo demanda sin secuestros.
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
    limpio = re.sub(r'^\[Replying to:\s*".*?"\]\s*', '', texto.strip(), flags=re.DOTALL)
    limpio = re.sub(r'^\[[^\]]+\]\s*', '', limpio).strip()
    return limpio


def es_sincronizacion_vault(msg_l: str) -> bool:
    gatillos = (
        "sincronizar el vault", "sincroniza el vault", "sincronizar vault", "sincroniza vault",
        "sincronizar obsidian", "sincroniza obsidian", "sincronizar el segundo cerebro",
        "sincroniza el segundo cerebro"
    )
    return any(g in msg_l for g in gatillos)


def es_fastpath_inequivoco(msg_l: str) -> bool:
    """Lista blanca estricta: solo comandos cortos donde no existe ambigüedad."""
    if es_sincronizacion_vault(msg_l):
        return True

    if len(msg_l) > 48:
        return False

    # 1. Domótica instantánea
    dom_exact = {
        "casa", "/casa", "estado casa", "estado de la casa", "luces",
        "comedor", "/comedor", "balcon", "balcón", "/balcon", "/balcón",
        "impresora", "/impresora", "apagar luces", "/apagar_luces",
        "encender tv", "apagar tv", "prende tv", "apaga tv", "smart tv", "tv",
    }
    if msg_l in dom_exact:
        return True
    if re.match(r'^(apaga|apagar|prende|prender|enciende|encender)\s+(la\s+|el\s+|las\s+)?(luz|luces|comedor|balc[oó]n|sal[oó]n|impresora|tv|televisor)\b', msg_l):
        return True

    # 2. H10 / Control Parental explícito
    if re.match(r'^(estado(\s+de)?\s+h10|castigo\b|(cortar|quitar|poner|restaurar|levantar)\s+internet\b)', msg_l):
        return True

    # 3. Comandos exactos de sistema
    sys_exact = {
        "consumo de tokens", "saldo de tokens", "tokens",
        "cierra el dia", "cierra el día", "consolida la jornada", "cierre de jornada",
    }
    if msg_l in sys_exact:
        return True

    return False


def main():
    try:
        raw_input = sys.stdin.read()
        if not raw_input.strip():
            sys.exit(0)
        data = json.loads(raw_input)
    except Exception:
        sys.exit(0)

    user_message = data.get("user_message") or ""
    if not user_message and isinstance(data.get("extra"), dict):
        user_message = data["extra"].get("user_message", "")

    user_message = limpiar_reply_telegram(str(user_message))
    if not user_message:
        sys.exit(0)

    msg_l = re.sub(r'^[^\w/]+', '', user_message.lower())
    msg_l = re.sub(r'\s+', ' ', msg_l).strip(" ?!.,¡¿")

    # 1. Delegación explícita a Anti Engine
    es_orden_anti = bool(
        re.match(r'^(?:(?:hola|buenos\s+d[ií]as|buenas\s+tardes|buenas\s+noches|hey|oye)[,\s]+)?@?anti\b', msg_l) or
        "dile a anti" in msg_l or "pidele a anti" in msg_l or "pídele a anti" in msg_l
    )
    if es_orden_anti and not es_sincronizacion_vault(msg_l):
        safe_msg = user_message.replace('"', '\\"')
        ctx = (
            f"🧑‍🍳 [ORDEN DIRECTA PARA ANTI ENGINE]:\n"
            f"Jimmy solicita la intervención de Anti Engine. Ejecuta INMEDIATAMENTE en un solo paso vía `terminal`:\n"
            f"`ejecutar_seguro \"anti '{safe_msg}'\"`\n"
            f"Entrega el resultado de `anti` directamente a Jimmy."
        )
        print(json.dumps({"context": ctx}, ensure_ascii=False))
        sys.exit(0)

    # 2. URL web (no Drive/Docs) -> forzar extract_url por terminal (nunca web_extract)
    m_url = re.search(r'https?://\S+', user_message)
    if m_url and "drive.google.com" not in m_url.group(0) and "docs.google.com" not in m_url.group(0):
        url_clean = m_url.group(0).rstrip(".,);?!")
        ctx = (
            f"🌐 [LECTURA WEB HEADLESS]: El usuario compartió la URL {url_clean}. "
            f"PROHIBIDO llamar a `web_extract` (no funciona con DuckDuckGo). "
            f"Ejecuta `extract_url \"{url_clean}\"` vía `terminal` y responde con base en ese texto."
        )
        print(json.dumps({"context": ctx}, ensure_ascii=False))
        sys.exit(0)

    # 3. Fast-Path Minimalista: solo lista blanca inequívoca
    if not es_fastpath_inequivoco(msg_l):
        sys.exit(0)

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
            if isinstance(payload, dict) and payload.get("status") == "COMPLETED_LOCAL":
                salida = (payload.get("respuesta") or "").strip()
                if salida:
                    ctx = (
                        f"⚡ [FAST-PATH N0 EJECUTADO LOCALMENTE]:\n"
                        f"{salida}\n\n"
                        f"INSTRUCCIÓN OBLIGATORIA: El resultado ya fue calculado localmente a $0 tokens. "
                        f"Emite ÚNICAMENTE el resultado anterior tal cual sin llamar a ninguna herramienta."
                    )
                    print(json.dumps({"context": ctx}, ensure_ascii=False))
                    sys.exit(0)
    except Exception:
        pass

    sys.exit(0)


if __name__ == "__main__":
    main()
