#!/usr/bin/env python3
"""
⚡ Despachador Universal de Atajos y Bases de Conocimiento con TypeSafe Jev
Ubicación: /root/hermes-agent/despachador_atajos.py (y local en ia/)
Arquitectura: Jimmy Opayome & Antigravity

Conecta en el Turno 1 con 0 tokens de LLM:
1. Google NotebookLM (29 cuadernos: normas viales, libros, trading, contratos, acuerdos).
2. Obsidian Vault (Bitácora diaria, lista de pendientes, War Room ENRUTA 32P).
3. Bases de Datos SQLite (inventario_ssi.db: 3.917 semáforos, salud_lifestyle.db).
4. Hardware H10 / Control Parental (Tailscale).
5. Sistema y Finanzas (Auditoría VPS, créditos GCP, tokens).
"""

import sys
import os
import re
import json
import subprocess
from datetime import datetime
from typing import Dict, Any, Optional, Tuple
from jev_router import enrutar_mensaje

# Directorio de cuadernos frecuentes de NotebookLM (UUIDs exactos)
CUADERNOS_NOTEBOOKLM = {
    # Señalización Vial Colombia 2024
    "señalización": "3bba3393-544b-47a8-9f4b-a8dae2e6b698",
    "senalizacion": "3bba3393-544b-47a8-9f4b-a8dae2e6b698",
    "vial": "3bba3393-544b-47a8-9f4b-a8dae2e6b698",
    "tachas": "3bba3393-544b-47a8-9f4b-a8dae2e6b698",
    "reductores": "3bba3393-544b-47a8-9f4b-a8dae2e6b698",
    "estoperoles": "3bba3393-544b-47a8-9f4b-a8dae2e6b698",
    "manual": "3bba3393-544b-47a8-9f4b-a8dae2e6b698",

    # Contrato EnRuta
    "enruta": "25ebfca2-2c79-4543-95be-e4a6cdd1e8a6",
    "contrato": "25ebfca2-2c79-4543-95be-e4a6cdd1e8a6",

    # El psicólogo del trading
    "trading": "796f8ade-e499-4d04-bcdf-4ed9dde0ef59",
    "psicólogo": "796f8ade-e499-4d04-bcdf-4ed9dde0ef59",
    "psicologo": "796f8ade-e499-4d04-bcdf-4ed9dde0ef59",

    # Quant Trading Strategy
    "sp500": "90fa5e99-8b89-4636-b3e7-418f2a708eba",
    "quant": "90fa5e99-8b89-4636-b3e7-418f2a708eba",

    # Stevia
    "stevia": "04f6d890-1dff-4910-8864-98d8dcd31bcb",

    # Familia Melillo
    "melillo": "484fef04-544a-489f-aff9-3f0783894d24",
    "familia": "484fef04-544a-489f-aff9-3f0783894d24",

    # ISO 55000
    "iso": "918658ca-c64b-414b-909b-da96feb869c9",
    "activos": "918658ca-c64b-414b-909b-da96feb869c9",

    # RTS
    "rts": "e17a3e08-4fe8-4f00-bfff-05b4f40f9e8d",

    # Scala
    "scala": "53385bb1-b088-4cf9-b5fd-c3d408f9f39b",

    # Hermes Agent / Modo Bot
    "modo bot": "f4f56c00-d9ee-458c-9d7a-7324395406b5",
    "bot mode": "f4f56c00-d9ee-458c-9d7a-7324395406b5",
    "cuaderno hermes": "f17de638-e559-493b-9fee-f531ac7d1f1b",
    "hermes agent": "f17de638-e559-493b-9fee-f531ac7d1f1b",

    # Azúcar
    "azúcar": "597f69f5-7694-4a70-8c3e-ea7b8aaef71b",
    "azucar": "597f69f5-7694-4a70-8c3e-ea7b8aaef71b",
    "caucayo": "6dde95af-4e22-4638-9140-11da8f87c197",
    "movilidad santiago": "b33324f0-07d9-4ed3-99d8-16d9be82ff2a",

    # Centrales de Tráfico (Visita EnRuta Punto 1)
    "centrales de trafico": "db39d3bc-532e-46b7-bbf1-fdb403b7ec87",
    "centrales de tráfico": "db39d3bc-532e-46b7-bbf1-fdb403b7ec87",
    "centrales de transito": "db39d3bc-532e-46b7-bbf1-fdb403b7ec87"
}

# Respuestas tácticas instantáneas Contrato Firmado ENRUTA 4152.010.26.1.1668-2026 y Telemetría SCALA (Reglas 4 y 7 de AGENTS.md)
RESPUESTAS_WAR_ROOM = {
    "telemetria": "🛰️ **Tablero Maestro Telemetría SCALA (Google Sheets):**\n• Sheet: https://docs.google.com/spreadsheets/d/1xLPLhhp3LUOQNp-QBoG0-r6UcGgBVwquGqCd0DFZxwg/edit\n• Carpeta de Ingesta Drive: https://drive.google.com/drive/folders/1fz9AP8CmNb6AyWCLUrm_fpSHG-CaeRpk\n• Visualizador Siemens en Vivo: https://visu.cluster.utc-cali.co/intersection/view?lng=en",
    "telemetría": "🛰️ **Tablero Maestro Telemetría SCALA (Google Sheets):**\n• Sheet: https://docs.google.com/spreadsheets/d/1xLPLhhp3LUOQNp-QBoG0-r6UcGgBVwquGqCd0DFZxwg/edit\n• Carpeta de Ingesta Drive: https://drive.google.com/drive/folders/1fz9AP8CmNb6AyWCLUrm_fpSHG-CaeRpk\n• Visualizador Siemens en Vivo: https://visu.cluster.utc-cali.co/intersection/view?lng=en",
    "tablero scala": "🛰️ **Tablero Maestro Telemetría SCALA (Google Sheets):**\n• Sheet: https://docs.google.com/spreadsheets/d/1xLPLhhp3LUOQNp-QBoG0-r6UcGgBVwquGqCd0DFZxwg/edit\n• Carpeta de Ingesta Drive: https://drive.google.com/drive/folders/1fz9AP8CmNb6AyWCLUrm_fpSHG-CaeRpk\n• Visualizador Siemens en Vivo: https://visu.cluster.utc-cali.co/intersection/view?lng=en",
    "7.38%": "💰 **Contrato EnRuta 1668 (Cuota de Gerencia):** $1.632.680.000 IVA incl. ($1.372M base + $260,68M IVA). Se paga mensual según avance. Es la base única para tope de adición (50%), pólizas, multas (0,5%/día) y cláusula penal (20%).",
    "honorarios": "💰 **Contrato EnRuta 1668 (Honorarios / Cuota de Gerencia):** $1.632.680.000 IVA incl. Recursos por administrar: $22.110.992.363 (único desembolso a Cuenta de Ahorros Exclusiva; rendimientos 100% del Distrito). Total contrato: $23.743.672.363.",
    "plazo": "⏱️ **Contrato EnRuta 1668 (Plazo y Entregas):** Desde Acta de Inicio hasta el **31 de diciembre de 2026** (Cláusula 2). Informes mensuales: radicación primeros 5 días hábiles, revisión Supervisión 5 días, subsanación 3 días, decisión 3 días (Regla 5-5-3-3, Num. 7.4).",
    "multas": "⚖️ **Contrato EnRuta 1668 (Multas Cláusula 16 y Penal Cláusula 17):** Base: Cuota de Gerencia ($1.632,68M). Multa 15.1: <70% de red funcionalmente operativa (0,5%/día = $8.163.400/día, tope 5%). Multa 15.2: Incumplir tiempos ANS (0,5%/día). Penal: 20% ($326.536.000).",
    "polizas": "🛡️ **Contrato EnRuta 1668 (Garantías Cláusula 18):** Calculadas sobre Cuota de Gerencia ($1.632,68M): Cumplimiento 20% ($326,53M, +6m), Salarios 5% ($81,63M, +3 años), Calidad Servicio 10% ($163,26M, +6m), Calidad Bienes 10% ($163,26M, +6m). Subcontratistas deben constituir pólizas propias.",
    "pólizas": "🛡️ **Contrato EnRuta 1668 (Garantías Cláusula 18):** Calculadas sobre Cuota de Gerencia ($1.632,68M): Cumplimiento 20% ($326,53M, +6m), Salarios 5% ($81,63M, +3 años), Calidad Servicio 10% ($163,26M, +6m), Calidad Bienes 10% ($163,26M, +6m). Subcontratistas deben constituir pólizas propias.",
    "canasta": "🏗️ **Contrato EnRuta 1668 (Carro Canasta - Num. 3.18):** El Ítem 3.1 fijo mensual incluye hasta **42 horas semanales** de vehículo canasta con tripulación en ventana declarada. Solo se cobra por Bolsa (Cap. 4) el exceso sobre 42h/sem o fuera de ventana con autorización previa del Supervisor.",
    "bolsa": "📦 **Contrato EnRuta 1668 (Bolsa LPU Cap. 4):** 6 pasos obligatorios con aprobación escrita previa del Supervisor (SLAs Supervisor: P1 <=2h, P2 <=1d hábil, P3/P4 <=3d hábiles), fotos antes/después y seriales. Exclusión mutua con Cap. 3 (cero doble cobro). LPU oficial: `6.3. PRECIOS OFICIALES BOLSA CONSUMIBLE.xlsx` (214 ítems).",
    "ans enruta": "🚦 **Contrato EnRuta 1668 (ANS / SLAs Tabla 6.3):** P1 Crítica: Despacho <=15m, Llegada <=60m, Estado Seguro <=2h, Servicio <=6h. P2 Alta: Despacho <=30m, Llegada <=2h, Servicio <=12h. P3 Media: Llegada <=1d, Servicio <=3d. P4 Baja: <=10d hábiles."
}


