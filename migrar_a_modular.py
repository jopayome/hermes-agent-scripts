#!/usr/bin/env python3
"""
⚡ Script de Migración y Desacoplamiento Modular de Hermes Agent
Organiza /root/hermes-agent/ en CORE_PERMANENTE y CARTUCHOS_TRABAJO.
Crea enlaces simbólicos (symlinks) automáticos para 100% retrocompatibilidad.
"""

import os
import shutil
import subprocess

BASE_DIR = "/root/hermes-agent"

# Mapeo de archivos a sus nuevos destinos
MAPEO = {
    # 🧠 CORE: Orquestador (Jev + Fast-Path)
    "CORE_PERMANENTE/orquestador": [
        "jev_client.py",
        "jev_tool_guard.py",
        "jev_router.py",
        "despachador_atajos.py",
        "ejecutar_seguro.py",
        "test_jev_guard.py",
        "benchmark_100.py",
        "benchmark_100_mensajes.json",
        "benchmark_20_mensajes.json"
    ],
    # 🏠 CORE: Homelab & Vida Personal
    "CORE_PERMANENTE/homelab": [
        "gestor_castigo_h10.py",
        "gestor_salud.py",
        "salud_lifestyle.db",
        "registrar_diario.py",
        "backup_vault.sh",
        "crear_capsula.sh"
    ],
    # ⚙️ CORE: DevOps & Finanzas
    "CORE_PERMANENTE/devops": [
        "auditoria_diaria.py",
        "guardian_correo.py",
        "consultar_tokens.py",
        "consultar_consumo_gcp.py",
        "enviar_audio.py",
        "alerta_actualizacion_apple.py",
        "alerta_cierre_cuarentena_jev.py"
    ],
    # 🚦 CARTUCHO: Movilidad Cali 2026 (Herramientas)
    "CARTUCHOS_TRABAJO/movilidad_cali/herramientas": [
        "subir_evidencias.py",
        "consultar_inventario.py",
        "update_vandalism.py",
        "update_report.py",
        "backup_denuncias.py",
        "actualizar_denuncia_48.py",
        "generar_informe_ejecutivo_pdf.py",
        "generar_informe_cuota3.py",
        "generar_denuncia_test.py",
        "enviar_informe_semanal.py",
        "organizar_carpeta_98.py",
        "leer_pdf.py",
        "subir_foto_telegram.py",
        "google_tools.py"
    ],
    # 🗄️ CARTUCHO: Movilidad Cali 2026 (Data)
    "CARTUCHOS_TRABAJO/movilidad_cali/data": [
        "inventario_ssi.db",
        "activos_en_bodega_ssi.csv",
        "inventario_ssi_report.csv",
        "informe_ejecutivo_vandalismo_cali.html",
        "informe_ejecutivo_vandalismo_cali.pdf",
        "page2.pdf"
    ]
}

def migrar():
    print("🚀 Iniciando migración a Arquitectura Modular de Cartuchos...")
    
    # 1. Crear directorios
    dirs_to_create = [
        "CORE_PERMANENTE/orquestador",
        "CORE_PERMANENTE/homelab",
        "CORE_PERMANENTE/devops",
        "CARTUCHOS_TRABAJO/movilidad_cali/herramientas",
        "CARTUCHOS_TRABAJO/movilidad_cali/data",
        "CARTUCHOS_TRABAJO/movilidad_cali/contexto",
        "CARTUCHOS_TRABAJO/_plantilla_nuevo_cartucho/herramientas",
        "CARTUCHOS_TRABAJO/_plantilla_nuevo_cartucho/data",
        "CARTUCHOS_TRABAJO/_plantilla_nuevo_cartucho/contexto",
        "CARTUCHOS_ARCHIVADOS"
    ]
    
    for d in dirs_to_create:
        full_d = os.path.join(BASE_DIR, d)
        os.makedirs(full_d, exist_ok=True)
        print(f"📁 Directorio verificado: {d}")

    # 2. Mover archivos y crear symlinks
    migrados = 0
    for target_dir, files in MAPEO.items():
        dest_folder = os.path.join(BASE_DIR, target_dir)
        for fname in files:
            src_path = os.path.join(BASE_DIR, fname)
            dest_path = os.path.join(dest_folder, fname)
            
            if os.path.exists(src_path) and not os.path.islink(src_path):
                # Mover archivo real a la nueva ubicación
                shutil.move(src_path, dest_path)
                # Crear symlink en la raíz apuntando a la nueva ubicación
                os.symlink(dest_path, src_path)
                print(f"  ✅ {fname} ➔ {target_dir}/ (Symlink activo en raíz)")
                migrados += 1
            elif os.path.islink(src_path):
                print(f"  ℹ️ {fname} ya es un symlink, omitiendo.")
            else:
                print(f"  ⚠️ {fname} no encontrado en la raíz, omitiendo.")

    # 3. Crear MANIFIESTO.yaml para Movilidad Cali
    manifiesto_movilidad = """# Manifiesto Oficial de Cartucho
modulo: movilidad_cali
nombre: "Contrato 4152.010.26.1.946-2026 - Supervisión SSI Movilidad Cali"
estado: ACTIVO
fecha_activacion: 2026-09-26
contratista: "JIMMY OPAYOME"
supervisor: "GUSTAVO RACINES"
palabras_clave:
  - semaforos
  - cruces
  - inventario
  - ssi
  - vandalismo
  - enruta
  - 32p
  - contrato
  - evidencia
base_de_datos: data/inventario_ssi.db
drive_folder: "Evidencias 2026"
drive_folder_id: "16Y5D_lL4V5VnhAqK8nuklyWaNdmvM7js"
descripcion: "Gestión técnica contractual, seguimiento a 3.917 semáforos e informes de supervisión."
"""
    manifiesto_path = os.path.join(BASE_DIR, "CARTUCHOS_TRABAJO/movilidad_cali/MANIFIESTO.yaml")
    with open(manifiesto_path, "w", encoding="utf-8") as f:
        f.write(manifiesto_movilidad)
    print("📜 Manifiesto de Movilidad Cali creado.")

    # 4. Crear plantilla para futuros cartuchos
    plantilla_manifiesto = """# Plantilla para Nuevo Cartucho de Trabajo
modulo: nombre_del_modulo
nombre: "Nombre del Cliente o Proyecto"
estado: INACTIVO
fecha_activacion: YYYY-MM-DD
palabras_clave:
  - cliente
  - proyecto
  - tarea
base_de_datos: data/datos.db
drive_folder: "Carpeta Drive"
descripcion: "Propósito del módulo..."
"""
    plantilla_path = os.path.join(BASE_DIR, "CARTUCHOS_TRABAJO/_plantilla_nuevo_cartucho/MANIFIESTO.yaml")
    with open(plantilla_path, "w", encoding="utf-8") as f:
        f.write(plantilla_manifiesto)
    print("📜 Plantilla de cartucho creada.")

    print(f"\n🎉 Migración completada: {migrados} archivos organizados con cero roturas.")

if __name__ == "__main__":
    migrar()
