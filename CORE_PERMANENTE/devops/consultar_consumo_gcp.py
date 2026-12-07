#!/usr/bin/env python3
"""
Monitor Ejecutivo de Consumo de Créditos y Tokens para Hermes Agent & Clúster GCP
Calcula dinámicamente el ciclo de facturación (día 12 de cada mes),
audita las llamadas a Gemini API en tiempo real y supervisa los otros proyectos
vinculados a la misma cuenta de facturación para evitar descalces.
"""
import sys
import subprocess
import json
import urllib.request
from datetime import datetime, timezone

# Configuración de la Cuenta de Facturación y Proyectos
BILLING_ACCOUNT_ID = "01F38C-B1A904-FB24B7"
CREDITO_MENSUAL_COP = 31450.00  # $10 USD oficiales
CREDITO_MENSUAL_USD = 10.00
TRM_COP_USD = CREDITO_MENSUAL_COP / CREDITO_MENSUAL_USD  # ~3,145 COP/USD
DIA_CORTE = 12

# Proyectos que comparten este mismo crédito de $10 USD
PROYECTOS_VINCULADOS = [
    ("asesor-opa-488100", "Asesor OPA / Stevia / Hermes (Principal)"),
    ("gen-lang-client-0844139265", "Dash Control"),
    ("claude-code-jopayome", "Claude Code Project"),
    ("movilidad-488600", "Movilidad"),
    ("gen-lang-client-0369117153", "Scraper Movilidad")
]

HERMES_KEYS = {
    "4377e23c-ee75-426b-8f75-a4d1bab7d1a7": "hermes (Principal)",
    "23771210-e3e6-4789-8e4e-7ff544c70b87": "HERMES_KEY (Respaldo)"
}

def calcular_ciclo_facturacion():
    now = datetime.now(timezone.utc)
    if now.day >= DIA_CORTE:
        inicio = datetime(now.year, now.month, DIA_CORTE, 0, 0, 0, tzinfo=timezone.utc)
        sig_mes = 1 if now.month == 12 else now.month + 1
        sig_año = now.year + 1 if now.month == 12 else now.year
        fin = datetime(sig_año, sig_mes, DIA_CORTE, 0, 0, 0, tzinfo=timezone.utc)
    else:
        ant_mes = 12 if now.month == 1 else now.month - 1
        ant_año = now.year - 1 if now.month == 1 else now.year
        inicio = datetime(ant_año, ant_mes, DIA_CORTE, 0, 0, 0, tzinfo=timezone.utc)
        fin = datetime(now.year, now.month, DIA_CORTE, 0, 0, 0, tzinfo=timezone.utc)

    dias_totales = (fin - inicio).days
    dias_transcurridos = max(1, (now - inicio).days)
    dias_restantes = max(0, (fin - now).days)
    return inicio, fin, dias_totales, dias_transcurridos, dias_restantes

def obtener_token_gcloud():
    try:
        return subprocess.check_output("gcloud auth print-access-token", shell=True, timeout=15).decode().strip()
    except Exception as e:
        print(f"Error obteniendo token gcloud: {e}")
        return None

