#!/usr/bin/env python3
"""
📊 Benchmark de 100 Mensajes Reales de Jimmy en Hermes
"""

import sys
import os
import sqlite3
import json
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, "/root/hermes-agent")
from despachador_atajos import despachar

def main():
    db_path = "/root/.hermes/state.db"
    if not os.path.exists(db_path):
        print(f"No existe {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT content 
        FROM messages 
        WHERE role = 'user' 
          AND content IS NOT NULL 
          AND length(trim(content)) > 4
          AND content NOT LIKE '[system%'
          AND content NOT LIKE '<tool%'
        ORDER BY id DESC 
        LIMIT 800;
    """)
    rows = cursor.fetchall()

    seen_lower = set()
    mensajes_100 = []

    for (text,) in rows:
        clean = text.strip()
        c_low = clean.lower()
        if c_low not in seen_lower and not clean.startswith("{") and len(clean) < 300:
            seen_lower.add(c_low)
            mensajes_100.append(clean)
        if len(mensajes_100) == 100:
            break

    print(f"Extrayendo {len(mensajes_100)} mensajes únicos. Procesando en paralelo con 5 hilos...")

    t0_total = time.perf_counter()

    def evaluar_uno(item):
        idx, msg = item
        t0 = time.perf_counter()
        try:
            res = despachar(msg)
            lat = (time.perf_counter() - t0) * 1000.0
            nivel = res.get("nivel", 1)
            status = res.get("status", "UNKNOWN")
            tokens = 0 if status == "COMPLETED_LOCAL" else "LLM"
            costo = res.get("costo_cop", 0.0)

            if nivel == 0:
                accion = "⚙️ LOCAL DIRECTO (0 Tokens)"
            elif nivel == 1:
                accion = "⚡ FORWARD FLASH (Chat/Rápido)"
            else:
                accion = "📚 FORWARD RAZONADOR (Profundo)"

            return {
                "id": idx,
                "mensaje": msg,
                "nivel": nivel,
                "status": status,
                "accion": accion,
                "tokens_llm": tokens,
                "costo_cop": costo,
                "latencia_ms": lat
            }
        except Exception as e:
            return {
                "id": idx,
                "mensaje": msg,
                "nivel": 1,
                "status": "ERROR",
                "accion": "⚡ FORWARD FLASH (Fallback)",
                "tokens_llm": "LLM",
                "costo_cop": 0.0,
                "latencia_ms": 0.0,
                "error": str(e)
            }

    with ThreadPoolExecutor(max_workers=5) as pool:
        resultados = list(pool.map(evaluar_uno, enumerate(mensajes_100, 1)))

    t_total_sec = time.perf_counter() - t0_total

    # Métricas
    n0 = sum(1 for r in resultados if r["nivel"] == 0)
    n1 = sum(1 for r in resultados if r["nivel"] == 1)
    n2 = sum(1 for r in resultados if r["nivel"] == 2)
    costo_total_cop = sum(r.get("costo_cop", 0.0) for r in resultados)
    latencias = [r["latencia_ms"] for r in resultados if r["latencia_ms"] > 0]
    lat_prom = sum(latencias) / len(latencias) if latencias else 0

    resumen = {
        "total_mensajes": len(resultados),
        "tiempo_ejecucion_segundos": round(t_total_sec, 2),
        "nivel_0_codigo_directo": n0,
        "nivel_1_economico_flash": n1,
        "nivel_2_razonador_profundo": n2,
        "pct_ahorro_cero_tokens": round((n0 / len(resultados)) * 100, 1),
        "costo_total_evaluacion_cop": round(costo_total_cop, 2),
        "latencia_promedio_ms": round(lat_prom, 1),
        "detalles": resultados
    }

    output_path = "/root/hermes-agent/benchmark_100_mensajes.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(resumen, f, indent=2, ensure_ascii=False)

    print(f"✅ Evaluación 100/100 completada en {t_total_sec:.2f}s!")
    print(f"📊 Distribución: Nivel 0 = {n0} ({n0}%) | Nivel 1 = {n1} ({n1}%) | Nivel 2 = {n2} ({n2}%)")
    print(f"💰 Costo total de las 100 decisiones Jev: ${costo_total_cop:.2f} COP (~${costo_total_cop/4150:.4f} USD)")
    print(f"⚡ Latencia promedio por mensaje: {lat_prom:.1f} ms")

if __name__ == "__main__":
    main()
