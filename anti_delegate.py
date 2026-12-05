#!/usr/bin/env python3
"""
🧑‍🍳 anti_delegate.py — Conector de Ingeniería Hermes → Antigravity Engine (agy)
Ubicación: /root/hermes-agent/anti_delegate.py (y /usr/local/bin/anti)
Arquitectura: Jimmy Opayome & Antigravity (Anti)

Permite a Hermes invocar a Antigravity (agy) directamente desde Telegram
o consola, manteniendo continuidad multiturno, seguridad y control de cuota.
"""

import sys
import os
import re
import json
import time
import subprocess
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Tuple

# === CONFIGURACIÓN ===
AGY_BIN = "/root/.local/bin/agy"
SESSION_STATE_FILE = "/root/.hermes/anti_session.json"
OBSIDIAN_ENTREGAS = "/root/hermes-agent/obsidian_vault/05_Hermes/02_Entregas_e_Informes"
VAULT_DIR = "/root/hermes-agent/obsidian_vault"
MAX_CHARS_TELEGRAM = 3800
DEFAULT_TIMEOUT_SEC = 240
DEFAULT_MODEL = "gemini-3.8-flash-medium"
SESSION_MAX_IDLE_MIN = 120  # Si pasaron >2h desde el último turno, iniciar nueva sesión salvo -c


def limpiar_prompt(texto: str) -> str:
    """Elimina prefijos comunes como 'Anti,', '@anti', 'anti:' para no confundir al modelo."""
    p = texto.strip()
    p = re.sub(r'^(?:@?anti\s*[:,]?\s*)', '', p, flags=re.IGNORECASE)
    return p.strip()


def cargar_estado_sesion() -> Dict[str, Any]:
    """Carga metadatos de la última sesión para continuidad inteligente."""
    if os.path.exists(SESSION_STATE_FILE):
        try:
            with open(SESSION_STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"ultima_interaccion": None, "total_turnos": 0}


def guardar_estado_sesion(estado: Dict[str, Any]):
    """Guarda estado de la sesión atómicamente."""
    os.makedirs(os.path.dirname(SESSION_STATE_FILE), exist_ok=True)
    tmp = SESSION_STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(estado, f, indent=2, ensure_ascii=False)
    os.rename(tmp, SESSION_STATE_FILE)


def debe_continuar(forzar_continue: bool) -> bool:
    """Determina si se debe pasar el flag -c a agy."""
    if forzar_continue:
        return True

    estado = cargar_estado_sesion()
    ultimo = estado.get("ultima_interaccion")
    if not ultimo:
        return False

    try:
        ts = datetime.fromisoformat(ultimo)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        ahora = datetime.now(timezone.utc)
        diff_min = (ahora - ts).total_seconds() / 60
        # Continuar si la última interacción fue reciente (<2h)
        return diff_min <= SESSION_MAX_IDLE_MIN
    except Exception:
        return False


def sincronizar_obsidian(archivo_md: str):
    """Sincroniza la entrega en Obsidian vía git si el vault es un repo."""
    if not os.path.isdir(os.path.join(VAULT_DIR, ".git")):
        return

    try:
        subprocess.run(
            ["git", "-C", VAULT_DIR, "pull", "--rebase", "--autostash"],
            capture_output=True, timeout=15
        )
        subprocess.run(
            ["git", "-C", VAULT_DIR, "add", archivo_md],
            capture_output=True, timeout=10
        )
        subprocess.run(
            ["git", "-C", VAULT_DIR, "commit", "-m", f"Entrega Anti: {os.path.basename(archivo_md)}"],
            capture_output=True, timeout=10
        )
        subprocess.run(
            ["git", "-C", VAULT_DIR, "push"],
            capture_output=True, timeout=15
        )
        # Sincronización Tri-Capa obligatoria a Google Drive (TCL Tab A1 Plus)
        subprocess.run(
            ["python3", "/root/hermes-agent/sincronizar_vault_drive.py", archivo_md],
            capture_output=True, timeout=20
        )
    except Exception:
        pass


def guardar_entrega_completa(prompt: str, respuesta: str) -> str:
    """Guarda respuesta extensa en 05_Entregas_Hermes/."""
    os.makedirs(OBSIDIAN_ENTREGAS, exist_ok=True)
    ts_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    nombre_archivo = f"anti_entrega_{ts_str}.md"
    ruta_archivo = os.path.join(OBSIDIAN_ENTREGAS, nombre_archivo)

    with open(ruta_archivo, "w", encoding="utf-8") as f:
        f.write(f"# 🧑‍🍳 Entrega Técnica de Anti Engine\n\n")
        f.write(f"**Fecha:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**Solicitud:**\n> {prompt}\n\n")
        f.write(f"---\n\n## Resultado Completo:\n\n")
        f.write(respuesta)
        f.write("\n")

    sincronizar_obsidian(ruta_archivo)
    return nombre_archivo


