#!/usr/bin/env python3
"""
🛡️ Guardian de Correo con TypeSafe Jev (System-1 Decision Layer)
Ecosistema: Jimmy Opayome & Hermes Agent

Objetivo:
  Depurar el ruido de Gmail (boletines, suscripciones, promociones)
  moviéndolos de forma segura a la carpeta '00_Jev_Para_Revisar'.

REGLAS DE SEGURIDAD ABSOLUTA:
  1. CERO BORRADO: Prohibido usar trash o delete. Los correos se preservan intactos.
  2. LISTA BLANCA SAGRADA: Correos de Cali, supervisores, bancos y salud NUNCA se mueven.
  3. MODO DRY-RUN: Por defecto solo escanea y reporta sin mover nada, a menos que se use --apply.
"""

import os
import sys
import json
import time
import urllib.request
import urllib.error
from typing import Dict, Any, List, Tuple

# Cargar utilidades de Google Workspace de Hermes si se ejecuta en VPS
VPS_GWS_PATH = "/root/.hermes/skills/productivity/google-workspace/scripts"
if os.path.exists(VPS_GWS_PATH) and VPS_GWS_PATH not in sys.path:
    sys.path.append(VPS_GWS_PATH)

# ==============================================================================
# 🔑 CREDENCIALES Y ENDPOINTS
# ==============================================================================
OPENROUTER_KEY = os.getenv("OPENROUTER_API_KEY", "")
if not OPENROUTER_KEY and os.path.exists("/root/.hermes/config.yaml"):
    try:
        with open("/root/.hermes/config.yaml", "r", encoding="utf-8") as f:
            for line in f:
                if "api_key:" in line and "sk-or-" in line:
                    OPENROUTER_KEY = line.split("api_key:")[1].strip()
                    break
    except Exception:
        pass

OPENROUTER_ENDPOINT = "https://openrouter.ai/api/alpha/decisions"
NOMBRE_ETIQUETA_CUARENTENA = "00_Jev_Para_Revisar"
INPUT_TOKEN_PRICE_PER_M = 0.042
COP_EXCHANGE_RATE = 4150.0

# ==============================================================================
# 🛡️ LISTA BLANCA SAGRADA (NUNCA SE TOCAN NI ARCHIVAN)
# ==============================================================================
DOMINIOS_PROTEGIDOS = [
    "@cali.gov.co",
    "@alcaldiadecali.gov.co",
    "@bancolombia.com.co",
    "@nu.com.co",
    "@sura.com.co",
    "@segurosmundial.com.co",
    "@emcali.com.co",
    "@gdo.com.co",
]

PALABRAS_CLAVE_PROTEGIDAS = [
    "racines",
    "gustavo",
    "orfeo",
    "personeria",
    "contraloria",
    "fiscalia",
    "notificaciones judiciales",
    "pila",
    "factura de servicios",
    "acuerdo de pago",
    "ssi",
    "movilidad cali",
    "contrato",
]

# ==============================================================================
# 🧠 ESQUEMA DE PREGUNTAS DE TYPESAFE JEV
# ==============================================================================
QUESTIONS_CORREO = {
    "categoria": {
        "type": "choice",
        "instructions": "¿A qué categoría corresponde este correo electrónico?",
        "criteria": {
            "contractual_urgente": "Comunicaciones de Movilidad Cali, supervisores, requerimientos oficiales o contractuales.",
            "infraestructura_alerta": "Alertas de servidores, Contabo, GitHub, caídas de VPS o servicios cloud.",
            "notificacion_banco": "Extractos, transferencias, pagos o alertas de bancos/PILA.",
            "boletin_newsletter": "Artículos, resúmenes semanales, foros, LinkedIn feeds, suscripciones de lectura.",
            "spam_promocion": "Promociones comerciales, tiendas, pasajes aéreos, descuentos o publicidad.",
            "personal_contacto": "Correos personales directos de amigos, conocidos o familia."
        }
    },
    "nivel_urgencia": {
        "type": "score",
        "instructions": "¿Cuál es el nivel de urgencia operacional de este correo?",
        "criteria": [
            "0 = Informativo o ruido prescindible (se puede revisar luego o archivar)",
            "1 = Moderado (requiere lectura durante la jornada)",
            "2 = Crítico e inmediato (requiere atención y acción prioritaria)"
        ]
    },
    "requiere_accion": {
        "type": "noul",
        "instructions": "¿Este correo requiere que Jimmy realice una acción, responda o gestione algo con urgencia?"
    }
}


def es_lista_blanca(remitente: str, asunto: str) -> Tuple[bool, str]:
    """Verifica si el correo pertenece a la lista blanca sagrada."""
    rem_lower = remitente.lower()
    asu_lower = asunto.lower()

    for dom in DOMINIOS_PROTEGIDOS:
        if dom in rem_lower:
            return True, f"Dominio protegido: {dom}"

    for kw in PALABRAS_CLAVE_PROTEGIDAS:
        if kw in rem_lower or kw in asu_lower:
            return True, f"Palabra clave protegida: '{kw}'"

    return False, ""