def consultar_metricas_completas():
    inicio, fin, dias_totales, dias_transcurridos, dias_restantes = calcular_ciclo_facturacion()
    token = obtener_token_gcloud()
    if not token:
        return None

    start_iso = inicio.strftime("%Y-%m-%dT%H:%M:%SZ")
    end_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. Auditoría detallada de Hermes en asesor-opa-488100
    url_hermes = (
        f"https://monitoring.googleapis.com/v3/projects/asesor-opa-488100/timeSeries?"
        f"filter=metric.type%3D%22serviceruntime.googleapis.com%2Fapi%2Frequest_count%22"
        f"+AND+resource.labels.service%3D%22generativelanguage.googleapis.com%22"
        f"&interval.startTime={start_iso}&interval.endTime={end_iso}"
    )

    req_hermes = urllib.request.Request(url_hermes, headers={"Authorization": f"Bearer {token}"})
    daily_hermes = {}
    totales_key_hermes = {}
    try:
        with urllib.request.urlopen(req_hermes, timeout=15) as resp:
            data = json.loads(resp.read().decode())
            for s in data.get("timeSeries", []):
                cred = s["resource"]["labels"].get("credential_id", "").replace("apikey:", "")
                nombre_key = HERMES_KEYS.get(cred, None)
                if not nombre_key:
                    continue
                for p in s.get("points", []):
                    val = int(p["value"]["int64Value"])
                    d = p["interval"]["startTime"][:10]
                    daily_hermes[d] = daily_hermes.get(d, 0) + val
                    totales_key_hermes[nombre_key] = totales_key_hermes.get(nombre_key, 0) + val
    except Exception as e:
        print(f"Error consultando métricas de Hermes: {e}")

    total_peticiones_hermes = sum(daily_hermes.values())

    # 2. Auditoría multi-proyecto para detectar consumos satélites
    otros_proyectos_resumen = []
    total_otros_reqs = 0

    for pid, alias in PROYECTOS_VINCULADOS:
        if pid == "asesor-opa-488100":
            # Para asesor-opa revisamos otros servicios (Cloud Run, BigQuery, etc.)
            url_otros = (
                f"https://monitoring.googleapis.com/v3/projects/{pid}/timeSeries?"
                f"filter=metric.type%3D%22serviceruntime.googleapis.com%2Fapi%2Frequest_count%22"
                f"+AND+resource.labels.service!%3D%22generativelanguage.googleapis.com%22"
                f"&interval.startTime={start_iso}&interval.endTime={end_iso}"
            )
        else:
            url_otros = (
                f"https://monitoring.googleapis.com/v3/projects/{pid}/timeSeries?"
                f"filter=metric.type%3D%22serviceruntime.googleapis.com%2Fapi%2Frequest_count%22"
                f"&interval.startTime={start_iso}&interval.endTime={end_iso}"
            )

        req_p = urllib.request.Request(url_otros, headers={"Authorization": f"Bearer {token}"})
        try:
            with urllib.request.urlopen(req_p, timeout=15) as resp:
                data_p = json.loads(resp.read().decode())
                by_svc = {}
                for s in data_p.get("timeSeries", []):
                    svc = s["resource"]["labels"].get("service", "otros").replace(".googleapis.com", "")
                    pts = sum(int(p["value"]["int64Value"]) for p in s.get("points", []))
                    by_svc[svc] = by_svc.get(svc, 0) + pts
                subtotal = sum(by_svc.values())
                if subtotal > 0:
                    total_otros_reqs += subtotal
                    otros_proyectos_resumen.append({
                        "proyecto_id": pid,
                        "alias": alias,
                        "total_reqs": subtotal,
                        "servicios": by_svc
                    })
        except Exception:
            pass

    # Calibración de Costos
    COSTO_POR_PETICION_COP = 3.7928
    consumo_hermes_cop = total_peticiones_hermes * COSTO_POR_PETICION_COP
    # Otros servicios: costo marginal mínimo (~$1 - $5 COP si aplica)
    consumo_otros_cop = total_otros_reqs * 1.50
    consumo_total_cop = consumo_hermes_cop + consumo_otros_cop
    consumo_total_usd = consumo_total_cop / TRM_COP_USD

    saldo_restante_cop = max(0.0, CREDITO_MENSUAL_COP - consumo_total_cop)
    saldo_restante_usd = saldo_restante_cop / TRM_COP_USD
    pct_consumido = (consumo_total_cop / CREDITO_MENSUAL_COP) * 100
    pct_restante = 100.0 - pct_consumido

    # Proyección
    ritmo_diario_cop = consumo_total_cop / dias_transcurridos
    ritmo_diario_reqs = total_peticiones_hermes / dias_transcurridos
    proyeccion_final_cop = consumo_total_cop + (ritmo_diario_cop * dias_restantes)
    proyeccion_pct = (proyeccion_final_cop / CREDITO_MENSUAL_COP) * 100

    if proyeccion_pct <= 65:
        semaforo = "🟢 HOLGADO"
        recomendacion = "NO se requiere compra de tokens ni prepago. El crédito cubre holgadamente la operación."
    elif proyeccion_pct <= 85:
        semaforo = "🟡 MONITOREO"
        recomendacion = "Consumo moderado. El crédito cubrirá el ciclo justo. Monitorear hacia fin de mes."
    else:
        semaforo = "🔴 ALERTA DE COMPRA"
        recomendacion = "Riesgo de agotamiento antes del 12. Se recomienda inyectar $5 - $10 USD de prepago."

    return {
        "inicio_ciclo": inicio.strftime("%Y-%m-%d"),
        "fin_ciclo": fin.strftime("%Y-%m-%d"),
        "dias_totales": dias_totales,
        "dias_transcurridos": dias_transcurridos,
        "dias_restantes": dias_restantes,
        "hermes_peticiones": total_peticiones_hermes,
        "hermes_keys": totales_key_hermes,
        "consumo_hermes_cop": consumo_hermes_cop,
        "otros_proyectos": otros_proyectos_resumen,
        "total_otros_reqs": total_otros_reqs,
        "consumo_otros_cop": consumo_otros_cop,
        "consumo_total_cop": consumo_total_cop,
        "consumo_total_usd": consumo_total_usd,
        "saldo_cop": saldo_restante_cop,
        "saldo_usd": saldo_restante_usd,
        "pct_consumido": pct_consumido,
        "pct_restante": pct_restante,
        "ritmo_diario_reqs": ritmo_diario_reqs,
        "ritmo_diario_cop": ritmo_diario_cop,
        "proyeccion_final_cop": proyeccion_final_cop,
        "proyeccion_pct": proyeccion_pct,
        "semaforo": semaforo,
        "recomendacion": recomendacion,
        "daily_hermes": daily_hermes
    }