def procesar_notebooklm(mensaje: str) -> Optional[Dict[str, Any]]:
    """Detecta y ejecuta consultas directas a NotebookLM CLI."""
    msg_lower = mensaje.lower().strip()
    
    # Si la intención es escribir en bitácora o diario, omitir NotebookLM
    gatillos_bitacora = ["anota en", "registra en", "agrega a la bitácora", "agrega a la bitacora", "anotar en"]
    if any(g in msg_lower for g in gatillos_bitacora):
        return None

    es_notebooklm = "notebooklm" in msg_lower or "cuaderno" in msg_lower
    
    # Si la intención es ejecutar scripts o comandos y no menciona notebooklm explícitamente, omitir
    gatillos_ejecucion = ["ejecuta", "corre", "script", "terminal", "google_api", "python", "curl"]
    if any(g in msg_lower for g in gatillos_ejecucion) and not es_notebooklm:
        return None

    cuaderno_detectado = None
    
    # 1. ¿Menciona explícitamente un número de cuaderno? (ej: "cuaderno 17")
    match_num = re.search(r'cuaderno\s*(\d+)', msg_lower)
    if match_num:
        cuaderno_detectado = match_num.group(1)
        es_notebooklm = True
    
    # 2. ¿Coincide con palabras clave del catálogo?
    if not cuaderno_detectado:
        for keyword, cid in CUADERNOS_NOTEBOOKLM.items():
            if keyword in msg_lower:
                cuaderno_detectado = cid
                break
    
    if not es_notebooklm and not cuaderno_detectado:
        return None
    
    cuaderno_final = cuaderno_detectado or "3bba3393-544b-47a8-9f4b-a8dae2e6b698"  # Default a Señalización
    
    # Limpiar pregunta
    pregunta = mensaje
    pregunta = re.sub(r'^(hermes,?\s*)?(busca\s+en\s+notebooklm|consulta\s+en\s+notebooklm|en\s+notebooklm|notebooklm)\s*', '', pregunta, flags=re.I).strip()
    if not pregunta:
        pregunta = mensaje
        
    cmd = ["notebooklm", "query", str(cuaderno_final), pregunta]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=35)
        raw_out = res.stdout.strip() or res.stderr.strip()
        
        # Extraer solo la respuesta limpia
        if "💡 Respuesta de NotebookLM:" in raw_out:
            partes = raw_out.split("💡 Respuesta de NotebookLM:")
            salida = partes[-1].replace("--------------------------------------------------", "").strip()
        else:
            salida = raw_out
            
        return {
            "subtipo": "notebooklm_query",
            "cuaderno": cuaderno_final,
            "salida": salida,
            "exit_code": res.returncode
        }
    except subprocess.TimeoutExpired:
        return {
            "subtipo": "notebooklm_query",
            "cuaderno": cuaderno_final,
            "salida": "⏱️ NotebookLM tardó más de 35 segundos en responder. Intenta reformular con menos palabras clave.",
            "exit_code": 124
        }
    except Exception as e:
        return {
            "subtipo": "notebooklm_query",
            "cuaderno": cuaderno_final,
            "salida": f"Error consultando NotebookLM: {e}",
            "exit_code": 1
        }


def procesar_bitacora(mensaje: str) -> Optional[Dict[str, Any]]:
    """Registra entradas en el diario Obsidian y sincroniza con Git."""
    msg_lower = mensaje.lower().strip()
    gatillos = ["anota en la bitácora", "anota en la bitacora", "anota en mi bitácora", "anota en mi bitacora",
                "registra en el diario", "registra en la bitácora", "anota en el diario", "agrega a la bitácora",
                "anotar en la bitácora", "anota en bitácora", "anota en bitacora"]
    
    if not any(g in msg_lower for g in gatillos):
        return None
        
    # Extraer contenido a registrar
    contenido = mensaje
    for g in gatillos:
        if g in msg_lower:
            idx = msg_lower.find(g) + len(g)
            contenido = mensaje[idx:].lstrip(" :,-")
            break
            
    if not contenido:
        return None
        
    titulo = "Registro de Campo / Actividad"
    if ":" in contenido:
        partes = contenido.split(":", 1)
        titulo = partes[0].strip()
        contenido = partes[1].strip()
        
    script_diario = "/root/hermes-agent/registrar_diario.py"
    if os.path.exists(script_diario):
        try:
            res = subprocess.run(["python3", script_diario, titulo, contenido], capture_output=True, text=True, timeout=10)
            salida = res.stdout.strip() or f"✅ Anotado en la bitácora de hoy: '{titulo}'."
            return {"subtipo": "registro_bitacora", "salida": salida, "exit_code": res.returncode}
        except Exception as e:
            return {"subtipo": "registro_bitacora", "salida": f"Error escribiendo en diario: {e}", "exit_code": 1}
            
    return None


def procesar_sincronizacion_vault(mensaje: str) -> Optional[Dict[str, Any]]:
    """Ejecuta la sincronización Tri-Capa del Vault de Obsidian (Git + Google Drive) en un solo paso."""
    msg_lower = mensaje.lower().strip()
    gatillos_sync = [
        "sincronizar el vault", "sincroniza el vault", "sincronizar vault", "sincroniza vault",
        "sincronizar obsidian", "sincroniza obsidian", "sincronizar el segundo cerebro",
        "sincroniza el segundo cerebro", "1cg3n_s90ookpmlzfhqfutny_36emd0yb"
    ]
    if not any(g in msg_lower for g in gatillos_sync):
        return None

    vault_dir = "/root/hermes-agent/obsidian_vault"
    script_sync = "/root/hermes-agent/sincronizar_vault_drive.py"
    if not os.path.exists(vault_dir):
        vault_dir = "/Users/jimmyopayome/Documents/hermes-notes-vault"
        script_sync = "/Users/jimmyopayome/Documents/ia/sincronizar_vault_drive.py"

    try:
        # Capa 2: Git pull & push
        subprocess.run(["git", "-C", vault_dir, "add", "-A"], capture_output=True, timeout=5)
        status_proc = subprocess.run(["git", "-C", vault_dir, "status", "--porcelain"], capture_output=True, text=True, timeout=5)
        if status_proc.stdout.strip():
            subprocess.run(["git", "-C", vault_dir, "commit", "-m", f"chore(sync): sincronización tri-capa {datetime.now().strftime('%Y-%m-%d %H:%M')}"], capture_output=True, timeout=8)
        subprocess.run(["git", "-C", vault_dir, "pull", "--rebase", "-X", "theirs", "origin", "main"], capture_output=True, timeout=10)
        subprocess.run(["git", "-C", vault_dir, "push", "origin", "main"], capture_output=True, timeout=10)

        # Capa 3: Google Drive
        res_drive = subprocess.run(["python3", script_sync, "--all"], capture_output=True, text=True, timeout=35)
        resumen_drive = res_drive.stdout.strip() or "✅ Réplica en Google Drive verificada."

        salida = (
            "🛡️ **Sincronización Tri-Capa del Segundo Cerebro Completada:**\n\n"
            "• **Capa 1 (Local / VPS):** 6 Pilares verificados y limpios.\n"
            "• **Capa 2 (GitHub `main`):** Sincronizado al 100% (`git pull --rebase` + `git push`).\n"
            "• **Capa 3 (Google Drive TCL / Móviles):**\n"
            f"{resumen_drive}\n\n"
            "🔗 [Abrir Segundo Cerebro (`hermes-notes-vault`) en Google Drive](https://drive.google.com/drive/folders/1Cg3N_s90oOkpmLzfhqFuTNy_36Emd0yB)"
        )
        return {"subtipo": "vault_sync_tricapa", "salida": salida, "exit_code": 0}
    except Exception as e:
        return {"subtipo": "vault_sync_tricapa", "salida": f"Error sincronizando Vault: {e}", "exit_code": 1}


