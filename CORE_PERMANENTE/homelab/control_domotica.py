#!/usr/bin/env python3
"""
⚡ Control Domótico Home Assistant para Hermes Agent (Versión Minimalista Ejecutiva)
Ubicación: /root/hermes-agent/CORE_PERMANENTE/homelab/control_domotica.py
Conecta con H10 vía Tailscale (100.75.71.10:8123)
"""

import sys
import os
import time
import json
import urllib.request
import urllib.parse
from datetime import datetime

CONFIG_PATH = os.path.expanduser("/root/.hermes/homeassistant.json")

def cargar_config():
    if not os.path.exists(CONFIG_PATH):
        raise FileNotFoundError(f"No se encontró {CONFIG_PATH}")
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def ha_request(endpoint, method="GET", data=None):
    cfg = cargar_config()
    url = f"{cfg['url']}{endpoint}"
    headers = {
        "Authorization": f"Bearer {cfg['token']}",
        "Content-Type": "application/json"
    }
    body = json.dumps(data).encode("utf-8") if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8"))

def obtener_estados():
    cfg = cargar_config()
    raw_states = ha_request("/api/states")
    states_dict = {s["entity_id"]: s for s in raw_states}
    
    resultado = {}
    for alias, dev_info in cfg["devices"].items():
        ent_id = dev_info["entity_id"]
        ha_state = states_dict.get(ent_id)
        if ha_state:
            state_val = ha_state.get("state", "unknown")
            resultado[alias] = {
                "nombre": dev_info["nombre"],
                "icono": dev_info["icono"],
                "estado": state_val,
                "protegido": dev_info.get("protegido", False),
                "entity_id": ent_id
            }
        else:
            resultado[alias] = {
                "nombre": dev_info["nombre"],
                "icono": dev_info["icono"],
                "estado": "off",
                "protegido": dev_info.get("protegido", False),
                "entity_id": ent_id
            }
    return resultado

def formatear_tablero_minimalista(estados):
    ahora = datetime.now().strftime("%I:%M %p")
    
    balcon = estados.get("balcon", {})
    comedor = estados.get("comedor", {})
    imp = estados.get("impresora", {})
    tv = estados.get("tv", {})
    ups = estados.get("ups", {})
    
    est_balcon = "🟢 Encendido" if balcon.get("estado") == "on" else "⚪ Apagado"
    est_comedor = "🟢 Encendido" if comedor.get("estado") == "on" else "⚪ Apagado"
    est_imp = "🟡 Encendida" if imp.get("estado") == "on" else "⚪ Apagada"
    est_tv = "🟢 Encendido" if tv.get("estado") == "on" else "⚪ Apagado"
    est_ups = "🟢 110V Normal" if ups.get("estado") == "on" else "⚠️ En Batería"
    
    lineas = [
        f"🏠 **Hogar** • *{ahora}*\n",
        f"💡 **Balcón:** {est_balcon}",
        f"💡 **Comedor:** {est_comedor}",
        f"📺 **Smart TV:** {est_tv}",
        f"🖨️ **Impresora:** {est_imp}",
        f"🔌 **Red AC:** {est_ups}"
    ]
    return "\n".join(lineas)

def ejecutar_accion(dispositivo, accion):
    cfg = cargar_config()
    alias = dispositivo.lower()
    if alias not in cfg["devices"]:
        return False, f"Dispositivo '{dispositivo}' no reconocido."
    
    dev_info = cfg["devices"][alias]
    if dev_info.get("protegido") and accion in ["turn_off", "toggle", "off"]:
        return False, f"⚠️ **{dev_info['nombre']}** está protegido contra apagado accidental."
    
    ent_id = dev_info["entity_id"]
    domain = ent_id.split(".")[0]
    
    # Resolver estado previo
    estados_prev = obtener_estados()
    estado_prev = estados_prev.get(alias, {}).get("estado", "off")
    
    service = "toggle"
    if accion in ["on", "turn_on", "prender", "encender"]:
        service = "turn_on"
    elif accion in ["off", "turn_off", "apagar"]:
        service = "turn_off"
    elif accion in ["toggle"]:
        if domain == "media_player":
            service = "turn_off" if estado_prev == "on" else "turn_on"
        else:
            service = "toggle"
        
    if domain == "media_player" and service == "turn_on":
        # Despertar Smart TV vía Wake-on-LAN de Home Assistant en LAN local
        mac_addr = dev_info.get("mac", "cc:6e:a4:7c:d3:7f")
        try:
            ha_request("/api/services/wake_on_lan/send_magic_packet", method="POST", data={"mac": mac_addr})
        except Exception:
            pass
        try:
            ha_request(f"/api/services/{domain}/turn_on", method="POST", data={"entity_id": ent_id})
        except Exception:
            pass
    else:
        payload = {"entity_id": ent_id}
        ha_request(f"/api/services/{domain}/{service}", method="POST", data=payload)
    
    time.sleep(1)
    estados = obtener_estados()
    nuevo = estados[alias]
    
    # Determinar texto del nuevo estado
    if service == "turn_on":
        estado_str = "🟢 Encendido"
    elif service == "turn_off":
        estado_str = "⚪ Apagado"
    else:
        estado_str = "🟢 Encendido" if nuevo["estado"] == "on" else "⚪ Apagado"
    
    nombres_cortos = {
        "balcon": "Balcón",
        "comedor": "Comedor",
        "impresora": "Impresora 3D",
        "tv": "Smart TV Samsung",
        "ups": "UPS CDP"
    }
    nombre_corto = nombres_cortos.get(alias, dev_info["nombre"])
    return True, f"{nuevo['icono']} **{nombre_corto}:** {estado_str}"

def apagar_todas_las_luces():
    cfg = cargar_config()
    for alias in ["balcon", "comedor"]:
        ent = cfg["devices"][alias]["entity_id"]
        ha_request("/api/services/switch/turn_off", method="POST", data={"entity_id": ent})
    return "💡 **Salón:** ⚪ Luces apagadas"

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1].lower() in ["status", "estado", "--status", "casa", "/casa"]:
        estados = obtener_estados()
        if "--json" in sys.argv:
            print(json.dumps(estados, ensure_ascii=False))
        else:
            print(formatear_tablero_minimalista(estados))
        sys.exit(0)
        
    comando = sys.argv[1].lower().lstrip("/")
    
    if comando in ["apagar_luces", "luces_off", "apagar_salon"]:
        print(apagar_todas_las_luces())
        sys.exit(0)
        
    if len(sys.argv) >= 3:
        disp = sys.argv[2].lower()
        ok, msg = ejecutar_accion(disp, comando)
        print(msg)
        sys.exit(0 if ok else 1)
        
    # Si viene con prefijo como apagar_balcon
    for prefijo, accion in [("apagar_", "turn_off"), ("encender_", "turn_on"), ("prender_", "turn_on"), ("toggle_", "toggle")]:
        if comando.startswith(prefijo):
            disp = comando[len(prefijo):]
            ok, msg = ejecutar_accion(disp, accion)
            print(msg)
            sys.exit(0 if ok else 1)
            
    # Si solo vino el nombre del dispositivo: toggle
    if comando in ["balcon", "comedor", "impresora", "tv"]:
        ok, msg = ejecutar_accion(comando, "toggle")
        print(msg)
        sys.exit(0 if ok else 1)
        
    print(formatear_tablero_minimalista(obtener_estados()))
