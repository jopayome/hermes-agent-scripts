#!/usr/bin/env python3
"""
🚀 Ejecutor de Curación Quirúrgica en Google Drive
Materializa las 5 Carpetas Maestras en Mi Unidad > 01_MOVILIDAD_CALI_2026
según el dictamen de TypeSafe Jev.
"""

import sys
import time
sys.path.append('/root/.hermes/skills/productivity/google-workspace/scripts')
from google_api import build_service

PARENT_MOVILIDAD_ID = "11nt6-eNXufUPXPCp6XaJAQxeKydhZan_"

def ejecutar_curacion():
    service = build_service('drive', 'v3')
    print("=== INICIANDO MATERIALIZACIÓN DE LAS 5 CARPETAS MAESTRAS ===")

    # -------------------------------------------------------------
    # 1. CARPETA 01_CONTRATO_ENRUTA_1668
    # -------------------------------------------------------------
    print("\n[1/5] Configurando 01_CONTRATO_ENRUTA_1668...")
    enruta_folder_id = "1AUJkji35qdxVP7lnXRmR-Gk8y0vZwazW"
    # Renombrar 06_Contrato_EnRuta a 01_CONTRATO_ENRUTA_1668
    try:
        service.files().update(
            fileId=enruta_folder_id,
            body={"name": "01_CONTRATO_ENRUTA_1668"},
            supportsAllDrives=True
        ).execute()
        print(" -> Carpeta renombrada a '01_CONTRATO_ENRUTA_1668'")
    except Exception as e:
        print(f" -> Error al renombrar carpeta EnRuta: {e}")

    # Copiar Excel de respuestas de precios unitarios
    precio_file_id = "1Wfe627z2fOBujx3D2rBl2syO2GK1AfIm"
    try:
        copy_res = service.files().copy(
            fileId=precio_file_id,
            body={
                "name": "Listado de precios unitarios - Bolsa Mantenimiento Semaforizacion Cali - RESPUESTA.xlsx",
                "parents": [enruta_folder_id]
            },
            supportsAllDrives=True
        ).execute()
        print(f" -> Copiado Excel oficial de precios unitarios (ID copia: {copy_res.get('id')})")
    except Exception as e:
        print(f" -> Error al copiar Excel de precios: {e}")

    # -------------------------------------------------------------
    # 2. CARPETA 02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO
    # -------------------------------------------------------------
    print("\n[2/5] Configurando 02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO...")
    ssi_folder_id = "1aZRKDIH3cfir0Zi2xJ3Zqb6jxNgcUpRl"
    try:
        service.files().update(
            fileId=ssi_folder_id,
            body={"name": "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"},
            supportsAllDrives=True
        ).execute()
        print(" -> Carpeta renombrada a '02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO'")
    except Exception as e:
        print(f" -> Error al renombrar carpeta SSI: {e}")

    # Mover archivos sueltos de la raíz hacia 02_SEMAFORIZACION
    archivos_sueltos = [
        {"id": "1w1c4Gp5DBQaiiFmZKi_d4DQaMdBDtQYH6swP5amXcRY", "name": "Matriz Inventario fisico SSI"},
        {"id": "18rYp6pNC3ESUB4ycPk9QED4LIK4Daml8K-ul50-0NAE", "name": "Inventario Equipos Controladores"},
        {"id": "1oiCUhg8_pZCipRN0ZSSkEIWvW2pmqmpEIUWv0NVgenI", "name": "Plantilla denuncias 2026"}
    ]
    for af in archivos_sueltos:
        try:
            service.files().update(
                fileId=af["id"],
                addParents=ssi_folder_id,
                removeParents=PARENT_MOVILIDAD_ID,
                supportsAllDrives=True
            ).execute()
            print(f" -> Movido '{af['name']}' hacia 02_SEMAFORIZACION")
        except Exception as e:
            print(f" -> Error moviendo '{af['name']}': {e}")

    # Acceso directo a carpeta 2026 - SERIALES
    seriales_id = "1FawOpn3gjZbTBTu6bCeBI1v95sJDnl1J"
    try:
        service.files().create(
            body={
                "name": "2026 - SERIALES (Acceso Directo Oficial)",
                "mimeType": "application/vnd.google-apps.shortcut",
                "parents": [ssi_folder_id],
                "shortcutDetails": {"targetId": seriales_id}
            },
            supportsAllDrives=True
        ).execute()
        print(" -> Creado acceso directo a '2026 - SERIALES'")
    except Exception as e:
        print(f" -> Error al vincular seriales: {e}")

    # -------------------------------------------------------------
    # 3. CARPETA 03_CENTRALES_DE_TRAFICO_Y_SISTEMAS
    # -------------------------------------------------------------
    print("\n[3/5] Creando y consolidando 03_CENTRALES_DE_TRAFICO_Y_SISTEMAS...")
    centrales_folder_id = None
    try:
        res = service.files().create(
            body={
                "name": "03_CENTRALES_DE_TRAFICO_Y_SISTEMAS",
                "mimeType": "application/vnd.google-apps.folder",
                "parents": [PARENT_MOVILIDAD_ID]
            },
            supportsAllDrives=True,
            fields="id"
        ).execute()
        centrales_folder_id = res.get("id")
        print(f" -> Creada carpeta '03_CENTRALES_DE_TRAFICO_Y_SISTEMAS' (ID: {centrales_folder_id})")
    except Exception as e:
        print(f" -> Error creando carpeta centrales: {e}")

    if centrales_folder_id:
        # Mover RTS y SCALA - DOCUMENTACION adentro
        for fid, name in [("1oJxFTTxZcJuxiQE67jsEMwoDir5lJPDW", "RTS"), ("1kn8zL26arMSc5gYARDV9oBxiWmHxdnI7", "SCALA - DOCUMENTACION")]:
            try:
                service.files().update(
                    fileId=fid,
                    addParents=centrales_folder_id,
                    removeParents=PARENT_MOVILIDAD_ID,
                    supportsAllDrives=True
                ).execute()
                print(f" -> Movida carpeta '{name}' adentro de 03_CENTRALES")
            except Exception as e:
                print(f" -> Error moviendo '{name}': {e}")

        # Copiar Decreto 0662 y Topología
        for fid, fname in [("1x110ceWqTVeXES8E6tU02s5N_hIAmlJo", "Decreto 0662 de 2021 (Protocolo Abierto OCIT).pdf"),
                           ("1ApS0uwpZ5g_6kTB8AaxfpbAhRxvb7-tm", "TOPOLOGIA RED DEDICADA - PROPIA.pdf")]:
            try:
                service.files().copy(
                    fileId=fid,
                    body={"name": fname, "parents": [centrales_folder_id]},
                    supportsAllDrives=True
                ).execute()
                print(f" -> Copiado '{fname}'")
            except Exception as e:
                print(f" -> Error copiando '{fname}': {e}")

    # -------------------------------------------------------------
    # 4. CARPETA 04_PLANEAMIENTO_DE_TRAFICO
    # -------------------------------------------------------------
    print("\n[4/5] Creando 04_PLANEAMIENTO_DE_TRAFICO...")
    try:
        res = service.files().create(
            body={
                "name": "04_PLANEAMIENTO_DE_TRAFICO",
                "mimeType": "application/vnd.google-apps.folder",
                "parents": [PARENT_MOVILIDAD_ID]
            },
            supportsAllDrives=True,
            fields="id"
        ).execute()
        planeamiento_folder_id = res.get("id")
        print(f" -> Creada carpeta '04_PLANEAMIENTO_DE_TRAFICO' (ID: {planeamiento_folder_id})")
        print(" -> Nota: PROYECTO 100 excluido por instrucción explícita.")
    except Exception as e:
        print(f" -> Error creando carpeta planeamiento: {e}")

    # -------------------------------------------------------------
    # 5. CARPETA 05_ENTES_DE_CONTROL_Y_LIQUIDACIONES
    # -------------------------------------------------------------
    print("\n[5/5] Creando 05_ENTES_DE_CONTROL_Y_LIQUIDACIONES...")
    try:
        res = service.files().create(
            body={
                "name": "05_ENTES_DE_CONTROL_Y_LIQUIDACIONES",
                "mimeType": "application/vnd.google-apps.folder",
                "parents": [PARENT_MOVILIDAD_ID]
            },
            supportsAllDrives=True,
            fields="id"
        ).execute()
        entes_folder_id = res.get("id")
        print(f" -> Creada carpeta '05_ENTES_DE_CONTROL_Y_LIQUIDACIONES' (ID: {entes_folder_id})")

        # Accesos directos a Diagnóstico Liquidación Lotes 1 y 2 + 1 OCT CONTRALORIA
        items_control = [
            {"id": "1Hod3-I7v7-U5kVrErf3gAPP8WAPbzQj2", "name": "Diagnóstico Liquidación Contratos Lote 1 y 2 (CCD)"},
            {"id": "1BJ8wd7kmiEVb-FA_CxSOecKN-QeoogLl", "name": "1 OCT CONTRALORIA (Auditorías y Respuestas)"}
        ]
        for ic in items_control:
            try:
                service.files().create(
                    body={
                        "name": ic["name"],
                        "mimeType": "application/vnd.google-apps.shortcut",
                        "parents": [entes_folder_id],
                        "shortcutDetails": {"targetId": ic["id"]}
                    },
                    supportsAllDrives=True
                ).execute()
                print(f" -> Vinculado '{ic['name']}' como acceso directo")
            except Exception as e:
                print(f" -> Error vinculando '{ic['name']}': {e}")
    except Exception as e:
        print(f" -> Error creando carpeta entes de control: {e}")

    print("\n✅ ¡MATERIALIZACIÓN DE LAS 5 CARPETAS MAESTRAS COMPLETADA!")

if __name__ == '__main__':
    ejecutar_curacion()
