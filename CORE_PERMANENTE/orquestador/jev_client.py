#!/usr/bin/env python3
"""
🛡️ Cliente Ligero TypeSafe Jev (Sistema 1) para Hermes
Ubicación: /root/hermes-agent/jev_client.py (y local en ia/)
Arquitectura: Jimmy Opayome & Antigravity

Características:
- Cero dependencias externas (solo urllib.request, json, time, os, sys).
- Timeout estricto de 5 segundos con captura segura de excepciones.
- Auto-detección de clave OpenRouter desde entorno o /root/.hermes/config.yaml.
- Soporte de fallback automático a TheJevAI nativo.
"""

import os
import sys
import json
import time
import urllib.request
import urllib.error
from typing import Dict, Any, Optional

OPENROUTER_ENDPOINT = "https://openrouter.ai/api/alpha/decisions"
JEV_NATIVE_ENDPOINT = "https://thejevai.com/v1/systemone"

INPUT_TOKEN_PRICE_PER_M = 0.042  # Tarifa USD por 1M tokens
COP_EXCHANGE_RATE = 4150.0


def resolver_openrouter_key() -> str:
    """Obtiene la clave de OpenRouter desde el entorno o config.yaml de Hermes."""
    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if key:
        return key

    rutas_config = [
        "/root/.hermes/config.yaml",
        os.path.expanduser("~/.hermes/config.yaml"),
    ]
    for ruta in rutas_config:
        if os.path.exists(ruta):
            try:
                with open(ruta, "r", encoding="utf-8") as f:
                    for line in f:
                        if "api_key:" in line and "sk-or-" in line:
                            return line.split("api_key:")[1].strip()
            except Exception:
                pass
    return ""


def decidir(
    state: Any,
    questions: Dict[str, Any],
    timeout_sec: float = 5.0,
    prefer_native: bool = False
) -> Dict[str, Any]:
    """
    Ejecuta una consulta de decisión tipada a TypeSafe Jev.
    Retorna un diccionario estructurado normalizado:
    {
        "success": bool,
        "answers": dict,
        "latency_ms": float,
        "tokens_in": int,
        "cost_usd": float,
        "cost_cop": float,
        "provider": str,
        "model": str,
        "error": Optional[str]
    }
    """
    or_key = resolver_openrouter_key()
    jev_key = os.getenv("JEV_API_KEY", "").strip()

    intentos = []
    if prefer_native and jev_key:
        intentos.append(("thejevai", JEV_NATIVE_ENDPOINT, "jev-latest", jev_key))
    if or_key:
        intentos.append(("openrouter", OPENROUTER_ENDPOINT, "typesafe/jev-1.13", or_key))
    if not prefer_native and jev_key:
        intentos.append(("thejevai", JEV_NATIVE_ENDPOINT, "jev-latest", jev_key))

    if not intentos:
        return {
            "success": False,
            "answers": {},
            "latency_ms": 0.0,
            "tokens_in": 0,
            "cost_usd": 0.0,
            "cost_cop": 0.0,
            "provider": "none",
            "model": "none",
            "error": "No se encontró OPENROUTER_API_KEY (ni en entorno ni en config.yaml) ni JEV_API_KEY."
        }

    ultimo_error = None
    for provider, endpoint, model, api_key in intentos:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://hermes-agent.local",
            "X-Title": "Hermes TypeSafe Jev Client"
        }
        payload = {
            "model": model,
            "state": state,
            "questions": questions
        }
        req_data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(endpoint, data=req_data, headers=headers, method="POST")

        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                raw_resp = resp.read().decode("utf-8")
                lat_ms = (time.perf_counter() - t0) * 1000.0
                data = json.loads(raw_resp)

            usage = data.get("usage", {})
            tokens_in = usage.get("input_tokens", 0)
            cost_usd = (tokens_in / 1_000_000.0) * INPUT_TOKEN_PRICE_PER_M
            cost_cop = cost_usd * COP_EXCHANGE_RATE

            return {
                "success": True,
                "answers": data.get("answers", {}),
                "latency_ms": lat_ms,
                "tokens_in": tokens_in,
                "cost_usd": cost_usd,
                "cost_cop": cost_cop,
                "provider": provider,
                "model": model,
                "error": None
            }
        except urllib.error.HTTPError as e:
            err_body = ""
            try:
                err_body = e.read().decode("utf-8")
            except Exception:
                pass
            ultimo_error = f"HTTP {e.code} desde {provider}: {err_body or e.reason}"
        except Exception as e:
            ultimo_error = f"Fallo de conexión ({provider}): {str(e)}"

    return {
        "success": False,
        "answers": {},
        "latency_ms": 0.0,
        "tokens_in": 0,
        "cost_usd": 0.0,
        "cost_cop": 0.0,
        "provider": "failed",
        "model": "none",
        "error": ultimo_error
    }