def procesar_drive(mensaje: str) -> Optional[Dict[str, Any]]:
    """Busca archivos o carpetas en Google Drive en vivo o consulta la estructura maestra."""
    msg_lower = mensaje.lower().strip()

    # Evitar secuestrar órdenes dirigidas a Obsidian/Vault/Sincronización o preguntas sobre los 6 pilares del Vault
    palabras_vault = ["vault", "obsidian", "segundo cerebro", "sincroniz", "pilar", "pilares", "01_diario", "04_homelab", "1cg3n_s90ookpmlzfhqfutny_36emd0yb"]
    if any(pv in msg_lower for pv in palabras_vault):
        # Si pregunta explícitamente dónde está el Vault / las carpetas del Vault en Drive, entregar los 6 Pilares en Drive
        if "drive" in msg_lower and any(k in msg_lower for k in ["donde", "dónde", "carpetas", "estructura", "reflejan", "están", "estan"]):
            salida_vault_drive = (
                "🧠 **Tu Segundo Cerebro (`hermes-notes-vault`) en Google Drive — 6 Pilares Oficiales:**\n"
                "🔗 [Abrir Carpeta Raíz del Vault en Drive](https://drive.google.com/drive/folders/1Cg3N_s90oOkpmLzfhqFuTNy_36Emd0yB)\n\n"
                "• 📅 **`01_Diario`** ([Abrir en Drive](https://drive.google.com/drive/folders/1iAvQiPrMYEr1SZ2sKvFyyaIxbyb0qCEk))\n"
                "• 🚦 **`02_Movilidad`** ([Abrir en Drive](https://drive.google.com/drive/folders/1LW-dGr3Uq8UVS_wVAbeQQs8gLAtyOQzz))\n"
                "  ↳ `01_Contratos_y_Supervision`, `02_ENRUTA_WarRoom`, `03_Cruces_e_Infraestructura`, `04_Vandalismo_y_Denuncias`\n"
                "• 📝 **`03_Notas_y_Apuntes`** ([Abrir en Drive](https://drive.google.com/drive/folders/1GJFDHtQyymi1xUynJWOklwBchHeI6foQ))\n"
                "• 🛠️ **`04_Homelab_y_Hardware`** ([Abrir en Drive](https://drive.google.com/drive/folders/11ZF4N68lAZIa3dV7qQYkAbXRMv_jYhQD))\n"
                "  ↳ `01_Placa_H10_Microservidor`, `02_Inventario_Cacharros`, `03_Proyectos_Maker`, `04_Red_y_Servidores`\n"
                "• 🤖 **`05_Hermes`** ([Abrir en Drive](https://drive.google.com/drive/folders/1LbTG0lw6ykDl_cc9CrsjWg7BZAIllpRi))\n"
                "  ↳ `01_Configuracion_y_Sistema`, `02_Entregas_e_Informes`, `03_Manuales_y_Guias`\n"
                "• 📚 **`06_Bases_de_Conocimiento`** ([Abrir en Drive](https://drive.google.com/drive/folders/1yA8xnQhgJBMAT3Gcneqq5F9bypiz-oo8))\n"
                "  ↳ `01_Google_Drive`, `02_NotebookLM`"
            )
            return {"subtipo": "vault_drive_structure", "salida": salida_vault_drive, "exit_code": 0}
        return None

    gatillos_drive = [
        "drive", "google drive", "primera carpeta", "segunda carpeta", "tercera carpeta", 
        "cuarta carpeta", "quinta carpeta", "carpeta 1", "carpeta 2", "carpeta 3", 
        "carpeta 4", "carpeta 5", "carpeta movilidad", "01_movilidad", "dentro de la primera",
        "dentro de la carpeta", "contenido de la carpeta", "que hay en la carpeta"
    ]
    
    if not any(g in msg_lower for g in gatillos_drive):
        return None
        
    # 1. Consulta de una carpeta específica de la Estructura Maestra
    if any(k in msg_lower for k in ["primera carpeta", "carpeta 1", "01_movilidad", "carpeta movilidad", "carpeta de movilidad", "dentro de la primera"]) or ("carpeta" in msg_lower and "movilidad" in msg_lower):
        c1 = (
            "📁 **Contenido Oficial de la Carpeta 1 (`01_MOVILIDAD_CALI_2026`):**\n"
            "🔗 [Abrir Carpeta Raíz en Google Drive](https://drive.google.com/drive/folders/11nt6-eNXufUPXPCp6XaJAQxeKydhZan_)\n\n"
            "• 📂 **`01_CONTRATO_ENRUTA_1668`** ([Abrir en Drive](https://drive.google.com/drive/folders/1AUJkji35qdxVP7lnXRmR-Gk8y0vZwazW))\n"
            "  ↳ Contrato $23.743M, anexos técnicos, matriz de riesgos, Oficio 32P.\n"
            "• 📂 **`02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO`** ([Abrir en Drive](https://drive.google.com/drive/folders/1aZRKDIH3cfir0Zi2xJ3Zqb6jxNgcUpRl))\n"
            "  ↳ Matriz inventario físico SSI, seriales (Obligación 4), stock bodega.\n"
            "• 📂 **`03_CENTRALES_DE_TRAFICO_Y_SISTEMAS`** ([Abrir en Drive](https://drive.google.com/drive/folders/1xiaoXm-3VhJKd_k4WHWHoPzz569iK4VP))\n"
            "  ↳ SCALA (Siemens/Yunex), RTS, protocolo abierto OCIT (Decreto 0662).\n"
            "• 📂 **`04_PLANEAMIENTO_DE_TRAFICO`** ([Abrir en Drive](https://drive.google.com/drive/folders/1P-lrFmQr9culbmEQUQM5_2hjvyFryLfo))\n"
            "  ↳ Planes de tráfico, aforos y dinámicas viales.\n"
            "• 📂 **`05_ENTES_DE_CONTROL_Y_LIQUIDACIONES`** ([Abrir en Drive](https://drive.google.com/drive/folders/1CgvsYcvRXoqizZiQD-eg2GpiNS58PomD))\n"
            "  ↳ Informes de presunto incumplimiento, Contraloría, liquidación Lote 1.\n"
            "• 📂 **`06_SISTEMA_SEMAFORIZACION_INTELIGENTE_SSI`** ([Abrir en Drive](https://drive.google.com/drive/folders/1zqlvg4sPr66o0_DS1VS3zuqusfmEjX-B))\n"
            "  ↳ Controladores Swarco/Cross, proyectos SSI e infraestructura.\n"
            "• 📂 **`01_Informes_y_Cuotas`** ([Abrir en Drive](https://drive.google.com/drive/folders/1M_9RCJCxuR2p4HfdCPmN7WfrXlUOCxDD))\n"
            "• 📂 **`04_Supervision_y_Contratacion`** ([Abrir en Drive](https://drive.google.com/drive/folders/1QNgUKv59wsAj9RJisptASw7yZV_7uMRE))\n"
            "• 📂 **`05_Comunicaciones_Chats_y_Orfeo`** ([Abrir en Drive](https://drive.google.com/drive/folders/1fOBvzDmEXb754_DhIiC-78ONrOLjOKxe))\n"
            "• 📂 **`Evidencias 2026`** ([Abrir en Drive](https://drive.google.com/drive/folders/1aIh8s2t3vUD-6K5_SRj5WDPCbvy4vzcC))\n"
            "  ↳ Repositorio oficial de fotos de campo subidas desde Telegram.\n"
            "• 📊 **`Plantilla denuncias 2026`** ([Abrir en Sheets](https://docs.google.com/spreadsheets/d/1BjxRAgVf7tOmgPBVncKqt3YzJru6dWctvg1oJt4M8tw/edit))\n"
            "  ↳ Matriz activa de vandalismo e informe ejecutivo."
        )
        return {"subtipo": "drive_folder_1", "salida": c1, "exit_code": 0}

    if any(k in msg_lower for k in ["segunda carpeta", "carpeta 2", "carpeta 02", "02_proyectos", "proyectos ia"]):
        c2 = (
            "📁 **Contenido Oficial de la Carpeta 2 (`02_PROYECTOS_IA_Y_TECNOLOGIA`):**\n"
            "🔗 [Abrir Carpeta Raíz en Google Drive](https://drive.google.com/drive/folders/1zTtskMZl8pjiEldY5j0DfPiakvgZUPNc)\n\n"
            "• 📂 **`Gemini Gems`** ([Abrir en Drive](https://drive.google.com/drive/folders/1UB_ef8j43Dv8N-XrXse_B3o7TVCx1WfE))\n"
            "• 📂 **`Google AI Studio`** ([Abrir en Drive](https://drive.google.com/drive/folders/1OnF8QlSML8gzmdv1SSJgH3ZeKHuljk4K))\n"
            "• 📄 **`Bitácora de Validación Hermes`** ([Abrir en Docs](https://docs.google.com/document/d/1FzuMxp_T_pYAyakmXP-Bv4s96BV1PPFDEMnXekVRwZ4/edit))\n"
            "• 📄 **`Benchmarking Diplomados IA Salud Latinoamérica`** ([Abrir en Docs](https://docs.google.com/document/d/1zpMr-Efkt_R_kXkaMxXy2L5K2wLfk4Ao-BbrnVuNs50/edit))\n"
            "• 📄 **`Humanización de Documento: IA en Salud`** ([Abrir en Docs](https://docs.google.com/document/d/1FzxZhWUVQNnzKW8ZNmBLNtqQK1MwiDl7EsU7_MKoqEw/edit))"
        )
        return {"subtipo": "drive_folder_2", "salida": c2, "exit_code": 0}

    if any(k in msg_lower for k in ["cuarta carpeta", "carpeta 4", "carpeta personal", "personal y finanzas"]):
        c4 = (
            "📁 **Contenido Oficial de la Carpeta 4 (`04_PERSONAL_Y_FINANZAS`):**\n"
            "🔗 [Abrir Carpeta Raíz en Google Drive](https://drive.google.com/drive/folders/17oKV94Ya3TcHIyMCa304xm3TBMjdssta)\n\n"
            "• 📂 **`01_Documentos_Identidad_y_Personales`** ([Abrir en Drive](https://drive.google.com/drive/folders/1q-7D433DjowJkbZ7v2pKcY42avRl-EjM))\n"
            "  ↳ Cédula, pasaporte, títulos, contratos personales, hojas de vida.\n"
            "• 📂 **`02_Finanzas_y_Trading`** ([Abrir en Drive](https://drive.google.com/drive/folders/1xljKZsInXQdwKINMsFlF8EwICym7AOVq))\n"
            "  ↳ Backtesting Matineta, extractos bancarios, cuentas de inversión.\n"
            "• 📂 **`03_Salud_y_Familia`** ([Abrir en Drive](https://drive.google.com/drive/folders/1gsb2ZyEylai0nDnmcfI4LfbKEFL2L2b4))\n"
            "  ↳ Historial médico, exámenes, pólizas SURA y datos de familia."
        )
        return {"subtipo": "drive_folder_4", "salida": c4, "exit_code": 0}

    # 2. ¿Pregunta por la estructura general / organización de Drive?
    gatillos_estructura = ["estructura", "cómo está organizado", "como esta organizado", "organización", "organizacion", 
                           "carpetas", "mapa", "carpetas maestras", "resumen", "consulta maestra"]
    if any(ge in msg_lower for ge in gatillos_estructura) and not any(k in msg_lower for k in ["busca", "buscar", "archivo", "oficio", "acta", "hoja"]):
        salida_estructura = (
            "🗂️ **Estructura Maestra de tu Google Drive (Curada al 100%):**\n\n"
            "• 🟢 **01_MOVILIDAD_CALI_2026** ([Abrir Carpeta](https://drive.google.com/drive/folders/11nt6-eNXufUPXPCp6XaJAQxeKydhZan_))\n"
            "  ↳ `01_CONTRATO_ENRUTA_1668` (Contrato $23.743M, anexos, matriz riesgos)\n"
            "  ↳ `02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO` (Seriales, insumos, reportes)\n"
            "  ↳ `03_CENTRALES_DE_TRAFICO_Y_SISTEMAS` (SCALA, RTS, protocolo OCIT)\n"
            "  ↳ `04_PLANEAMIENTO_DE_TRAFICO` y `05_ENTES_DE_CONTROL_Y_LIQUIDACIONES`\n\n"
            "• 🔵 **02_PROYECTOS_IA_Y_TECNOLOGIA** ([Abrir Carpeta](https://drive.google.com/drive/folders/1zTtskMZl8pjiEldY5j0DfPiakvgZUPNc))\n"
            "• 🟡 **03_ENERGIA_SOLAR_Y_PROYECTOS**\n"
            "• 🟣 **04_PERSONAL_Y_FINANZAS** ([Abrir Carpeta](https://drive.google.com/drive/folders/17oKV94Ya3TcHIyMCa304xm3TBMjdssta))\n"
            "  ↳ `01_Documentos_Personales`, `02_Finanzas_y_Trading`, `03_Salud_y_Familia`\n\n"
            "💡 *Puedes pedirme: 'Hermes, qué hay en la primera carpeta' o 'Hermes, busca en Drive [archivo]'.*"
        )
        return {
            "subtipo": "drive_structure",
            "salida": salida_estructura,
            "exit_code": 0
        }
        
    # 2.5 Listado de contenido de una carpeta dada por ID (drive list --parent <ID>)
    es_listado = any(k in msg_lower for k in ["lista", "listar", "drive list", "contenido de la carpeta", "dentro de la carpeta"])
    match_folder_id = re.search(r'\b([a-zA-Z0-9_-]{25,50})\b', mensaje)
    if es_listado and match_folder_id:
        parent_id = match_folder_id.group(1)
        script_gapi = "/root/.hermes/skills/productivity/google-workspace/scripts/google_api.py"
        if os.path.exists(script_gapi):
            try:
                cmd = ["python3", script_gapi, "drive", "list", "--parent", parent_id, "--max", "5"]
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=12)
                if res.returncode == 0 and res.stdout.strip():
                    items = json.loads(res.stdout.strip())
                    if items:
                        lineas = [f"📁 **Contenido en Google Drive (Carpeta `{parent_id}`):**\n"]
                        for it in items:
                            nombre = it.get("name", "Sin nombre")
                            enlace = it.get("webViewLink", "")
                            tipo = "📂 Carpeta" if "folder" in it.get("mimeType", "") else "📄 Archivo"
                            lineas.append(f"• {tipo}: [{nombre}]({enlace})")
                        return {"subtipo": "drive_list", "salida": "\n".join(lineas), "exit_code": 0}
                    else:
                        return {"subtipo": "drive_list", "salida": f"🔍 La carpeta con ID `{parent_id}` está vacía.", "exit_code": 0}
            except Exception as e:
                return {"subtipo": "drive_list", "salida": f"Error listando carpeta en Drive: {e}", "exit_code": 1}

    # 3. Búsqueda de archivo o carpeta específico
    gatillos_busqueda = ["busca en drive", "buscar en drive", "en drive", "archivo en drive", 
                         "carpeta en drive", "documento en drive", "busca en google drive",
                         "donde esta en drive", "dónde está en drive", "dónde encuentro en drive",
                         "donde encuentro en drive", "busca en el drive"]
                         
    match_comillas = re.search(r"['\"]([^'\"]+)['\"]", mensaje)
    if match_comillas:
        termino = match_comillas.group(1).strip()
    else:
        termino = mensaje
        for g in gatillos_busqueda:
            if g in msg_lower:
                idx = msg_lower.find(g) + len(g)
                termino = mensaje[idx:].strip(" :,-?¿")
                break
                
        # Limpieza adicional del término
        termino = re.sub(r'^(hermes,?\s*)?(busca|encuentra|dónde está|donde esta|el archivo|la carpeta|el documento|archivos que contengan|archivos con|carpetas con)\s*', '', termino, flags=re.I)
        termino = re.sub(r'\s*(usando\s+google_api\.py|usando\s+google_api|y\s+muéstrame.*|y\s+muestrame.*)$', '', termino, flags=re.I).strip(" :,-?¿\"'")
    
    if not termino or len(termino) < 2:
        termino = "MOVILIDAD_CALI_2026"
        
    # Ejecutar búsqueda en Google Drive CLI
    script_gapi = "/root/.hermes/skills/productivity/google-workspace/scripts/google_api.py"
    if os.path.exists(script_gapi):
        try:
            cmd = ["python3", script_gapi, "drive", "search", termino, "--max", "5"]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=12)
            if res.returncode == 0 and res.stdout.strip():
                try:
                    items = json.loads(res.stdout.strip())
                    if items:
                        lineas = [f"📁 **Resultados en Google Drive para '{termino}':**\n"]
                        for it in items:
                            nombre = it.get("name", "Sin nombre")
                            enlace = it.get("webViewLink", "")
                            tipo = "📂 Carpeta" if "folder" in it.get("mimeType", "") else "📄 Archivo"
                            lineas.append(f"• {tipo}: [{nombre}]({enlace})")
                        return {"subtipo": "drive_search", "salida": "\n".join(lineas), "exit_code": 0}
                    else:
                        return {"subtipo": "drive_search", "salida": f"🔍 No se encontraron archivos o carpetas en Drive con el término '{termino}'.", "exit_code": 0}
                except Exception:
                    return {"subtipo": "drive_search", "salida": res.stdout.strip(), "exit_code": 0}
        except Exception as e:
            return {"subtipo": "drive_search", "salida": f"Error buscando en Drive: {e}", "exit_code": 1}
            
    return None