def imprimir_reporte(datos):
    print("=" * 70)
    print(" 💳 TABLERO INTEGRAL DE FACTURACIÓN Y TOKENS - CLÚSTER GOOGLE CLOUD")
    print(f" Cuenta de Facturación: {BILLING_ACCOUNT_ID} | Corte: Día {DIA_CORTE} de cada mes")
    print("=" * 70)
    print(f" 📅 Ciclo Activo:       {datos['inicio_ciclo']}  ➔  {datos['fin_ciclo']}")
    print(f" ⏳ Progreso del Ciclo: Día {datos['dias_transcurridos']} de {datos['dias_totales']} ({datos['dias_restantes']} días restantes para renovación)")
    print("-" * 70)
    print(f" 💰 Crédito Mensual:    ${CREDITO_MENSUAL_COP:,.2f} COP  (${CREDITO_MENSUAL_USD:.2f} USD)")
    print(f" 📉 Consumo Total Clúster: ${datos['consumo_total_cop']:,.2f} COP  (${datos['consumo_total_usd']:.2f} USD)  ➔  [{datos['pct_consumido']:.1f}% USADO]")
    print(f" 🟢 Saldo Disponible:   ${datos['saldo_cop']:,.2f} COP  (${datos['saldo_usd']:.2f} USD)  ➔  [{datos['pct_restante']:.1f}% LIBRE]")
    print("-" * 70)
    print(f" 🤖 1. TRÁFICO HERMES AGENT (Gemini API):")
    print(f"    • Peticiones procesadas: {datos['hermes_peticiones']:,} llamadas")
    for k, v in datos['hermes_keys'].items():
        print(f"      - {k}: {v:,} reqs")
    print(f"    • Costo imputable:       ${datos['consumo_hermes_cop']:,.2f} COP")
    print(f"    • Ritmo promedio:        {datos['ritmo_diario_reqs']:.1f} llamadas/día  (~${datos['ritmo_diario_cop']:,.2f} COP/día)")
    print("-" * 70)
    print(f" 🌐 2. CONSUMO CONDENSADO DE OTROS PROYECTOS / SERVICIOS:")
    if datos['otros_proyectos']:
        for p in datos['otros_proyectos']:
            svcs_str = ", ".join(f"{k}: {v}" for k, v in p['servicios'].items())
            print(f"    • [{p['alias']}]: {p['total_reqs']} reqs ({svcs_str})")
        print(f"    • Costo marginal otros:  ${datos['consumo_otros_cop']:,.2f} COP (Totalmente cubierto)")
    else:
        print("    • Ningún otro proyecto ha generado tráfico en este ciclo (0 consumo externo).")
    print("-" * 70)
    print(f" 🔮 Proyección al Día {DIA_CORTE}:")
    print(f"    Gasto estimado a fin de ciclo: ${datos['proyeccion_final_cop']:,.2f} COP  ({datos['proyeccion_pct']:.1f}% del crédito)")
    print(f" 🚦 Semáforo de Compra:  {datos['semaforo']}")
    print(f" 💡 Recomendación:       {datos['recomendacion']}")
    print("-" * 70)
    print(" 📈 Actividad Diaria de Hermes en este Ciclo:")
    for d in sorted(datos['daily_hermes'].keys()):
        barra = "█" * min(25, (datos['daily_hermes'][d] // 5) or 1)
        print(f"    {d}: {datos['daily_hermes'][d]:3d} reqs {barra}")
    print("=" * 70)

def main():
    datos = consultar_metricas_completas()
    if not datos:
        return
    if "--json" in sys.argv:
        print(json.dumps(datos, indent=2, ensure_ascii=False))
    else:
        imprimir_reporte(datos)

if __name__ == '__main__':
    main()
