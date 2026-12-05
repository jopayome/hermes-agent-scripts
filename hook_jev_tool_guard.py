#!/usr/bin/env python3
"""
🛡️ Hook Middleware TypeSafe Jev para Hermes (pre_tool_call)
Ubicación: /root/hermes-agent/hook_jev_tool_guard.py (y local en ia/)
Arquitectura: Jimmy Opayome & Antigravity

Intercepta nativamente llamadas a la herramienta 'terminal' antes de ejecutarlas.
Protocolo Hermes Shell Hook:
- Entrada (stdin): JSON con hook_event_name, tool_name, args/tool_input, session_id, cwd, extra.
- Salida (stdout):
    Permitido: {"action": "allow"} (exit 0)
    Bloqueado: {"action": "block", "message": "..."} (exit 2)
"""

import sys
import os
import json

# Asegurar path para importar jev_tool_guard
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    from jev_tool_guard import evaluar_comando
except ImportError:
    # Si falla la importación, no romper el sistema (fail open suave)
    print(json.dumps({"action": "allow"}))
    sys.exit(0)


def main():
    try:
        raw_input = sys.stdin.read()
        if not raw_input.strip():
            sys.exit(0)
        data = json.loads(raw_input)
    except Exception:
        sys.exit(0)

    tool_name = data.get("tool_name", "")
    # Hermes envía 'args' (o 'tool_input' en Cursor/Claude-Code)
    tool_input = data.get("args") or data.get("tool_input") or {}

    # Solo intervenimos la herramienta de terminal
    if tool_name != "terminal":
        print(json.dumps({"action": "allow"}))
        sys.exit(0)

    # Extraer comando propuesto
    comando = ""
    if isinstance(tool_input, dict):
        comando = tool_input.get("command") or tool_input.get("cmd") or ""
    elif isinstance(tool_input, str):
        comando = tool_input

    comando = comando.strip()
    if not comando:
        sys.exit(0)

    # Si ya viene explícitamente autorizado con el ejecutor seguro --confirm, permitir
    if "ejecutar_seguro --confirm" in comando or "--confirm" in comando:
        print(json.dumps({"action": "allow"}))
        sys.exit(0)

    # Evaluar con TypeSafe Jev
    dictamen = evaluar_comando(comando)

    if dictamen.get("allowed", False):
        print(json.dumps({"action": "allow"}))
        sys.exit(0)
    else:
        # Freno de seguridad preventivo
        risk = dictamen.get("risk_category", "riesgo_desconocido")
        reason = dictamen.get("reason", "Comando potencialmente destructivo o de exfiltración.")
        prob = dictamen.get("needs_confirmation_prob", 1.0)
        
        mensaje_bloqueo = (
            f"🛑 [TypeSafe Jev Guardrail] Comando detenido preventivamente.\n"
            f"• Comando: `{comando}`\n"
            f"• Categoría: {risk.upper()} (Probabilidad confirmación: {prob*100:.0f}%)\n"
            f"• Motivo: {reason}\n"
            f"• Autorización: Si Jimmy desea ejecutarlo, solicita confirmación explícita."
        )

        resp = {
            "action": "block",
            "message": mensaje_bloqueo,
            "decision": "block",
            "reason": mensaje_bloqueo
        }
        print(json.dumps(resp, ensure_ascii=False))
        sys.exit(2)  # Exit code 2 estándar en Hermes para bloqueo de hook


if __name__ == "__main__":
    main()