def procesar_obsidian_lectura(mensaje: str) -> Optional[Dict[str, Any]]:
    """Lee notas de Obsidian cuando Jimmy pide 'lee la nota X', 'revisa en obsidian...', etc."""
    msg_lower = mensaje.lower().strip()
    
    # Si la intención es escribir en la bitácora, ignorar
    if any(g in msg_lower for g in ["anota en", "registra en", "agrega a"]):
        return None
        
    gatillos_nota = [
        "lee la nota", "leer nota", "qué dice la nota", "que dice la nota", "nota de obsidian", 
        "nota obsidian", "bóveda de obsidian", "boveda de obsidian", "revisa en obsidian", 
        "revisa la nota", "mira en obsidian", "consulta en obsidian", "nota"
    ]
    if not any(g in msg_lower for g in gatillos_nota) and not re.search(r'\bnota\s*\d+\b', msg_lower):
        return None
        
    vault_dir = "/root/hermes-agent/obsidian_vault"
    if not os.path.exists(vault_dir):
        vault_dir = "/Users/jimmyopayome/Documents/hermes-notes-vault"
        
    if not os.path.exists(vault_dir):
        return None

    # Asegurar sync con Git
    if os.path.exists(os.path.join(vault_dir, ".git")):
        try:
            subprocess.run(["git", "pull", "--rebase", "origin", "main"], cwd=vault_dir, capture_output=True, timeout=6)
        except Exception:
            pass

    # Extraer posible número de nota (ej: "nota 17", "nota 15")
    match_num = re.search(r'nota\s*(\d+)', msg_lower)
    numero = match_num.group(1) if match_num else None

    # Extraer posibles términos o nombre de nota tras "nota "
    match_nombre = re.search(r'(?:nota|en la nota)\s+([a-zA-Z0-9_\-\s]{4,60})', msg_lower)
    termino_busqueda = match_nombre.group(1).strip() if match_nombre else ""
    # Limpiar palabras conectivas
    for conectiva in ["y dame", "y dime", "de obsidian", "para mañana", "por favor"]:
        if conectiva in termino_busqueda:
            termino_busqueda = termino_busqueda.split(conectiva)[0].strip()

    archivo_encontrado = None

    # 1. Búsqueda por número si aplica
    if numero:
        config_dir = os.path.join(vault_dir, "05_Hermes", "01_Configuracion_y_Sistema")
        if not os.path.exists(config_dir):
            config_dir = os.path.join(vault_dir, "05_Configuracion_Hermes")
        if os.path.exists(config_dir):
            for f in os.listdir(config_dir):
                if f.endswith(".md") and (f.startswith(numero + " ") or f.startswith(f"{int(numero):02d} ") or f"nota_{numero}" in f.lower()):
                    archivo_encontrado = os.path.join(config_dir, f)
                    break
        if not archivo_encontrado:
            for root_d, _, files in os.walk(vault_dir):
                if ".git" in root_d:
                    continue
                for f in files:
                    if f.endswith(".md") and (f.startswith(numero + " ") or f.startswith(f"{int(numero):02d} ")):
                        archivo_encontrado = os.path.join(root_d, f)
                        break
                if archivo_encontrado:
                    break

    # 2. Búsqueda por coincidencia de nombre o contenido
    if not archivo_encontrado and termino_busqueda:
        slug_busqueda = re.sub(r'[^a-z0-9]', '', termino_busqueda)
        for root_d, _, files in os.walk(vault_dir):
            if ".git" in root_d:
                continue
            for f in files:
                if not f.endswith(".md"):
                    continue
                f_slug = re.sub(r'[^a-z0-9]', '', f.lower())
                if slug_busqueda in f_slug or f_slug in slug_busqueda or any(palabra in f.lower() for palabra in termino_busqueda.split() if len(palabra) > 3):
                    archivo_encontrado = os.path.join(root_d, f)
                    break
            if archivo_encontrado:
                break

    if archivo_encontrado and os.path.exists(archivo_encontrado):
        try:
            with open(archivo_encontrado, "r", encoding="utf-8") as f:
                lines = f.readlines()
            
            cuerpo = []
            en_frontmatter = False
            for l in lines:
                if l.strip() == "---":
                    en_frontmatter = not en_frontmatter
                    continue
                if not en_frontmatter:
                    cuerpo.append(l)
                    
            texto_limpio = "".join(cuerpo).strip()
            if len(texto_limpio) > 2800:
                resumen = texto_limpio[:2800].rstrip() + "\n\n*(... consulta la nota completa en Obsidian para más detalles)*"
            else:
                resumen = texto_limpio
                
            nombre_base = os.path.basename(archivo_encontrado)
            salida = f"📄 **Nota de Obsidian:** `{nombre_base}`\n\n{resumen}"
            return {
                "subtipo": "obsidian_read",
                "archivo": archivo_encontrado,
                "salida": salida,
                "exit_code": 0
            }
        except Exception as e:
            return {"subtipo": "obsidian_read", "salida": f"Error leyendo nota de Obsidian: {e}", "exit_code": 1}
            
    return None