def ejecutar_anti(
    prompt: str,
    continuar: bool = False,
    modo_plan: bool = False,
    modelo: Optional[str] = None,
    timeout_seg: int = DEFAULT_TIMEOUT_SEC
) -> str:
    """Ejecuta el binario agy en modo no interactivo con los flags apropiados."""

    if not os.path.exists(AGY_BIN):
        return f"❌ Error crítico: Binario {AGY_BIN} no encontrado en el VPS."

    prompt_limpio = limpiar_prompt(prompt)
    if not prompt_limpio:
        return "⚠️ Prompt vacío. Por favor indica qué tarea de ingeniería o análisis deseas ejecutar."

    # Armar comando
    cmd = [AGY_BIN, "-p", prompt_limpio]

    # Continuidad de conversación
    if debe_continuar(continuar):
        cmd.append("-c")

    # Modo de permisos
    if modo_plan:
        cmd.extend(["--mode", "plan"])
    else:
        cmd.append("--dangerously-skip-permissions")

    # Modelo (por defecto gemini-3.8-flash-medium para optimizar cuota y latencia)
    modelo_a_usar = modelo or DEFAULT_MODEL
    if modelo_a_usar:
        cmd.extend(["--model", modelo_a_usar])

    # Timeout de print mode
    cmd.extend(["--print-timeout", f"{timeout_seg}s"])

    t0 = time.perf_counter()
    try:
        proceso = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_seg + 15  # margen para shutdown
        )
        salida = proceso.stdout.strip()
        errores = proceso.stderr.strip()
        duracion = round(time.perf_counter() - t0, 1)

    except subprocess.TimeoutExpired:
        return f"⏱️ Anti Engine tardó más de {timeout_seg}s en responder. Se detuvo la tarea para evitar bloqueos."
    except Exception as e:
        return f"❌ Error ejecutando Anti Engine: {e}"

    # Si no hubo salida estándar pero sí error
    if not salida and errores:
        if "authentication required" in errores.lower():
            return "🔒 **Sesión expirada en Antigravity.** Por favor ejecuta `agy` en la terminal del VPS para refrescar."
        return f"⚠️ Error en ejecución de Anti:\n```\n{errores[:500]}\n```"

    # Actualizar estado de sesión
    estado = cargar_estado_sesion()
    estado["ultima_interaccion"] = datetime.now(timezone.utc).isoformat()
    estado["total_turnos"] = estado.get("total_turnos", 0) + 1
    guardar_estado_sesion(estado)

    # Manejo de longitud para Telegram
    if len(salida) > MAX_CHARS_TELEGRAM:
        nombre_guardado = guardar_entrega_completa(prompt_limpio, salida)
        encabezado = salida[:MAX_CHARS_TELEGRAM - 300]
        # Cortar en el último salto de línea limpio
        ultimo_nl = encabezado.rfind("\n")
        if ultimo_nl > 1000:
            encabezado = encabezado[:ultimo_nl]
        return (
            f"{encabezado}\n\n"
            f"...\n\n"
            f"📄 _[Reporte completo guardado en Obsidian: `05_Hermes/02_Entregas_e_Informes/{nombre_guardado}`]_"
        )

    return salida


def main():
    import argparse
    parser = argparse.ArgumentParser(description="🧑‍🍳 Anti Engine — Conector Hermes CLI")
    parser.add_argument("prompt", nargs="*", help="Texto de la solicitud de Jimmy")
    parser.add_argument("-c", "--continue-session", action="store_true", help="Forzar continuación de la conversación previa")
    parser.add_argument("--plan", action="store_true", help="Modo sólo plan / lectura (sin modificar código ni ejecutar cambios)")
    parser.add_argument("--model", default=None, help="Modelo específico a usar (ej: claude-sonnet-5-5-high, claude-opus-5-5-high)")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SEC, help="Timeout en segundos (default: 120)")
    parser.add_argument("--status", action="store_true", help="Ver estado de la sesión de Anti")

    args = parser.parse_args()

    if args.status:
        estado = cargar_estado_sesion()
        print("🧑‍🍳 **Estado de Anti Engine (agy)**")
        print(f"• Binario: {AGY_BIN} ({'OK' if os.path.exists(AGY_BIN) else 'NO ENCONTRADO'})")
        print(f"• Última interacción: {estado.get('ultima_interaccion', 'Ninguna')}")
        print(f"• Total de turnos: {estado.get('total_turnos', 0)}")
        return

    texto_prompt = " ".join(args.prompt).strip()
    if not texto_prompt:
        print("Uso: anti \"<solicitud o tarea técnica>\" [--continue] [--plan] [--model <modelo>]")
        sys.exit(1)

    resultado = ejecutar_anti(
        prompt=texto_prompt,
        continuar=args.continue_session,
        modo_plan=args.plan,
        modelo=args.model,
        timeout_seg=args.timeout
    )
    print(resultado)


if __name__ == "__main__":
    main()
