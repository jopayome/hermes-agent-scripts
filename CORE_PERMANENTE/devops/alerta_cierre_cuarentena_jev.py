#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Alerta de Cierre de Cuarentena: TypeSafe Jev 1.13 y Despachador Fast-Path N0
Programado para ejecutarse el Sábado 17 de Octubre de 2026 a las 8:00 AM (COT).
Envía una notificación ejecutiva a Jimmy en Telegram para recordarle la sesión
de evaluación conjunta y decisión de Alta Definitiva o Rollback en Antigravity.
Costo: 0 tokens de LLM.
"""

import subprocess
import datetime

def notificar_telegram(mensaje: str):
    try:
        hermes_bin = "/usr/local/lib/hermes-agent/venv/bin/hermes"
        subprocess.run([hermes_bin, "send", "--to", "telegram", mensaje], capture_output=True, text=True, timeout=20)
        print("Notificación de cierre de cuarentena enviada a Telegram.")
    except Exception as e:
        print(f"Error enviando a Telegram: {e}")

def main():
    hora_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    
    mensaje = (
        "🛡️ *ALERTA: CIERRE DE CUARENTENA JEV 1.13 Y FAST-PATH N0*\n"
        f"📅 _{hora_str} (Hora Colombia)_\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "¡Hola Jimmy! Hoy 17 de Octubre se ha cumplido la ventana de **21 días (3 semanas)** de cuarentena y observabilidad de TypeSafe Jev y el Despachador Nivel 0.\n\n"
        "📊 *Objetivo de Hoy:*\n"
        "Sesión conjunta de feedback y análisis de datos en **Antigravity (Mac mini M4)** para evaluar los 5 KPIs y tomar la decisión entre tú y Antigravity:\n"
        "• 🟢 **Alta Definitiva:** Si la confiabilidad, velocidad y costos fueron óptimos.\n"
        "• 🔴 **Rollback:** Si hubo fricciones, bloqueos o anomalías.\n\n"
        "📋 *Prompt para Antigravity (Copia y pega en la Mac):*\n"
        "```\n"
        "Antigravity, hoy 17 de Octubre finalizó la cuarentena de 21 días de Jev y Fast-Path N0. Lee la nota 05_Configuracion_Hermes/15, audita la telemetría en state.db (peticiones, atajos N0, bloqueos de seguridad y consumo de tokens) y analicemos juntos los 5 KPIs para decidir el Alta o el Rollback.\n"
        "```\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "La documentación completa y los comandos de reversión están listos en tu bóveda de Obsidian: [[15 Sistema de Enrutamiento Jev, Fast-Path N0 y Protocolo de Rollback]]."
    )
    
    print("Enviando recordatorio de cierre de cuarentena a Jimmy...")
    notificar_telegram(mensaje)

if __name__ == "__main__":
    main()