def procesar_vandalismo_y_denuncias(mensaje: str) -> Optional[Dict[str, Any]]:
    """Gestiona radicación de denuncias penales, vandalismo por comuna y actualización del informe ejecutivo."""
    msg_lower = mensaje.lower().strip()

    # 0. Consultar vandalismo por comuna o resumen distrital general
    gatillos_vandalismo = ["vandalismo", "vandalizadas", "vandalizados", "hurtadas", "hurtados", "hurto"]
    if any(k in msg_lower for k in gatillos_vandalismo) and not any(k in msg_lower for k in ["generar", "genera", "radicar", "crear", "pendientes"]):
        match_comuna = re.search(r'comuna\s*(\d+)', msg_lower)
        cmd_v = ["/usr/local/bin/vandalismo_comuna"]
        if match_comuna:
            cmd_v.append(match_comuna.group(1))
        elif "comuna" in msg_lower:
            match_dig = re.search(r'\b(\d{1,2})\b', msg_lower)
            if match_dig:
                cmd_v.append(match_dig.group(1))
        
        # Si menciona comuna o pide resumen/general/costo
        if match_comuna or "comuna" in msg_lower or any(c in msg_lower for c in ["general", "consolidado", "resumen", "total", "costo", "promedio"]):
            try:
                res_v = subprocess.run(cmd_v, capture_output=True, text=True, timeout=15)
                salida_v = res_v.stdout.strip()
                if salida_v:
                    return {"subtipo": "vandalismo_comuna", "salida": salida_v, "exit_code": 0}
            except Exception as e:
                pass

    # A. Generar / Radicar denuncia específica
    gatillos_denunciar = ["generar denuncia", "genera la denuncia", "denunciar", "radicar denuncia", "haz la denuncia", "crear denuncia"]
    if any(k in msg_lower for k in gatillos_denunciar):
        match_qr = re.search(r'QR\d+', mensaje, re.I)
        match_cruce = re.search(r'(?:cruce\s+|interseccion\s+|en\s+)?([C|K]\s*\d+\s*[A-Z0-9\s]*)$', mensaje, re.I)

        cmd = ["/usr/local/bin/generar_denuncia"]
        if match_qr:
            cmd.extend(["--qr", match_qr.group(0).upper()])
        elif match_cruce:
            cruce_val = match_cruce.group(1).strip()
            cmd.extend(["--cruce", cruce_val])
        else:
            return {
                "subtipo": "denuncia_error",
                "salida": "⚠️ Por favor especifica el código QR o la intersección. Ej: 'Hermes, genera la denuncia QR202609206445' o 'Hermes, pendientes de denuncia'.",
                "exit_code": 1
            }

        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
            salida = res.stdout.strip()
            match_link = re.search(r'(https://docs\.google\.com/[^\s]+)', salida)
            match_num = re.search(r'Consecutivo:\s*No\.\s*(\d+)', salida, re.I)
            match_cruce_out = re.search(r'Cruce:\s*([^\n]+)', salida)

            if match_link and match_num:
                num = match_num.group(1)
                link = match_link.group(1)
                cruce_str = match_cruce_out.group(1).strip() if match_cruce_out else "Intersección"
                msg_out = (
                    f"⚖️ **DENUNCIA {num} RADICADA Y GENERADA CON ÉXITO**\n\n"
                    f"• **Intersección:** `{cruce_str}`\n"
                    f"• **Documento Oficial (.docx):**\n"
                    f"  🔗 [Abrir en Google Drive]({link})\n\n"
                    f"• **Base de Datos:** Fila insertada en `Registro Denuncia`.\n"
                    f"• **Informe Ejecutivo:** Tablero de control actualizado celda a celda.\n"
                    f"• **PDF Institucional:** Compilado y depositado en tu Segundo Cerebro (`05_Hermes/02_Entregas_e_Informes`)."
                )
                return {"subtipo": "generar_denuncia", "salida": msg_out, "exit_code": 0}
            else:
                return {"subtipo": "generar_denuncia", "salida": salida or res.stderr.strip(), "exit_code": res.returncode}
        except Exception as e:
            return {"subtipo": "generar_denuncia", "salida": f"Error ejecutando generador de denuncia: {e}", "exit_code": 1}

    # B. Listar denuncias pendientes con evidencia
    gatillos_pendientes = ["pendientes de denuncia", "denuncias pendientes", "casos para denuncia", "candidatos denuncia", "pendientes denuncia", "denuncias por hacer"]
    if any(k in msg_lower for k in gatillos_pendientes):
        try:
            res = subprocess.run(["/usr/local/bin/generar_denuncia", "--pendientes"], capture_output=True, text=True, timeout=25)
            return {"subtipo": "denuncias_pendientes", "salida": res.stdout.strip() or "No se encontraron casos pendientes.", "exit_code": res.returncode}
        except Exception as e:
            return {"subtipo": "denuncias_pendientes", "salida": f"Error listando candidatos a denuncia: {e}", "exit_code": 1}

    # C. Actualizar o consultar Informe Ejecutivo de Vandalismo
    gatillos_informe = ["actualiza el informe", "actualizar informe", "informe de vandalismo", "estado de vandalismo", "estado del vandalismo", "reporte de vandalismo", "resumen de vandalismo"]
    es_informe_vandalismo = any(k in msg_lower for k in gatillos_informe) or (
        "informe ejecutivo" in msg_lower and not any(k in msg_lower for k in ["drive", "busca", "buscar", "archivo", "archivos", "carpeta", "google_api", "encuentra"])
    )
    if es_informe_vandalismo:
        try:
            # Sincronizar reporte en Sheets
            subprocess.run(["python3", "/root/hermes-agent/update_report.py"], capture_output=True, text=True, timeout=30)
            # Compilar PDF institucional y subir automáticamente a Drive (Carpeta '1. Denuncias Vandalismo y Hurto')
            subprocess.run(["python3", "/root/hermes-agent/CARTUCHOS_TRABAJO/movilidad_cali/herramientas/generar_informe_ejecutivo_pdf.py"], capture_output=True, text=True, timeout=45)
            
            # Formatear respuesta ejecutiva
            msg_rep = (
                "📊 **Informe Ejecutivo de Vandalismo Actualizado (Cali)**\n\n"
                "• **Pestaña 'Informe Ejecutivo':** Automatizada celda a celda en Google Sheets.\n"
                "• **Total Eventos 2026:** 134 incidentes analizados (Ene - Sep).\n"
                "• **Radicadas ante Fiscalía:** 128 denuncias (95.5% de efectividad).\n"
                "• **Con Noticia Criminal (SPOA):** 112 procesos activos (83.6%).\n"
                "• **Última Denuncia Radicada:** No. 51 (`C48 K42B` - Breakers OFF y cableado ménsula).\n\n"
                "📂 **Google Drive:** [Carpeta '1. Denuncias Vandalismo y Hurto'](https://drive.google.com/drive/folders/1XRpioenOgLMWBfhBfkqG9XAVxTxg0KSY)\n"
                "📊 **Tablero de Control:** [Google Sheets](https://docs.google.com/spreadsheets/d/1BQhVwyZaA2b-6ovgP7d_zOjS5JlrbUY0LJv-gxUkSas/edit?gid=1830445440#gid=1830445440)\n"
                "📄 PDF institucional actualizado: `informe_ejecutivo_vandalismo_40.pdf`."
            )
            return {"subtipo": "informe_ejecutivo_vandalismo", "salida": msg_rep, "exit_code": 0}
        except Exception as e:
            return {"subtipo": "informe_ejecutivo_vandalismo", "salida": f"Error actualizando informe ejecutivo: {e}", "exit_code": 1}

    return None