def invocar_jev(remitente: str, asunto: str, snippet: str) -> Dict[str, Any]:
    """Consulta TypeSafe Jev 1.13 en OpenRouter Decisions API."""
    if not OPENROUTER_KEY:
        raise ValueError("OPENROUTER_API_KEY no encontrada.")

    state_text = f"De: {remitente}\nAsunto: {asunto}\nContenido:\n{snippet}"

    payload = {
        "model": "typesafe/jev-1.13",
        "state": state_text,
        "questions": QUESTIONS_CORREO
    }

    req_body = json.dumps(payload).encode("utf-8")
    headers = {
        "Authorization": f"Bearer {OPENROUTER_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://hermes-agent.local",
        "X-Title": "Hermes Guardian Correo"
    }

    req = urllib.request.Request(OPENROUTER_ENDPOINT, data=req_body, headers=headers, method="POST")
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    lat_ms = (time.perf_counter() - t0) * 1000.0

    answers = data.get("answers", {})
    return {
        "categoria": answers.get("categoria", {}).get("choice", "desconocido"),
        "categoria_conf": answers.get("categoria", {}).get("confidence", 0.0),
        "urgencia_score": answers.get("nivel_urgencia", {}).get("score", 0.0),
        "requiere_accion": answers.get("requiere_accion", {}).get("noul", 0.0),
        "latencia_ms": lat_ms,
        "tokens": data.get("usage", {}).get("input_tokens", 0)
    }


