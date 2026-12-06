#!/usr/bin/env python3
"""
Monitor diario (0 tokens LLM) de condiciones de la Oferta Estudiantil Google One / Google AI Pro.
Vigila cambios en https://one.google.com/offer/studentoffer8?hl=es-419 y envía alertas/recordatorios por Telegram.
"""

import datetime
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

URL = "https://one.google.com/offer/studentoffer8?hl=es-419"
OFFER_PAGE = "https://one.google.com/u/1/ai-student?g1_landing_page=1"
STATE_FILE = "/root/hermes-agent/.cache/google_ai_student_state.json"
ENV_FILE = "/root/.hermes/.env"

REMINDER_DATES = {
    "2026-12-20": (
        "🎓 Recordatorio Google AI Pro Estudiante (quedan 11 días)\n"
        "• La oferta estudiantil vence el 31 de dic de 2026 (tu plan actual vence el 13 de ene).\n"
        "• Prepara tu correo universitario / certificado de matrícula para SheerID y método de pago.\n"
        "• Plan objetivo: Google AI Pro ($20.000/mes hasta 4 años) para conservar Antigravity + créditos GCP de Hermes.\n"
        f"• Enlace: {OFFER_PAGE}"
    ),
    "2026-12-26": (
        "🚨 Ventana recomendada HOY — Canje Google AI Pro Estudiante\n"
        "• Quedan 5 días antes del cierre (31 dic 2026).\n"
        "• Pasos: 1) Salir del grupo familiar (si lo harás en jopayome@gmail.com), 2) Activar Google AI Pro ($20.000/mes) con SheerID, 3) Verificar Google Developer Program Premium (créditos GCP de Hermes).\n"
        f"• Enlace: {OFFER_PAGE}"
    ),
    "2026-12-29": (
        "⚠️ Penúltimo aviso — Google AI Pro Estudiante vence en 2 días (31 dic 2026)\n"
        "• Si aún no has hecho el cambio, hazlo hoy para dar margen a la validación de SheerID y no perder Antigravity ni los créditos GCP de Hermes.\n"
        f"• Enlace: {OFFER_PAGE}"
    ),
    "2026-12-30": (
        "🔴 ÚLTIMO AVISO — La oferta Google AI Pro Estudiante vence MAÑANA (31 dic 2026)\n"
        "• Canjea hoy Google AI Pro ($20.000/mes) para conservar Antigravity y los créditos mensuales de Google Cloud.\n"
        f"• Enlace: {OFFER_PAGE}"
    ),
}


def load_telegram_creds():
    token = None
    chat_id = None
    quotes = "\"' "
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("TELEGRAM_BOT_TOKEN=") and not token:
                    token = line.split("=", 1)[1].strip(quotes)
                elif line.startswith("TELEGRAM_ALLOWED_USERS=") and not chat_id:
                    chat_id = line.split("=", 1)[1].strip(quotes).split(",")[0].strip(quotes)
    return token, chat_id


def send_telegram(text: str) -> bool:
    token, chat_id = load_telegram_creds()
    if not token or not chat_id:
        print("WARN: No se encontraron credenciales de Telegram en /root/.hermes/.env", file=sys.stderr)
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": text, "disable_web_page_preview": "true"}).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status == 200
    except Exception as e:
        print(f"ERROR enviando Telegram: {e}", file=sys.stderr)
        return False


def fetch_terms_text() -> str:
    res = subprocess.run(
        ["extract_url", URL],
        capture_output=True,
        text=True,
        timeout=45,
        check=True,
    )
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in res.stdout.splitlines()]
    lines = [ln for ln in lines if ln]
    text = "\n".join(lines)
    if len(text) < 200 or "Google One" not in text:
        raise RuntimeError(f"Contenido inesperado o vacío al leer {URL} (len={len(text)})")
    return text


def extract_key_lines(text: str):
    updated = ""
    deadline = ""
    for ln in text.splitlines():
        low = ln.lower()
        if not updated and ("última actualización" in low or "last updated" in low):
            updated = ln
        if not deadline and ("vence el" in low or "expires" in low or "31 de diciembre" in low):
            deadline = ln
    return updated, deadline


def main():
    today = datetime.date.today().isoformat()
    if today > "2027-01-15":
        print(f"[{today}] Ventana de monitoreo finalizada (>2027-01-15). Sin acción.")
        return 0

    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    text = fetch_terms_text()
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    updated, deadline = extract_key_lines(text)

    prev = None
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            prev = json.load(f)

    reminded = list(prev.get("reminded_dates", [])) if prev else []

    if prev is None:
        state = {
            "url": URL,
            "sha256": digest,
            "updated_line": updated,
            "deadline_line": deadline,
            "text": text,
            "first_seen": today,
            "last_checked": today,
            "reminded_dates": reminded,
        }
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        print(f"[{today}] Baseline guardado. sha256={digest[:12]} | {updated} | {deadline}")
        return 0

    if prev.get("sha256") != digest:
        old_lines = prev.get("text", "").splitlines()
        new_lines = text.splitlines()
        diff_lines = list(difflib.unified_diff(old_lines, new_lines, lineterm="", n=1))
        changes = [ln for ln in diff_lines if (ln.startswith("+") or ln.startswith("-")) and not ln.startswith("+++") and not ln.startswith("---")]
        diff_snippet = "\n".join(changes[:18])
        if len(diff_snippet) > 1500:
            diff_snippet = diff_snippet[:1500] + "\n..."

        msg = (
            "🔔 CAMBIO DETECTADO en condiciones de Google One / AI Estudiantes\n"
            f"• Fecha doc: {updated or 'N/D'}\n"
            f"• Vigencia: {deadline or 'Revisar cambios abajo'}\n"
            f"• URL: {URL}\n\n"
            f"Cambios detectados:\n{diff_snippet}"
        )
        sent = send_telegram(msg)
        print(f"[{today}] CAMBIO DETECTADO (sha256 {prev.get('sha256','')[:10]} -> {digest[:10]}). Telegram={sent}")

        prev["sha256"] = digest
        prev["updated_line"] = updated
        prev["deadline_line"] = deadline
        prev["text"] = text
        prev["last_changed"] = today
    else:
        print(f"[{today}] Sin cambios en {URL} (sha256={digest[:12]}).")

    if today in REMINDER_DATES and today not in reminded:
        if send_telegram(REMINDER_DATES[today]):
            reminded.append(today)
            print(f"[{today}] Recordatorio enviado por Telegram.")

    prev["last_checked"] = today
    prev["reminded_dates"] = reminded
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(prev, f, ensure_ascii=False, indent=2)

    return 0


if __name__ == "__main__":
    sys.exit(main())