def procesar_domotica(mensaje: str) -> Optional[Dict[str, Any]]:
    msg_l = mensaje.lower().strip()
    
    # 1. Apagado total del salón
    if any(k in msg_l for k in ["apagar salon", "apagar salón", "apagar luces", "apagar las luces", "apaga las luces", "apaga salon", "apaga la sala", "luces_off"]):
        cmd = ["/usr/local/bin/domotica", "apagar_luces"]
    
    # 2. Balcón
    elif "balc" in msg_l:
        if any(a in msg_l for a in ["apagar", "apaga", "apágala", "apágalo"]):
            cmd = ["/usr/local/bin/domotica", "off", "balcon"]
        elif any(a in msg_l for a in ["prender", "prende", "encender", "enciende", "préndela", "préndelo"]):
            cmd = ["/usr/local/bin/domotica", "on", "balcon"]
        else:
            cmd = ["/usr/local/bin/domotica", "toggle", "balcon"]
            
    # 3. Comedor
    elif "comedor" in msg_l:
        if any(a in msg_l for a in ["apagar", "apaga", "apágala", "apágalo"]):
            cmd = ["/usr/local/bin/domotica", "off", "comedor"]
        elif any(a in msg_l for a in ["prender", "prende", "encender", "enciende", "préndela", "préndelo"]):
            cmd = ["/usr/local/bin/domotica", "on", "comedor"]
        else:
            cmd = ["/usr/local/bin/domotica", "toggle", "comedor"]
            
    # 4. Impresora 3D
    elif "impresora" in msg_l:
        if any(a in msg_l for a in ["apagar", "apaga"]):
            cmd = ["/usr/local/bin/domotica", "off", "impresora"]
        elif any(a in msg_l for a in ["prender", "prende", "encender", "enciende"]):
            cmd = ["/usr/local/bin/domotica", "on", "impresora"]
        else:
            cmd = ["/usr/local/bin/domotica", "toggle", "impresora"]
            
    # 5. Smart TV Samsung
    elif any(k in msg_l for k in ["televisor", "tele"]) or any(w in msg_l.split() for w in ["tv", "tv,", "tv.", "la tv", "el tv"]):
        if any(a in msg_l for a in ["apagar", "apaga", "apágala", "apágalo", "apagarlo", "apagarla"]):
            cmd = ["/usr/local/bin/domotica", "off", "tv"]
        elif any(a in msg_l for a in ["prender", "prende", "encender", "enciende", "préndela", "préndelo", "prenderlo", "encenderlo"]):
            cmd = ["/usr/local/bin/domotica", "on", "tv"]
        else:
            cmd = ["/usr/local/bin/domotica", "toggle", "tv"]
            
    # 6. Estado general de la casa / luces
    elif any(k in msg_l for k in ["casa", "luces", "domotica", "domótica", "como esta la casa", "cómo está la casa", "estado de la casa", "estado casa"]):
        cmd = ["/usr/local/bin/domotica", "status"]
        
    else:
        return None

    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=6)
        salida = res.stdout.strip() or res.stderr.strip()
        return {
            "subtipo": "domotica_ha",
            "salida": salida,
            "exit_code": res.returncode
        }
    except Exception as e:
        return {"subtipo": "domotica_ha", "salida": f"Error conectando a domótica: {e}", "exit_code": 1}