def procesar_bandeja(limite: int = 500, aplicar_cambios: bool = False, solo_no_leidos: bool = True):
    print("=" * 78)
    print("🛡️ GUARDIÁN DE CORREO HERMES (POWERED BY TYPESAFE JEV 1.13)")
    print("=" * 78)
    print(f"⚙️ Modo de ejecución: {'🟢 APLICAR (Mover a Cuarentena)' if aplicar_cambios else '🟡 DRY-RUN (Solo Simulación)'}")
    print(f"🎯 Alcance: {'Solo No Leídos (is:unread in:inbox)' if solo_no_leidos else 'Toda la Bandeja de Entrada (in:inbox)'}")
    print(f"📁 Carpeta de destino seguro: '{NOMBRE_ETIQUETA_CUARENTENA}'")
    print("-" * 78)

    # 1. Conectar con Gmail API
    try:
        from google_api import build_service
        service = build_service("gmail", "v1")
    except Exception as e:
        print(f"❌ Error conectando con Gmail API: {e}")
        return

    # 2. Obtener ID de la etiqueta de cuarentena
    labels_resp = service.users().labels().list(userId="me").execute()
    labels_map = {l["name"]: l["id"] for l in labels_resp.get("labels", [])}
    cuarentena_label_id = labels_map.get(NOMBRE_ETIQUETA_CUARENTENA)

    if not cuarentena_label_id:
        print(f"⚠️ Creando etiqueta '{NOMBRE_ETIQUETA_CUARENTENA}'...")
        body = {"name": NOMBRE_ETIQUETA_CUARENTENA, "labelListVisibility": "labelShow", "messageListVisibility": "show"}
        created = service.users().labels().create(userId="me", body=body).execute()
        cuarentena_label_id = created["id"]
        print(f"✅ Etiqueta creada con ID: {cuarentena_label_id}")

    # 3. Recopilar mensajes de INBOX con paginación
    query = "is:unread in:inbox" if solo_no_leidos else "in:inbox"
    print(f"\n🔍 Buscando correos con query: '{query}' (límite: {limite})...")

    mensajes = []
    page_token = None
    while len(mensajes) < limite:
        batch_size = min(100, limite - len(mensajes))
        res = service.users().messages().list(userId="me", q=query, maxResults=batch_size, pageToken=page_token).execute()
        encontrados = res.get("messages", [])
        if not encontrados:
            break
        mensajes.extend(encontrados)
        page_token = res.get("nextPageToken")
        if not page_token:
            break

    if not mensajes:
        print("🎉 ¡Bandeja limpia! No hay correos que cumplan el criterio de búsqueda.")
        return

    total_msgs = len(mensajes)
    print(f"📬 Encontrados {total_msgs} correos para procesar.\n")

    movidos = 0
    protegidos = 0
    urgentes = 0
    mantenidos_inbox = 0
    total_tokens = 0
    ids_para_mover = []

    t_inicio = time.time()

    for idx, m_meta in enumerate(mensajes, 1):
        msg_id = m_meta["id"]
        try:
            msg = service.users().messages().get(
                userId="me", id=msg_id, format="metadata",
                metadataHeaders=["From", "Subject", "Date"]
            ).execute()
            headers = {h["name"]: h["value"] for h in msg.get("payload", {}).get("headers", [])}
            remitente = headers.get("From", "Desconocido")
            asunto = headers.get("Subject", "(Sin asunto)")
            snippet = msg.get("snippet", "")
        except Exception as e:
            print(f"[{idx}/{total_msgs}] ⚠️ Error leyendo mensaje {msg_id}: {e}")
            continue

        # Paso 1: Filtro de Lista Blanca Sagrada
        es_seguro, motivo = es_lista_blanca(remitente, asunto)
        if es_seguro:
            print(f"[{idx}/{total_msgs}] 🛡️ BLANCA: {remitente[:30]} | {asunto[:35]} (Se queda)")
            protegidos += 1
            continue

        # Paso 2: Evaluación con TypeSafe Jev
        try:
            eval_jev = invocar_jev(remitente, asunto, snippet)
            cat = eval_jev["categoria"]
            conf = eval_jev["categoria_conf"]
            urg = eval_jev["urgencia_score"]
            accion_prob = eval_jev["requiere_accion"]
            lat = eval_jev["latencia_ms"]
            total_tokens += eval_jev["tokens"]

            # Decisión de Cuarentena
            es_ruido = (cat in ["boletin_newsletter", "spam_promocion"]) and (urg < 0.6) and (accion_prob < 0.3)
            es_urgente = (cat == "contractual_urgente") or (urg >= 1.5) or (accion_prob >= 0.85)

            if es_ruido:
                ids_para_mover.append(msg_id)
                movidos += 1
                icon = "📦 CUARENTENA"
                print(f"[{idx}/{total_msgs}] {icon} ({cat[:12]} {conf*100:.0f}%, urg {urg:.1f}): {remitente[:25]} | {asunto[:35]}")
            elif es_urgente:
                urgentes += 1
                icon = "🚨 URGENTE"
                print(f"[{idx}/{total_msgs}] {icon} ({cat[:12]}, urg {urg:.1f}, act {accion_prob*100:.0f}%): {remitente[:25]} | {asunto[:35]}")
            else:
                mantenidos_inbox += 1
                icon = "📥 RECIBIDOS"
                print(f"[{idx}/{total_msgs}] {icon} ({cat[:12]}, urg {urg:.1f}): {remitente[:25]} | {asunto[:35]}")

        except Exception as e:
            print(f"[{idx}/{total_msgs}] ❌ Error evaluando con Jev: {e}")
            mantenidos_inbox += 1

        # Pausa mínima de 50ms para estabilidad
        time.sleep(0.05)

    # 4. Aplicar cambios en lote si corresponde
    if aplicar_cambios and ids_para_mover:
        print(f"\n⚡ Aplicando movimiento en bloque de {len(ids_para_mover)} correos hacia '{NOMBRE_ETIQUETA_CUARENTENA}'...")
        # Procesar en bloques de 50 para seguridad de API
        chunk_size = 50
        for i in range(0, len(ids_para_mover), chunk_size):
            chunk = ids_para_mover[i:i + chunk_size]
            try:
                service.users().messages().batchModify(
                    userId="me",
                    body={
                        "ids": chunk,
                        "addLabelIds": [cuarentena_label_id],
                        "removeLabelIds": ["INBOX"]
                    }
                ).execute()
                print(f"  ✅ Bloque {i+1} a {min(i+chunk_size, len(ids_para_mover))} movido exitosamente.")
            except Exception as e:
                print(f"  ❌ Error en batchModify: {e}. Intentando individualmente...")
                for mid in chunk:
                    try:
                        service.users().messages().modify(
                            userId="me", id=mid,
                            body={"addLabelIds": [cuarentena_label_id], "removeLabelIds": ["INBOX"]}
                        ).execute()
                    except Exception:
                        pass

    t_total = time.time() - t_inicio
    cost_usd = (total_tokens / 1_000_000.0) * INPUT_TOKEN_PRICE_PER_M
    cost_cop = cost_usd * COP_EXCHANGE_RATE

    # Resumen Ejecutivo
    print("\n" + "=" * 78)
    print("📊 BALANCE DE LIMPIEZA FINAL")
    print("=" * 78)
    print(f"⏱️ Tiempo Total:               {t_total:.1f} segundos ({t_total/total_msgs:.2f}s por correo)")
    print(f"📬 Total Correos Analizados:    {total_msgs}")
    print(f"📦 Movidos a '00_Jev_Para_Revisar': {movidos} ({movidos/total_msgs*100:.1f}%)")
    print(f"🛡️ Protegidos por Lista Blanca: {protegidos}")
    print(f"🚨 Urgentes / Requerimiento:    {urgentes}")
    print(f"📥 Mantenidos en Recibidos:     {mantenidos_inbox}")
    print(f"💵 Costo Total de Inferencia:   ${cost_usd:.6f} USD (~${cost_cop:.2f} COP)")
    print("=" * 78)


if __name__ == "__main__":
    limite = 500
    aplicar = "--apply" in sys.argv or "-a" in sys.argv
    solo_no_leidos = "--all" not in sys.argv

    for arg in sys.argv:
        if arg.startswith("--max="):
            try:
                limite = int(arg.split("=")[1])
            except ValueError:
                pass

    procesar_bandeja(limite=limite, aplicar_cambios=aplicar, solo_no_leidos=solo_no_leidos)
