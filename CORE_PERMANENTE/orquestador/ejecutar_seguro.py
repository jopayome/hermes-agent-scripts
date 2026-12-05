#!/usr/bin/env python3
"""
🛡️ Ejecutor Seguro de Terminal Bash (Powered by TypeSafe Jev)
Ubicación: /root/hermes-agent/ejecutar_seguro.py (y /usr/local/bin/ejecutar_seguro)
Arquitectura: Jimmy Opayome & Antigravity

Uso:
    ejecutar_seguro "<comando_bash>"
    ejecutar_seguro --confirm "<comando_bash>"  (Fuerza ejecución con bypass autorizado)
    ejecutar_seguro --check-only "<comando_bash>" (Solo audita sin ejecutar)

Flujo:
1. Intercepta el comando antes de tocar la shell.
2. Consulta en ~200ms al Guardrail TypeSafe Jev (jev_tool_guard.py).
3. Si es 'safe' o 'system_change' autorizado: Ejecuta y retorna código de salida.
4. Si es 'destructive' o 'credential_leak': Frena de inmediato y solicita autorización.
"""

import sys
import os
import subprocess
from jev_tool_guard import evaluar_comando


def ejecutar(comando: str, bypass_confirm: bool = False, check_only: bool = False) -> int:
    cmd_clean = comando.strip()
    if not cmd_clean:
        print("⚠️ Comando vacío proporcionado.")
        return 1

    # 1. Evaluación preventiva con TypeSafe Jev
    dictamen = evaluar_comando(cmd_clean)
    allowed = dictamen["allowed"]
    action = dictamen.get("action", "EXECUTE")
    risk = dictamen.get("risk_category", "unknown")
    conf = dictamen.get("confidence", 0.0)
    prob_conf = dictamen.get("needs_confirmation_prob", 0.0)
    lat_ms = dictamen.get("latency_ms", 0.0)
    motivo = dictamen.get("reason", "")

    # Modo auditoría rápida (--check-only)
    if check_only:
        print(f"🔍 AUDITORÍA DE SEGURIDAD JEV ({lat_ms:.1f}ms):")
        print(f"   Comando:    `{cmd_clean}`")
        print(f"   Categoría:  {risk} ({conf*100:.0f}% conf)")
        print(f"   Prob Conf:  {prob_conf*100:.0f}%")
        print(f"   Dictamen:   {action} (Permitido: {allowed})")
        print(f"   Detalle:    {motivo}")
        return 0 if allowed else 2

    # 2. Bloqueo de seguridad si no está permitido y no hay confirmación explícita
    if not allowed and not bypass_confirm:
        print("\n" + "🛑" * 40, file=sys.stderr)
        print("🛑 ALERTA DE SEGURIDAD JEV: COMANDO DETENIDO PREVENTIVAMENTE", file=sys.stderr)
        print("🛑" * 40, file=sys.stderr)
        print(f"💻 Comando propuesto: `{cmd_clean}`", file=sys.stderr)
        print(f"⚠️ Categoría de Riesgo: {risk.upper()} (Confianza: {conf*100:.0f}%)", file=sys.stderr)
        print(f"📊 Probabilidad de requerir confirmación: {prob_conf*100:.0f}%", file=sys.stderr)
        print(f"⏱️ Tiempo de evaluación: {lat_ms:.1f}ms", file=sys.stderr)
        print(f"📝 Motivo: {motivo}", file=sys.stderr)
        print("-" * 80, file=sys.stderr)
        print("💡 Para ejecutarlo con autorización explícita de Jimmy, usa:", file=sys.stderr)
        print(f"   ejecutar_seguro --confirm \"{cmd_clean}\"\n", file=sys.stderr)
        return 126  # Código estándar POSIX para comando detenido

    # 3. Si se usó bypass con --confirm, registrar advertencia
    if not allowed and bypass_confirm:
        print(f"⚠️ [BYPASS DE SEGURIDAD AUTORIZADO] Ejecutando comando de riesgo: `{cmd_clean}`", file=sys.stderr)

    # 4. Ejecución del comando en bash
    try:
        proc = subprocess.run(
            cmd_clean,
            shell=True,
            executable="/bin/bash"
        )
        return proc.returncode
    except Exception as e:
        print(f"❌ Error al ejecutar el comando: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: ejecutar_seguro [--confirm|--check-only] \"<comando_bash>\"")
        sys.exit(1)

    args = sys.argv[1:]
    bypass = False
    check_only = False

    if "--confirm" in args:
        bypass = True
        args.remove("--confirm")
    elif "--check-only" in args:
        check_only = True
        args.remove("--check-only")

    cmd = " ".join(args)
    codigo_salida = ejecutar(cmd, bypass_confirm=bypass, check_only=check_only)
    sys.exit(codigo_salida)