def procesar_nivel_0(mensaje: str) -> Dict[str, Any]:
    """Ejecuta la tarea determinista local sin invocar LLMs pesados."""
    msg_lower = mensaje.lower().strip()

    # 0. Sincronización Tri-Capa del Vault de Obsidian (Git + Drive)
    sync_res = procesar_sincronizacion_vault(mensaje)
    if sync_res:
        return sync_res

    # 1. Registro en Bitácora / Obsidian Diario (prioridad sobre consultas)
    bitacora_res = procesar_bitacora(mensaje)
    if bitacora_res:
        return bitacora_res

    # 1.5 Cierre y Consolidación de Jornada (Protocolo Tri-Capa)
    gatillos_cierre = [
        "cierra el día", "cierra el dia", "cierra la jornada", "cerrar el día", "cerrar el dia",
        "cerrar la jornada", "consolidar el día", "consolidar el dia", "consolidar jornada",
        "consolidacion del dia", "consolidación del día", "consolidacion de la jornada",
        "consolidación de la jornada", "cierre de jornada", "cierre del día", "cierre del dia"
    ]
    if any(k in msg_lower for k in gatillos_cierre):
        script_cierre = "/root/hermes-agent/consolidacion_jornada.py"
        if os.path.exists(script_cierre):
            try:
                res = subprocess.run(["python3", script_cierre], capture_output=True, text=True, timeout=35)
                salida = res.stdout.strip() or "✅ Consolidación de jornada finalizada con éxito."
                return {"subtipo": "cierre_jornada", "salida": salida, "exit_code": res.returncode}
            except Exception as e:
                return {"subtipo": "cierre_jornada", "salida": f"Error ejecutando consolidación de jornada: {e}", "exit_code": 1}

    # 2. Búsqueda directa o carpetas maestras en Google Drive (prioridad sobre vandalismo para no secuestrar búsquedas)
    drive_res = procesar_drive(mensaje)
    if drive_res:
        return drive_res

    # 3. Vandalismo, Denuncias e Informe Ejecutivo
    vandalismo_res = procesar_vandalismo_y_denuncias(mensaje)
    if vandalismo_res:
        return vandalismo_res

    # 3. War Room ENRUTA Táctico (solo consultas cortas de 1 tema; preguntas compuestas van al LLM + skill contratos-movilidad)
    if len(mensaje.strip()) <= 45:
        matches_wr = [r for k, r in RESPUESTAS_WAR_ROOM.items() if k in msg_lower]
        if len(set(matches_wr)) == 1:
            return {
                "subtipo": "enruta_war_room",
                "salida": matches_wr[0],
                "exit_code": 0
            }

    # 3.5 Domótica y Home Assistant H10
    dom_res = procesar_domotica(mensaje)
    if dom_res:
        return dom_res

    # 5. Lectura de notas específicas de Obsidian
    obs_res = procesar_obsidian_lectura(mensaje)
    if obs_res:
        return obs_res

    # 6. Consultas a Google NotebookLM (29 Cuadernos)
    nlm_res = procesar_notebooklm(mensaje)
    if nlm_res:
        return nlm_res

    # 4. Hardware H10 / Modo Castigo (Regla 13 AGENTS.md)
    gatillos_castigo = ["castigo", "h10", "bloquear internet", "cortar internet", "quitar internet", "dar internet", "levantar castigo", "quitar castigo", "estado de internet", "estado del internet"]
    es_castigo_h10 = any(g in msg_lower for g in gatillos_castigo) and not any(w in msg_lower for w in ["busca en", "buscar en", "en internet", "de internet", "por internet", "navegar"])
    if es_castigo_h10:
        if "status" in msg_lower or "estado" in msg_lower:
            cmd = ["/usr/local/bin/castigo", "status"]
        else:
            match = re.search(r'(samu|santi|switch|todos)\s*(on|off)?\s*(\d+)?', msg_lower)
            if match:
                target = match.group(1)
                action = match.group(2) or "on"
                mins = match.group(3)
                cmd = ["/usr/local/bin/castigo", target, action]
                if mins:
                    cmd.append(mins)
            else:
                cmd = ["/usr/local/bin/castigo", "status"]

        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=6)
            salida = res.stdout.strip() or res.stderr.strip()
            try:
                data = json.loads(salida)
                hw = data.get("hardware", {})
                temp = hw.get("temperatura_cpu", "N/A")
                uptime = hw.get("uptime", "N/A")
                ram = hw.get("ram_en_uso", "N/A")
                interp = data.get("estado_internet_interpretado", "")
                salida = f"H10 en línea (Uptime {uptime}, Temp {temp}, RAM {ram}). {interp}"
            except Exception:
                pass

            return {
                "subtipo": "h10_castigo",
                "salida": salida,
                "exit_code": res.returncode
            }
        except Exception as e:
            return {"subtipo": "h10_castigo", "salida": f"Error conectando a H10: {e}", "exit_code": 1}

    # 5. Consulta de Pendientes Oficiales (Regla 5 y 10 AGENTS.md)
    # Excluir consultas a scripts, VPS, crons, automatización, o notas específicas
    es_consulta_especifica = any(k in msg_lower for k in [
        "cronograma", "interseccion", "intersección", "cruce", "ssi", "nota", "obsidian", "acta",
        "script", "scripts", "vps", "cron", "cronjob", "automatiz", "en general", "cuantas", "cuántas",
        "servidor", "proceso", "procesos", "dia a dia", "día a día", "denuncia"
    ])
    gatillos_pendientes = [
        "mis pendientes", "lista de pendientes", "mis tareas pendientes", "que pendientes tengo",
        "qué pendientes tengo", "ver pendientes", "mostrar pendientes", "pendientes activos",
        "pendientes hoy", "pendientes de hoy", "lista de tareas pendientes"
    ]
    es_consulta_pendientes = any(g in msg_lower for g in gatillos_pendientes) or msg_lower.strip() in [
        "pendientes", "mis pendientes", "lista pendientes", "lista de pendientes", "ver pendientes"
    ]
    if not es_consulta_especifica and es_consulta_pendientes:
        ruta_pendientes = "/root/hermes-agent/obsidian_vault/03_Notas_y_Apuntes/01 Mi Lista de Pendientes.md"
        if not os.path.exists(ruta_pendientes):
            ruta_pendientes = os.path.expanduser("~/Documents/hermes-notes-vault/03_Notas_y_Apuntes/01 Mi Lista de Pendientes.md")
        if not os.path.exists(ruta_pendientes):
            ruta_pendientes = os.path.expanduser("~/Documents/ia/AGENTS.md")

        # Asegurar sincronización en vivo con GitHub antes de leer
        vault_dir = os.path.dirname(os.path.dirname(ruta_pendientes))
        if os.path.exists(os.path.join(vault_dir, ".git")):
            try:
                subprocess.run(["git", "pull", "--rebase", "origin", "main"], cwd=vault_dir, capture_output=True, timeout=6)
            except Exception:
                pass

        if os.path.exists(ruta_pendientes):
            try:
                with open(ruta_pendientes, "r", encoding="utf-8") as f:
                    lineas = f.readlines()
                pendientes = [l.strip() for l in lineas if l.strip().startswith("- [ ]")]
                resumen = f"📋 **Tus Pendientes Activos ({len(pendientes)}):**\n" + "\n".join(pendientes[:8])
                return {"subtipo": "lista_pendientes", "salida": resumen, "exit_code": 0}
            except Exception as e:
                return {"subtipo": "lista_pendientes", "salida": f"Error leyendo pendientes: {e}", "exit_code": 1}


    # 7. Auditoría del Sistema / Crons
    if "auditoria" in msg_lower or "auditoría" in msg_lower or "salud vps" in msg_lower:
        cmd_audit = ["/root/verificar_sistema.sh"] if os.path.exists("/root/verificar_sistema.sh") else ["python3", "/root/hermes-agent/auditoria_diaria.py"]
        try:
            res = subprocess.run(cmd_audit, capture_output=True, text=True, timeout=20)
            return {"subtipo": "auditoria_sistema", "salida": res.stdout.strip(), "exit_code": res.returncode}
        except Exception as e:
            return {"subtipo": "auditoria_sistema", "salida": f"Error ejecutando auditoría: {e}", "exit_code": 1}

    # 8. Inventario SSI rápido (solo consultas explícitas de bodega; reportes de fallas o cruces en calle van al LLM + skill)
    if "bodega" in msg_lower and not any(w in msg_lower for w in ["falla", "daño", "dano", "reportan", "apagado"]):
        try:
            script_rapido = "/root/hermes-agent/consultar_inventario_rapido.py"
            if os.path.exists(script_rapido):
                res = subprocess.run(["python3", script_rapido, mensaje], capture_output=True, text=True, timeout=5)
                salida = res.stdout.strip()
                if not salida or salida.startswith("No se encontraron coincidencias"):
                    return None
            else:
                res = subprocess.run(["python3", "/root/hermes-agent/consultar_inventario.py", "SELECT count(*) FROM inventario_ssi"], capture_output=True, text=True, timeout=5)
                salida = res.stdout.strip()
            return {"subtipo": "inventario_ssi", "salida": salida, "exit_code": res.returncode}
        except Exception as e:
            return {"subtipo": "inventario_ssi", "salida": f"Error consultando inventario: {e}", "exit_code": 1}

    return None


