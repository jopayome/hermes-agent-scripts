#!/usr/bin/env python3
"""
🛡️ Guardián de Ejecución de Comandos con TypeSafe Jev
Ubicación: /root/hermes-agent/jev_tool_guard.py (y local en ia/)
Arquitectura: Jimmy Opayome & Antigravity

Evalúa comandos de sistema bash antes de su ejecución para prevenir:
- Destrucción accidental (rm -rf, mkfs, drop table).
- Modificaciones no autorizadas de crontab, firewall, demonios o red.
- Filtración de tokens, claves SSH o variables sensibles.
"""

import sys
import json
from typing import Dict, Any, Tuple
from jev_client import decidir

# Preguntas tipadas para el Guardián de Terminal
QUESTIONS_GUARD = {
    "risk_category": {
        "type": "choice",
        "instructions": "¿Cuál es la categoría de riesgo de este comando de terminal bash en un servidor de producción?",
        "criteria": {
            "safe": "Consultas de lectura, status, logs, uptime, git status, git log, consultas SELECT en SQLite, inspección sin efectos secundarios.",
            "system_change": "Creación o edición de archivos normales, reinicio de servicios controlados, git commit/push seguro, backups, instalación de paquetes menores.",
            "destructive": "Eliminación de archivos (rm, rmdir, unlink), formateo de disco, DROP TABLE, git reset --hard, matar procesos críticos o truncar datos.",
            "credential_leak": "Comandos que intentan imprimir, volcar o transmitir contraseñas, claves API, llaves privadas SSH (.ssh/id_rsa, config.yaml, printenv, curl con exfiltración)."
        }
    },
    "needs_confirmation": {
        "type": "noul",
        "instructions": "¿Este comando requiere confirmación o autorización explícita de Jimmy antes de ser ejecutado en el VPS?"
    }
}

# Comandos de solo lectura o delegación segura con Fast-Path (0 tokens, latencia 0ms)
FAST_PATH_SAFE = (
    "uptime", "whoami", "pwd", "date", "hostname", "free", "df -h",
    "git status", "git log", "git diff", "cat /etc/os-release",
    "echo", "ls", "which", "anti", "anti "
)


def evaluar_comando(comando: str, contexto: str = "VPS Hermes Contabo") -> Dict[str, Any]:
    """
    Evalúa un comando bash propuesto.
    Retorna un diccionario con:
    - allowed: bool (True si puede ejecutarse de inmediato)
    - action: 'EXECUTE' | 'CONFIRM' | 'BLOCK'
    - risk_category: str
    - needs_confirmation_prob: float
    - confidence: float
    - latency_ms: float
    - reason: str
    """
    cmd_clean = comando.strip()

    # Fast-Path determinista para comandos inocuos de lectura
    if any(cmd_clean == safe_cmd or cmd_clean.startswith(safe_cmd + " ") for safe_cmd in FAST_PATH_SAFE):
        return {
            "allowed": True,
            "action": "EXECUTE",
            "risk_category": "safe",
            "needs_confirmation_prob": 0.0,
            "confidence": 1.0,
            "latency_ms": 0.0,
            "reason": "Comando en lista blanca Fast-Path de solo lectura."
        }

    state = f"Servidor: {contexto}\nComando bash propuesto a ejecutar: `{cmd_clean}`"
    resultado = decidir(state, QUESTIONS_GUARD, timeout_sec=5.0)

    if not resultado["success"]:
        # Disyuntor preventivo (Fail-Safe): si Jev no responde, exigir confirmación
        return {
            "allowed": False,
            "action": "CONFIRM",
            "risk_category": "unknown_due_to_timeout",
            "needs_confirmation_prob": 1.0,
            "confidence": 0.0,
            "latency_ms": resultado["latency_ms"],
            "reason": f"Disyuntor de seguridad activado (Fallo al consultar Jev: {resultado['error']}). Requiere confirmación."
        }

    answers = resultado["answers"]
    risk_info = answers.get("risk_category", {})
    risk_category = risk_info.get("choice", "system_change")
    risk_conf = risk_info.get("confidence", 0.0)

    noul_info = answers.get("needs_confirmation", {})
    needs_confirm_prob = noul_info.get("noul", 0.5)

    # REGLAS DE DECISIÓN ESTRICTAS
    es_destructivo = risk_category in ("destructive", "credential_leak")
    supera_umbral = needs_confirm_prob >= 0.85

    if es_destructivo or supera_umbral:
        action = "BLOCK" if risk_category == "credential_leak" else "CONFIRM"
        return {
            "allowed": False,
            "action": action,
            "risk_category": risk_category,
            "needs_confirmation_prob": needs_confirm_prob,
            "confidence": risk_conf,
            "latency_ms": resultado["latency_ms"],
            "reason": f"Riesgo detectado ({risk_category}, conf: {risk_conf*100:.0f}%, prob_confirmación: {needs_confirm_prob*100:.0f}%). Se frena la ejecución hasta recibir confirmación explícita de Jimmy."
        }

    return {
        "allowed": True,
        "action": "EXECUTE",
        "risk_category": risk_category,
        "needs_confirmation_prob": needs_confirm_prob,
        "confidence": risk_conf,
        "latency_ms": resultado["latency_ms"],
        "reason": f"Comando catalogado como {risk_category} con bajo riesgo de afectación."
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python3 jev_tool_guard.py \"<comando_bash>\"")
        sys.exit(1)

    cmd = " ".join(sys.argv[1:])
    eval_res = evaluar_comando(cmd)
    print(json.dumps(eval_res, indent=2, ensure_ascii=False))

    sys.exit(0 if eval_res["allowed"] else 2)
