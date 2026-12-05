#!/usr/bin/env python3
"""
GESTOR DE SALUD, BIOMETRÍA Y ESTILO DE VIDA - HERMES AGENT
Maneja la base de datos SQLite 'salud_lifestyle.db', ingesta de métricas de Apple Health / Xiaomi Band 8 Pro,
cálculo de scores de recuperación y sincronización con Obsidian.
"""

import sys
import os
import sqlite3
import json
from datetime import datetime, date

# Rutas estándar según AGENTS.md
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "salud_lifestyle.db")
VAULT_DIR = "/root/hermes-agent/obsidian_vault"
if not os.path.exists(VAULT_DIR):
    # Fallback si se ejecuta en Mac local
    VAULT_DIR = os.path.join(BASE_DIR, "vault")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Inicializa el esquema de base de datos de salud y biohacking."""
    conn = get_db()
    cursor = conn.cursor()
    
    # 1. Tabla de biometría diaria
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS biometria_diaria (
        fecha TEXT PRIMARY KEY,
        pasos INTEGER DEFAULT 0,
        distancia_km REAL DEFAULT 0.0,
        calorias_activas REAL DEFAULT 0.0,
        sueno_total_min INTEGER DEFAULT 0,
        sueno_profundo_min INTEGER DEFAULT 0,
        sueno_rem_min INTEGER DEFAULT 0,
        hr_reposo INTEGER DEFAULT 0,
        hr_promedio INTEGER DEFAULT 0,
        hr_max INTEGER DEFAULT 0,
        spo2_min INTEGER DEFAULT 0,
        spo2_prom INTEGER DEFAULT 0,
        tiempo_pantalla_min INTEGER DEFAULT 0,
        nivel_energia INTEGER DEFAULT 0,
        litros_agua REAL DEFAULT 0.0,
        ultimo_cafe_hora TEXT,
        observaciones TEXT,
        fuente TEXT DEFAULT 'xiaomi_band_8_pro',
        actualizado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # 2. Tabla de sesiones de entrenamiento deportivo y caminatas de campo
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS entrenamientos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT NOT NULL,
        hora_inicio TEXT,
        tipo_actividad TEXT NOT NULL,
        duracion_min INTEGER DEFAULT 0,
        distancia_km REAL DEFAULT 0.0,
        calorias REAL DEFAULT 0.0,
        hr_promedio INTEGER DEFAULT 0,
        hr_max INTEGER DEFAULT 0,
        ritmo_medio TEXT,
        elevacion_m REAL DEFAULT 0.0,
        ruta_gps_resumen TEXT,
        es_inspeccion_campo BOOLEAN DEFAULT 0,
        cruces_cercanos TEXT,
        creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # 3. Tabla de hábitos y biohacking
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS registro_habitos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT NOT NULL,
        tipo_habito TEXT NOT NULL,
        valor TEXT,
        hora TEXT,
        creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    conn.commit()
    conn.close()
    print(f"✅ Base de datos inicializada con éxito: {DB_PATH}")

def upsert_biometria(data):
    """Inserta o actualiza datos biométricos del día."""
    init_db()
    conn = get_db()
    cursor = conn.cursor()
    
    fecha = data.get("fecha", datetime.now().strftime("%Y-%m-%d"))
    
    # Extraer campos con valores por defecto
    pasos = data.get("pasos", 0)
    distancia = data.get("distancia_km", 0.0)
    calorias = data.get("calorias_activas", data.get("calorias", 0.0))
    sueno_min = data.get("sueno_total_min", data.get("sueno_min", 0))
    sueno_profundo = data.get("sueno_profundo_min", 0)
    sueno_rem = data.get("sueno_rem_min", 0)
    hr_reposo = data.get("hr_reposo", 0)
    hr_prom = data.get("hr_promedio", data.get("hr_prom", 0))
    hr_max = data.get("hr_max", 0)
    spo2_min = data.get("spo2_min", 0)
    spo2_prom = data.get("spo2_prom", data.get("spo2", 0))
    tiempo_pantalla = data.get("tiempo_pantalla_min", 0)
    energia = data.get("nivel_energia", 0)
    agua = data.get("litros_agua", 0.0)
    cafe = data.get("ultimo_cafe_hora", None)
    obs = data.get("observaciones", "")
    fuente = data.get("fuente", "xiaomi_band_8_pro")
    
    cursor.execute("""
    INSERT INTO biometria_diaria (
        fecha, pasos, distancia_km, calorias_activas, sueno_total_min,
        sueno_profundo_min, sueno_rem_min, hr_reposo, hr_promedio, hr_max,
        spo2_min, spo2_prom, tiempo_pantalla_min, nivel_energia, litros_agua,
        ultimo_cafe_hora, observaciones, fuente, actualizado_en
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    ON CONFLICT(fecha) DO UPDATE SET
        pasos = CASE WHEN excluded.pasos > 0 THEN excluded.pasos ELSE biometria_diaria.pasos END,
        distancia_km = CASE WHEN excluded.distancia_km > 0 THEN excluded.distancia_km ELSE biometria_diaria.distancia_km END,
        calorias_activas = CASE WHEN excluded.calorias_activas > 0 THEN excluded.calorias_activas ELSE biometria_diaria.calorias_activas END,
        sueno_total_min = CASE WHEN excluded.sueno_total_min > 0 THEN excluded.sueno_total_min ELSE biometria_diaria.sueno_total_min END,
        sueno_profundo_min = CASE WHEN excluded.sueno_profundo_min > 0 THEN excluded.sueno_profundo_min ELSE biometria_diaria.sueno_profundo_min END,
        sueno_rem_min = CASE WHEN excluded.sueno_rem_min > 0 THEN excluded.sueno_rem_min ELSE biometria_diaria.sueno_rem_min END,
        hr_reposo = CASE WHEN excluded.hr_reposo > 0 THEN excluded.hr_reposo ELSE biometria_diaria.hr_reposo END,
        hr_promedio = CASE WHEN excluded.hr_promedio > 0 THEN excluded.hr_promedio ELSE biometria_diaria.hr_promedio END,
        hr_max = CASE WHEN excluded.hr_max > 0 THEN excluded.hr_max ELSE biometria_diaria.hr_max END,
        spo2_prom = CASE WHEN excluded.spo2_prom > 0 THEN excluded.spo2_prom ELSE biometria_diaria.spo2_prom END,
        tiempo_pantalla_min = CASE WHEN excluded.tiempo_pantalla_min > 0 THEN excluded.tiempo_pantalla_min ELSE biometria_diaria.tiempo_pantalla_min END,
        nivel_energia = CASE WHEN excluded.nivel_energia > 0 THEN excluded.nivel_energia ELSE biometria_diaria.nivel_energia END,
        litros_agua = CASE WHEN excluded.litros_agua > 0 THEN excluded.litros_agua ELSE biometria_diaria.litros_agua END,
        ultimo_cafe_hora = COALESCE(excluded.ultimo_cafe_hora, biometria_diaria.ultimo_cafe_hora),
        observaciones = COALESCE(excluded.observaciones, biometria_diaria.observaciones),
        actualizado_en = CURRENT_TIMESTAMP
    """, (
        fecha, pasos, distancia, calorias, sueno_min, sueno_profundo, sueno_rem,
        hr_reposo, hr_prom, hr_max, spo2_min, spo2_prom, tiempo_pantalla,
        energia, agua, cafe, obs, fuente
    ))
    
    conn.commit()
    conn.close()
    
    # Generar feedback ejecutivo
    return generar_feedback_matutino(fecha)

def generar_feedback_matutino(fecha):
    """Genera un análisis sintético del estado biológico de Jimmy."""
    conn = get_db()
    row = conn.execute("SELECT * FROM biometria_diaria WHERE fecha = ?", (fecha,)).fetchone()
    conn.close()
    
    if not row:
        return f"No hay datos registrados para {fecha}."
    
    horas_sueno = row["sueno_total_min"] // 60
    min_sueno = row["sueno_total_min"] % 60
    pasos = row["pasos"]
    hr_rep = row["hr_reposo"]
    spo2 = row["spo2_prom"]
    
    diag_sueno = "Óptimo 🟢" if row["sueno_total_min"] >= 420 else ("Aceptable 🟡" if row["sueno_total_min"] >= 360 else "Deuda de Sueño 🔴")
    diag_hr = f"{hr_rep} bpm (Recuperación Excelente)" if hr_rep > 0 and hr_rep <= 60 else (f"{hr_rep} bpm (Normal)" if hr_rep > 0 else "Sin dato")
    
    resumen = (
        f"🩺 **Reporte Biométrico de Hermes - {fecha}**\n\n"
        f"🛌 **Sueño:** {horas_sueno}h {min_sueno}m ({diag_sueno})\n"
        f"❤️ **Frecuencia en Reposo:** {diag_hr}\n"
        f"🫁 **SpO2 Promedio:** {spo2}% {'✅' if spo2 >= 95 else '⚠️'}\n"
        f"👟 **Actividad:** {pasos:,} pasos ({row['calorias_activas']} kcal activas)\n"
    )
    
    if row["tiempo_pantalla_min"] > 0:
        h_pant = row["tiempo_pantalla_min"] // 60
        m_pant = row["tiempo_pantalla_min"] % 60
        resumen += f"📱 **Tiempo en Pantalla:** {h_pant}h {m_pant}m\n"
        
    return resumen

def sincronizar_obsidian(fecha=None):
    """Inyecta el bloque de salud en la nota diaria correspondiente del vault de Obsidian."""
    if not fecha:
        fecha = datetime.now().strftime("%Y-%m-%d")
        
    conn = get_db()
    row = conn.execute("SELECT * FROM biometria_diaria WHERE fecha = ?", (fecha,)).fetchone()
    conn.close()
    
    if not row:
        print(f"No hay registros de salud para {fecha}")
        return
        
    diario_dir = os.path.join(VAULT_DIR, "01_Diario")
    os.makedirs(diario_dir, exist_ok=True)
    archivo_diario = os.path.join(diario_dir, f"{fecha}.md")
    
    bloque = (
        f"\n### 🩺 Biometría y Rendimiento (Xiaomi Band 8 Pro)\n"
        f"- **Sueño:** {row['sueno_total_min'] // 60}h {row['sueno_total_min'] % 60}m | **SpO2:** {row['spo2_prom']}%\n"
        f"- **Recuperación Cardíaca:** {row['hr_reposo']} bpm (Reposo)\n"
        f"- **Pasos:** {row['pasos']:,} | **Gasto Activo:** {row['calorias_activas']} kcal\n"
    )
    if row['tiempo_pantalla_min'] > 0:
        bloque += f"- **Pantalla iPhone:** {row['tiempo_pantalla_min'] // 60}h {row['tiempo_pantalla_min'] % 60}m\n"
    if row['nivel_energia'] > 0:
        bloque += f"- **Score Energía Subjetiva:** {row['nivel_energia']}/10\n"
    bloque += "\n---\n"
    
    with open(archivo_diario, "a", encoding="utf-8") as f:
        f.write(bloque)
        
    print(f"✅ Sección de biometría sincronizada en Obsidian: {archivo_diario}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Comandos disponibles:")
        print("  init                                      - Inicializa la base de datos")
        print("  sync-json '<JSON>'                        - Ingesta biometría desde atajo de iOS")
        print("  obsidian [YYYY-MM-DD]                     - Sincroniza al diario de Obsidian")
        print("  test                                      - Prueba con datos simulados")
        sys.exit(1)
        
    cmd = sys.argv[1]
    
    if cmd == "init":
        init_db()
    elif cmd == "sync-json":
        if len(sys.argv) < 3:
            print("Error: Proporciona la cadena JSON")
            sys.exit(1)
        payload = json.loads(sys.argv[2])
        resultado = upsert_biometria(payload)
        print(resultado)
        sincronizar_obsidian(payload.get("fecha"))
    elif cmd == "obsidian":
        f = sys.argv[2] if len(sys.argv) > 2 else None
        sincronizar_obsidian(f)
    elif cmd == "test":
        init_db()
        test_data = {
            "fecha": datetime.now().strftime("%Y-%m-%d"),
            "pasos": 2316,
            "distancia_km": 1.62,
            "calorias_activas": 377.0,
            "sueno_total_min": 357, # 5h 57m
            "hr_reposo": 58,
            "hr_promedio": 76,
            "spo2_prom": 97,
            "tiempo_pantalla_min": 195,
            "nivel_energia": 8
        }
        res = upsert_biometria(test_data)
        print("\n--- Resultado de Prueba ---")
        print(res)
        sincronizar_obsidian(test_data["fecha"])