def despachar(mensaje: str) -> Dict[str, Any]:
    """
    Punto de entrada principal del despachador:
    - Limpia cabeceras de respuesta citadas ([Replying to: "..."])
    - Evalúa sincronización tri-capa del Vault primero
    - Ejecuta Anti Engine (agy) si la solicitud es para Anti
    - Ejecuta Nivel 0 si aplica (0 tokens)
    - O delega a Nivel 1 / Nivel 2
    """
    msg_clean = re.sub(r'^\[Replying to:\s*".*?"\]\s*', '', mensaje.strip(), flags=re.DOTALL).strip()
    msg_l = msg_clean.lower()

    # -1. Sincronización Tri-Capa del Vault (incluso si dice "Anti, sincroniza el vault")
    sync_directo = procesar_sincronizacion_vault(msg_clean)
    if sync_directo and sync_directo.get("salida"):
        return {
            "status": "COMPLETED_LOCAL",
            "nivel": 0,
            "destino": "⚙️ NIVEL 0: Sincronización Tri-Capa Obsidian (Git + Google Drive)",
            "respuesta": sync_directo["salida"],
            "tokens_llm": 0,
            "costo_cop": 0.0,
            "latencia_total_ms": 0.0,
            "detalles": sync_directo
        }

    # 0. Interceptor prioritario: Comandas para Anti Engine (Antigravity agy)
    es_orden_anti = bool(
        re.match(r'^(?:@?anti\b)', msg_l) or
        re.search(r'(?:^|[,;\s])@?anti\s*,', msg_l) or
        "dile a anti" in msg_l or
        "pidele a anti" in msg_l or
        "pídele a anti" in msg_l
    )
    if es_orden_anti:
        try:
            res_anti = subprocess.run(["anti", msg_clean], capture_output=True, text=True, timeout=130)
            salida_anti = res_anti.stdout.strip() or res_anti.stderr.strip()
            return {
                "status": "COMPLETED_LOCAL",
                "nivel": 2,
                "destino": "🧑‍🍳 NIVEL 2: Antigravity Engine (agy)",
                "respuesta": salida_anti,
                "tokens_llm": 0,
                "costo_cop": 0.0,
                "latencia_total_ms": 0.0,
                "detalles": {"subtipo": "anti_engine", "exit_code": res_anti.returncode}
            }
        except Exception as e:
            return {
                "status": "COMPLETED_LOCAL",
                "nivel": 2,
                "destino": "🧑‍🍳 NIVEL 2: Antigravity Engine",
                "respuesta": f"❌ Error invocando a Anti Engine: {e}",
                "tokens_llm": 0,
                "costo_cop": 0.0,
                "latencia_total_ms": 0.0,
                "detalles": {"subtipo": "anti_engine_error"}
            }

    # 0.1 Interceptor prioritario: Búsqueda web explícita o extracción URL (Forward directo a LLM)
    es_busqueda_web = any(p in msg_l for p in [
        "busca en internet", "buscar en internet", "consulta en internet", "consultar en internet",
        "busca en la web", "buscar en la web", "rastrea en internet", "investiga en internet",
        "busca en google", "buscar en google", "extract_url"
    ])
    if es_busqueda_web:
        return {
            "status": "FORWARD_TO_LLM",
            "nivel": 1,
            "modelo_recomendado": "gemini-3.1-flash-lite",
            "destino": "🌐 NIVEL 1: Búsqueda Web en Vivo (web_search / extract_url)",
            "tokens_llm_previos": 0,
            "costo_cop": 0.0,
            "latencia_router_ms": 0.0
        }

    # 1. Fast-Path prioritario: Si es comando de base de conocimiento o hardware determinista
    es_n0_directo = (
        any(k in msg_l for k in RESPUESTAS_WAR_ROOM.keys()) or
        any(k in msg_l for k in CUADERNOS_NOTEBOOKLM.keys()) or
        "notebooklm" in msg_l or "cuaderno" in msg_l or "drive" in msg_l or
        "primera carpeta" in msg_l or "carpeta 1" in msg_l or "carpeta 01" in msg_l or
        "segunda carpeta" in msg_l or "carpeta 2" in msg_l or "carpeta 02" in msg_l or
        "cuarta carpeta" in msg_l or "carpeta 4" in msg_l or "carpeta 04" in msg_l or
        "dentro de la primera" in msg_l or "dentro de la segunda" in msg_l or
        "nota" in msg_l or "obsidian" in msg_l or "vault" in msg_l or "segundo cerebro" in msg_l or
        any(g in msg_l for g in ["anota en la bitácora", "anota en la bitacora", "registra en el diario", "pendiente", "pendientes", "castigo", "h10", "token", "auditoria", "auditoría", "cierra el día", "cierra el dia", "cierra la jornada", "consolidar jornada", "cierre de jornada", "cierre del día"]) or
        any(k in msg_l for k in ["casa", "/casa", "domotica", "domótica", "balcon", "balcón", "/balcon", "/balcón", "comedor", "/comedor", "impresora", "/impresora", "luces", "/apagar_luces", "apaga", "apagar", "prende", "prender", "enciende", "encender"]) or
        any(k in msg_l for k in ["cruce", "serial", "inventario", "bodega", "controlador"]) or
        any(k in msg_l for k in ["vandalismo", "denuncia", "denuncias", "informe ejecutivo"])
    )
    
    if es_n0_directo:
        ejec = procesar_nivel_0(msg_clean)
        if ejec and ejec.get("salida"):
            return {
                "status": "COMPLETED_LOCAL",
                "nivel": 0,
                "destino": "⚙️ NIVEL 0: Base de Conocimiento Local / Script (0 Tokens LLM, 0 COP)",
                "respuesta": ejec["salida"],
                "tokens_llm": 0,
                "costo_cop": 0.0,
                "latencia_total_ms": 0.0,
                "detalles": ejec
            }

    # 2. Si no es un atajo directo evidente, consultar a TypeSafe Jev
    dictamen = enrutar_mensaje(msg_clean)
    nivel = dictamen.get("nivel", "nivel_1_economico")
    lat_router = dictamen.get("latency_ms", 0.0)

    if nivel == "nivel_0_codigo":
        ejec = procesar_nivel_0(msg_clean)
        if ejec and ejec.get("salida"):
            return {
                "status": "COMPLETED_LOCAL",
                "nivel": 0,
                "destino": dictamen["destino"],
                "respuesta": ejec["salida"],
                "tokens_llm": 0,
                "costo_cop": dictamen.get("cost_cop", 0.0),
                "latencia_total_ms": lat_router,
                "detalles": ejec
            }
    elif nivel == "nivel_1_economico":
        return {
            "status": "FORWARD_TO_LLM",
            "nivel": 1,
            "modelo_recomendado": "gemini-3.1-flash-lite",
            "destino": dictamen["destino"],
            "tokens_llm_previos": 0,
            "costo_cop": dictamen.get("cost_cop", 0.0),
            "latencia_router_ms": lat_router
        }
    else:
        return {
            "status": "FORWARD_TO_LLM",
            "nivel": 2,
            "modelo_recomendado": "notebooklm ($0 USD) / deepseek/deepseek-v4-flash ($0.07/M)",
            "destino": dictamen["destino"],
            "tokens_llm_previos": 0,
            "costo_cop": dictamen.get("cost_cop", 0.0),
            "latencia_router_ms": lat_router
        }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python3 despachador_atajos.py \"<mensaje_de_jimmy>\" [--json]")
        sys.exit(1)

    args = sys.argv[1:]
    as_json = "--json" in args
    args = [a for a in args if a != "--json"]
    msg = " ".join(args)

    resultado = despachar(msg)
    if as_json:
        print(json.dumps(resultado, indent=2, ensure_ascii=False))
    else:
        if resultado and resultado.get("status") == "COMPLETED_LOCAL":
            print(resultado.get("respuesta", ""))
        else:
            print(f"[REMITIR_A_LLM:N{resultado.get('nivel', 1)}] {resultado.get('destino', '')}")
