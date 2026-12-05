#!/usr/bin/env python3
"""
🧭 Enrutador de Complejidad y Modo Bot con TypeSafe Jev
Ubicación: /root/hermes-agent/jev_router.py (y local en ia/)
Arquitectura: Jimmy Opayome & Antigravity

Clasifica en ~200-300ms los mensajes entrantes de Jimmy en Telegram:
- Nivel 0 (Código directo / 0 tokens): H10, bitácoras, subir fotos, pendientes, inventario.
- Nivel 1 (Modelo económico / Flash): Redacción, resúmenes, charla general.
- Nivel 2 (Modelo de razonamiento profundo): ENRUTA, DATIC, OCIT, análisis contractual.
"""

import sys
import json
from typing import Dict, Any
from jev_client import decidir

QUESTIONS_ROUTER = {
    "nivel_ejecucion": {
        "type": "choice",
        "instructions": "¿A qué nivel de procesamiento debe enviarse esta solicitud de Jimmy?",
        "criteria": {
            "nivel_0_codigo": "Comandos directos de hardware (H10, castigo), subir fotos/evidencias, consultar inventario SQLite, ver pendientes, auditorías del sistema o scripts locales de verificación (auditoria_diaria, verificar_sistema).",
            "nivel_1_economico": "Redacción de correos o mensajes, resúmenes sencillos, reformulación de texto o conversación cotidiana casual.",
            "nivel_2_razonador": "Análisis legal o contractual profundo de expedientes y leyes (ENRUTA, DATIC, OCIT, Contraloría, decretos o pliegos jurídicos pesados)."
        }
    },
    "complejidad_cognitiva": {
        "type": "score",
        "instructions": "¿Cuál es el nivel de razonamiento intelectual requerido para resolver esta petición?",
        "criteria": [
            "0 = Tarea mecánica, determinista, automatizable con script o comando de sistema",
            "1 = Redacción o síntesis lingüística estándar (modelo rápido)",
            "2 = Análisis crítico multidimensional y razonamiento profundo"
        ]
    },
    "es_comando_fijo": {
        "type": "noul",
        "instructions": "¿Esta solicitud corresponde a un comando determinista conocido del sistema Hermes (H10, pendientes, tokens, evidencias)?"
    }
}


def enrutar_mensaje(mensaje: str) -> Dict[str, Any]:
    """
    Clasifica el mensaje entrante de Jimmy y asigna el motor óptimo.
    """
    state = f"Mensaje entrante de Jimmy en Telegram: '{mensaje.strip()}'"
    resultado = decidir(state, QUESTIONS_ROUTER, timeout_sec=5.0)

    if not resultado["success"]:
        # Fallback seguro: Nivel 1 (Flash) ante cualquier error de red
        return {
            "nivel": "nivel_1_economico",
            "confianza": 0.0,
            "complejidad": 1.0,
            "es_fijo_prob": 0.0,
            "destino": "⚡ NIVEL 1: Gemini Flash (Fallback por fallo de router)",
            "latency_ms": resultado["latency_ms"],
            "tokens_in": 0,
            "cost_cop": 0.0,
            "error": resultado["error"]
        }

    answers = resultado["answers"]
    nivel = answers.get("nivel_ejecucion", {}).get("choice", "nivel_1_economico")
    conf = answers.get("nivel_ejecucion", {}).get("confidence", 0.0)
    comp = answers.get("complejidad_cognitiva", {}).get("score", 1.0)
    es_fijo = answers.get("es_comando_fijo", {}).get("noul", 0.0)

    if nivel == "nivel_0_codigo":
        destino = "⚙️ NIVEL 0: Código Puro / Script local (0 Tokens LLM, 0 COP)"
    elif nivel == "nivel_1_economico":
        destino = "⚡ NIVEL 1: Gemini 2.5 Flash / Modelo Rápido (< 1s, micro-costo)"
    else:
        destino = "📚 NIVEL 2: NotebookLM CLI ($0 USD) / DeepSeek v4 Flash ($0.07/M)"

    return {
        "nivel": nivel,
        "confianza": conf,
        "complejidad": comp,
        "es_fijo_prob": es_fijo,
        "destino": destino,
        "latency_ms": resultado["latency_ms"],
        "tokens_in": resultado["tokens_in"],
        "cost_cop": resultado["cost_cop"],
        "error": None
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python3 jev_router.py \"<mensaje_de_jimmy>\"")
        sys.exit(1)

    msg = " ".join(sys.argv[1:])
    res = enrutar_mensaje(msg)
    print(json.dumps(res, indent=2, ensure_ascii=False))
