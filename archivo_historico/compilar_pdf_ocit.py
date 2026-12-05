#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
compilar_pdf_ocit.py
--------------------
Genera el PDF con formato ejecutivo institucional para el Análisis de Migración a Protocolos Abiertos OCIT.
Compila con Chromium headless y deposita en Obsidian Vault (05_Entregas_Hermes).
"""

import os
import sys
import subprocess
import shutil

VAULT_DIR = "/root/hermes-agent/obsidian_vault/05_Entregas_Hermes"
HTML_FILE = "/root/hermes-agent/analisis_ocit_temp.html"
PDF_FILE = os.path.join(VAULT_DIR, "Analisis_Ejecutivo_OCIT_Cali.pdf")

html_content = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Análisis Ejecutivo: Protocolos Abiertos OCIT en Cali</title>
<style>
    @page {
        size: A4 portrait;
        margin: 16mm 18mm 18mm 18mm;
        @bottom-right {
            content: "Página " counter(page) " de " counter(pages);
            font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
            font-size: 8pt;
            color: #64748B;
        }
        @bottom-left {
            content: "Alcaldía de Cali • Secretaría de Movilidad • Contrato 4152.010.26.1.946-2026";
            font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
            font-size: 8pt;
            color: #64748B;
        }
    }

    body {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        color: #1E293B;
        margin: 0;
        padding: 0;
        font-size: 9pt;
        line-height: 1.45;
        background: #FFFFFF;
    }

    /* Encabezado Institucional */
    .header-bar {
        border-bottom: 2.5px solid #1B365D;
        padding-bottom: 10px;
        margin-bottom: 14px;
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
    }
    .inst-title {
        font-size: 11pt;
        font-weight: 800;
        letter-spacing: 0.5px;
        color: #1B365D;
        text-transform: uppercase;
        margin: 0;
    }
    .inst-sub {
        font-size: 8.5pt;
        font-weight: 600;
        color: #005691;
        margin: 2px 0 0 0;
    }
    .doc-type-badge {
        background: #E8F1F5;
        color: #1B365D;
        padding: 4px 10px;
        border-radius: 4px;
        font-size: 7.5pt;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        border: 1px solid #CBD5E1;
    }

    /* Título Principal */
    .main-title-box {
        background: linear-gradient(135deg, #1B365D 0%, #005691 100%);
        color: #FFFFFF;
        padding: 14px 18px;
        border-radius: 6px;
        margin-bottom: 12px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.06);
    }
    .main-title {
        font-size: 14pt;
        font-weight: 800;
        margin: 0 0 4px 0;
        line-height: 1.25;
    }
    .main-subtitle {
        font-size: 9pt;
        font-weight: 400;
        opacity: 0.92;
        margin: 0;
    }

    /* Meta Grid */
    .meta-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 8px;
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 6px;
        padding: 8px 12px;
        margin-bottom: 14px;
        font-size: 7.5pt;
    }
    .meta-item strong {
        display: block;
        color: #64748B;
        text-transform: uppercase;
        font-size: 6.5pt;
        margin-bottom: 2px;
    }
    .meta-item span {
        color: #0F172A;
        font-weight: 600;
    }

    /* Secciones */
    h2 {
        font-size: 10.5pt;
        font-weight: 700;
        color: #1B365D;
        border-left: 3.5px solid #0072CE;
        padding-left: 8px;
        margin: 14px 0 8px 0;
        text-transform: uppercase;
        letter-spacing: 0.3px;
    }
    h3 {
        font-size: 9.5pt;
        font-weight: 700;
        color: #005691;
        margin: 12px 0 6px 0;
    }
    p {
        margin: 0 0 7px 0;
        text-align: justify;
    }

    /* Callout & Boxes */
    .legal-box {
        background: #F0FDF4;
        border-left: 3.5px solid #16A34A;
        border-radius: 0 6px 6px 0;
        padding: 8px 12px;
        margin: 8px 0 12px 0;
        font-size: 8pt;
    }
    .legal-box strong {
        color: #166534;
    }
    .alert-box {
        background: #FEF2F2;
        border-left: 3.5px solid #DC2626;
        border-radius: 0 6px 6px 0;
        padding: 8px 12px;
        margin: 8px 0 12px 0;
        font-size: 8pt;
    }
    .alert-box strong {
        color: #991B1B;
    }

    /* Ejes Cards */
    .ejes-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 10px;
        margin: 10px 0 14px 0;
    }
    .eje-card {
        background: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-top: 3.5px solid #1B365D;
        border-radius: 5px;
        padding: 10px 10px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .eje-card.card-2 { border-top-color: #0072CE; }
    .eje-card.card-3 { border-top-color: #0D9488; }
    .eje-title {
        font-size: 8.5pt;
        font-weight: 800;
        color: #1B365D;
        text-transform: uppercase;
        margin-bottom: 6px;
        line-height: 1.2;
    }
    .eje-card ul {
        margin: 0;
        padding-left: 14px;
        font-size: 7.5pt;
        color: #334155;
    }
    .eje-card li {
        margin-bottom: 4px;
    }

    /* Detalle de Puntos */
    .point-block {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 6px;
        padding: 10px 12px;
        margin-bottom: 10px;
    }
    .point-header {
        font-size: 9.5pt;
        font-weight: 700;
        color: #1B365D;
        margin-bottom: 6px;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .badge-num {
        background: #1B365D;
        color: #FFFFFF;
        width: 18px;
        height: 18px;
        border-radius: 50%;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 7.5pt;
        font-weight: 800;
    }
    ul.point-list {
        margin: 0;
        padding-left: 16px;
        font-size: 8pt;
    }
    ul.point-list li {
        margin-bottom: 5px;
        text-align: justify;
    }

    /* Tabla */
    table.data-table {
        width: 100%;
        border-collapse: collapse;
        margin: 10px 0 14px 0;
        font-size: 7.8pt;
    }
    table.data-table th {
        background: #1B365D;
        color: #FFFFFF;
        font-weight: 700;
        text-align: left;
        padding: 6px 8px;
        border: 1px solid #CBD5E1;
        letter-spacing: 0.2px;
    }
    table.data-table td {
        padding: 6px 8px;
        border: 1px solid #E2E8F0;
        vertical-align: top;
    }
    table.data-table tr:nth-child(even) {
        background: #F8FAFC;
    }
    .tag-prop {
        color: #991B1B;
        font-weight: 600;
    }
    .tag-open {
        color: #166534;
        font-weight: 600;
    }

    /* Roadmap */
    .roadmap-box {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 10px;
        margin: 10px 0 14px 0;
    }
    .roadmap-phase {
        background: #F8FAFC;
        border: 1px solid #CBD5E1;
        border-radius: 6px;
        padding: 10px 12px;
    }
    .phase-badge {
        display: inline-block;
        padding: 2px 7px;
        border-radius: 3px;
        font-size: 7pt;
        font-weight: 700;
        text-transform: uppercase;
        margin-bottom: 5px;
    }
    .phase-1 { background: #E0F2FE; color: #0369A1; }
    .phase-2 { background: #FEF3C7; color: #92400E; }
    .phase-title {
        font-size: 8.5pt;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 6px;
    }
    .roadmap-phase ul {
        margin: 0;
        padding-left: 14px;
        font-size: 7.5pt;
        color: #334155;
    }
    .roadmap-phase li {
        margin-bottom: 4px;
    }

    .footer-sign {
        margin-top: 18px;
        padding-top: 10px;
        border-top: 1px solid #E2E8F0;
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 7.5pt;
        color: #64748B;
    }
    .page-break {
        page-break-before: always;
    }
</style>
</head>
<body>

    <!-- Encabezado Institucional -->
    <div class="header-bar">
        <div>
            <div class="inst-title">Alcaldía de Santiago de Cali</div>
            <div class="inst-sub">Secretaría de Movilidad Distrital • Subsecretaría de Movilidad Sostenible</div>
        </div>
        <div>
            <span class="doc-type-badge">Concepto Técnico Oficial</span>
        </div>
    </div>

    <!-- Título Principal -->
    <div class="main-title-box">
        <h1 class="main-title">Análisis Ejecutivo: Migración Estratégica a Protocolos Abiertos OCIT-Outstation</h1>
        <div class="main-subtitle">Hoja de ruta técnica para la erradicación del vendor lock-in, interoperabilidad con SCALA/RTS y sostenibilidad de la Red Semafórica (523 Cruces)</div>
    </div>

    <!-- Metadatos del Documento -->
    <div class="meta-grid">
        <div class="meta-item">
            <strong>Contrato Distrital</strong>
            <span>4152.010.26.1.946-2026</span>
        </div>
        <div class="meta-item">
            <strong>Especialista Contratista</strong>
            <span>Ing. Jimmy Opayome</span>
        </div>
        <div class="meta-item">
            <strong>Supervisión Técnica</strong>
            <span>Gustavo Racines</span>
        </div>
        <div class="meta-item">
            <strong>Fecha & Clasificación</strong>
            <span>Octubre 2026 • 05_Entregas</span>
        </div>
    </div>

    <!-- 1. Contexto y Justificación -->
    <h2>1. Contexto de Ciudad y Justificación Regulatoria Distrital</h2>
    <p>
        La red semafórica de Santiago de Cali cuenta con un censo unificado de <strong>523 intersecciones</strong> (48 con controlador propio en el subsistema SSI, 6 satélites semaforizados y 1 nodo de laboratorio/infraestructura). Históricamente, la operación urbana ha permanecido fragmentada entre el sistema centralizado <strong>SCALA</strong> (Siemens/Yunex), la plataforma <strong>RTS</strong> (Solutraffic/C900V) y controladores operando en modo local aislado sin telegestión remota (Cross RS4S, Swarco Actros y legados).
    </p>

    <div class="legal-box">
        <strong>⚖️ Marco Normativo Vinculante Distrital:</strong><br/>
        • <strong>Decreto Distrital No. 4112.010.20.0662 de 2021:</strong> Establece con carácter obligatorio la implementación de protocolos estándar abiertos <strong>OCIT</strong> (<em>Open Communication Interface for Road Traffic Control Systems</em>) sobre la central SCALA, prohibiendo cualquier restricción de licenciamiento o peaje tecnológico para la integración de controladores provistos por terceros.<br/>
        • <strong>Decreto Distrital 0344 de 2023:</strong> Exige aval y concepto técnico vinculante de <strong>DATIC</strong> para cualquier proyecto de infraestructura tecnológica, software o comunicaciones en el Distrito.
    </div>

    <!-- 2. Ejes Estratégicos -->
    <h2>2. Ejes Estratégicos de la Migración</h2>
    <div class="ejes-grid">
        <div class="eje-card">
            <div class="eje-title">1. Interoperabilidad & Anti-Lockin</div>
            <ul>
                <li><strong>Ruptura de monopolio:</strong> Adquisición libre de controladores y repuestos.</li>
                <li><strong>Pluralidad contractual:</strong> Apertura de pliegos a múltiples fabricantes.</li>
                <li><strong>Neutralidad tecnológica:</strong> Independencia de versiones de firmware.</li>
            </ul>
        </div>
        <div class="eje-card card-2">
            <div class="eje-title">2. Centralización SCALA / RTS</div>
            <ul>
                <li><strong>Unificación de la red:</strong> Eliminación de islas tecnológicas aisladas.</li>
                <li><strong>Ondas verdes sincronizadas:</strong> Coordinación de ejes macro en tiempo real.</li>
                <li><strong>Prioridad MIO:</strong> Paso preferente dinámico para transporte masivo.</li>
            </ul>
        </div>
        <div class="eje-card card-3">
            <div class="eje-title">3. TCO & Sostenibilidad OPEX</div>
            <ul>
                <li><strong>Fin de costos cautivos:</strong> Cero licencias de peaje por cruce conectado.</li>
                <li><strong>Eficiencia en laboratorio:</strong> Procedimientos y diagnósticos unificados.</li>
                <li><strong>Blindaje de control:</strong> Cumplimiento pleno ante Contraloría y DATIC.</li>
            </ul>
        </div>
    </div>

    <!-- 3. Desarrollo Técnico de los 3 Puntos -->
    <h2>3. Análisis Técnico Detallado</h2>

    <div class="point-block">
        <div class="point-header">
            <span class="badge-num">1</span>
            <span>Interoperabilidad Real y Erradicación Definitiva del Vendor Lock-In</span>
        </div>
        <ul class="point-list">
            <li><strong>Ruptura de la Dependencia Cautiva:</strong> Los protocolos cerrados confinan al Distrito a un proveedor exclusivo para cualquier reposición. Ante una falla en vía pública, la administración queda supeditada a tarjetas electrónicas, procesadores CPU, fuentes de poder y monitores de conflicto cotizados bajo condiciones monopólicas.</li>
            <li><strong>Competencia Abierta y Pluralidad de Oferentes:</strong> El protocolo <strong>OCIT-Outstation</strong> (arquitectura normalizada XML/TCP-IP) desacopla la central de tráfico del hardware en intersección. Fabricantes como Swarco, Siemens, Cross o Solutraffic pueden participar en igualdad de condiciones en las licitaciones públicas de la Secretaría de Movilidad.</li>
            <li><strong>Sostenibilidad del Firmware:</strong> Se blindan los equipos distritales frente a obsolescencias inducidas por cambios unilaterales en plataformas comerciales de software.</li>
        </ul>
    </div>

    <div class="page-break"></div>

    <!-- Encabezado Página 2 -->
    <div class="header-bar">
        <div>
            <div class="inst-title">Alcaldía de Santiago de Cali</div>
            <div class="inst-sub">Secretaría de Movilidad Distrital • Subsecretaría de Movilidad Sostenible</div>
        </div>
        <div>
            <span class="doc-type-badge">Continuación • Página 2</span>
        </div>
    </div>

    <div class="point-block">
        <div class="point-header">
            <span class="badge-num">2</span>
            <span>Optimización Operativa, Centralización con SCALA/RTS y Control Adaptativo</span>
        </div>
        <ul class="point-list">
            <li><strong>Superación del Modelo de Islas Urbanas:</strong> La coexistencia de plataformas incompatibles fracciona la dinámica vehicular. Al adoptar OCIT-Outstation, los controladores pueden ser telegestionados desde la plataforma central unificada (SCALA), suprimiendo los "puntos ciegos" en la malla vial.</li>
            <li><strong>Sincronización Macroscópica de Corredores Arteriales:</strong> Permite coordinar ejes críticos de la ciudad (Calle 5, Autopista Suroriental, Carrera 1, Calle 25/26) mediante sincronismo horario de alta precisión (NTP/GPS) y cálculo dinámico de desfases.</li>
            <li><strong>Control Dinámico y Seguridad Vial Crítica:</strong>
                <br/>• Modificación remota instantánea de repartos y tiempos de ciclo según contingencias o eventos especiales.
                <br/>• Supervisión estricta de matrices de entreverdes y conflicto, erradicando el riesgo de fases en verde simultáneo.
                <br/>• Soporte nativo para priorización vehicular del Sistema Integrado de Transporte Masivo <strong>MIO</strong> y vehículos de emergencia (ambulancias y bomberos) a través de cámaras FLIR y sensores de campo.
            </li>
        </ul>
    </div>

    <div class="point-block">
        <div class="point-header">
            <span class="badge-num">3</span>
            <span>Costo Total de Propiedad (TCO) y Sostenibilidad Financiera a Largo Plazo</span>
        </div>
        <ul class="point-list">
            <li><strong>Racionalización del Ciclo CAPEX / OPEX:</strong> Los protocolos propietarios transfieren una carga financiera oculta y permanente al gasto operativo (OPEX) mediante licencias anuales por estación remota, pasarelas de traducción (<em>gateways</em> costosos y propensos a fallo) y servicios de soporte cerrado. El estándar OCIT estabiliza el costo unitario por cruce, canalizando el presupuesto distrital hacia el mantenimiento preventivo y la expansión de la red.</li>
            <li><strong>Estandarización de Bodega, Laboratorio y Reducción del MTTR:</strong> Al unificar el perfil de comunicación, el laboratorio de electrónica y las cuadrillas operativas aplican metodologías de banco de prueba homogéneas, reduciendo significativamente el Tiempo Medio de Reparación (MTTR) y el volumen de inventario inmovilizado en bodega.</li>
            <li><strong>Blindaje Fiscal y Auditoría Preventiva:</strong> Evita hallazgos fiscales y disciplinarios ante la Contraloría Distrital y Personería, asegurando que toda inversión en semaforización cumpla taxativamente con el Decreto Distrital 0662 de 2021 y cuente con la viabilidad técnica exigida por DATIC bajo el Decreto 0344 de 2023.</li>
        </ul>
    </div>

    <!-- 4. Matriz Comparativa -->
    <h2>4. Matriz Técnica Comparativa</h2>
    <table class="data-table">
        <thead>
            <tr>
                <th style="width: 28%;">Criterio Técnico / Financiero</th>
                <th style="width: 36%;">Protocolo Propietario (Esquema Cerrado)</th>
                <th style="width: 36%;">Estándar Abierto OCIT-Outstation (Meta Distrital)</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td><strong>Dependencia de Proveedor</strong></td>
                <td><span class="tag-prop">Cautiva (Vendor Lock-In al 100%)</span>. Imposible cambiar de marca sin desechar la central.</td>
                <td><span class="tag-open">Nula</span>. Pluralidad de proveedores homologados sobre la misma plataforma.</td>
            </tr>
            <tr>
                <td><strong>Gestión en Centro de Control</strong></td>
                <td>Islas fragmentadas; clientes de software y servidores aislados por fabricante.</td>
                <td>Centralización unificada en SCALA / Centro de Gestión Integral de Movilidad.</td>
            </tr>
            <tr>
                <td><strong>Costos de Integración</strong></td>
                <td>Cobro de licencias por cruce + adquisición de pasarelas propietarias.</td>
                <td>Protocolo abierto libre de cánones o peajes de comunicación.</td>
            </tr>
            <tr>
                <td><strong>Dinámica y Adaptabilidad</strong></td>
                <td>Planes de tráfico rígidos en tiempo fijo o semiactuados aislados.</td>
                <td>Control adaptativo en tiempo real, ondas verdes macro y prioridad MIO.</td>
            </tr>
            <tr>
                <td><strong>Mantenimiento y Repuestos</strong></td>
                <td>Bodegas duplicadas y cuadrillas especializadas por fabricante. MTTR elevado.</td>
                <td>Diagnóstico universal, banco de pruebas unificado y repuestos estandarizados.</td>
            </tr>
            <tr>
                <td><strong>Conformidad Legal y Fiscal</strong></td>
                <td><span class="tag-prop">En incumplimiento</span> del Decreto Distrital 4112.010.20.0662/2021.</td>
                <td><span class="tag-open">100% Conforme</span> con normativa distrital y directrices DATIC (Dec. 0344/2023).</td>
            </tr>
        </tbody>
    </table>

    <!-- 5. Hoja de Ruta -->
    <h2>5. Hoja de Ruta Técnica de Implementación</h2>
    <div class="roadmap-box">
        <div class="roadmap-phase">
            <span class="phase-badge phase-1">Fase 1 • Inmediata (2026)</span>
            <div class="phase-title">Estandarización y Exigencia en Pliegos</div>
            <ul>
                <li>Exigir certificación obligatoria <strong>OCIT-Outstation v1.1 o superior</strong> en todos los procesos de reposición y mantenimiento correctivo.</li>
                <li>Integrar los 48 controladores existentes del sistema SSI (Cross RS4S y Swarco Actros) mediante sus perfiles de fábrica.</li>
                <li>Asegurar que toda intervención en vía pública cuente con matriz de entreverdes validada por Ingeniería de Tránsito.</li>
            </ul>
        </div>
        <div class="roadmap-phase">
            <span class="phase-badge phase-2">Fase 2 • Estructural (2027+)</span>
            <div class="phase-title">Operación Integral con Vigencias Futuras</div>
            <ul>
                <li>Migración o actualización de módulos de comunicaciones en cruces RTS/C900V hacia estándar abierto.</li>
                <li>Centralización macroscópica de las 523 intersecciones en el Centro Maestro de Movilidad con enlace de fibra óptica / APN dedicada.</li>
                <li>Trámite formal del concepto vinculante de DATIC bajo modelo CAPEX/OPEX de largo plazo.</li>
            </ul>
        </div>
    </div>

    <!-- Firma y Pie -->
    <div class="footer-sign">
        <div>
            <strong>Ing. Jimmy Opayome</strong><br/>
            Especialista en Semaforización Electrónica y Sistemas Inteligentes de Transporte (ITS)<br/>
            Contrato No. 4152.010.26.1.946-2026 • Secretaría de Movilidad de Santiago de Cali
        </div>
        <div style="text-align: right;">
            <strong>Revisado y Avalado:</strong><br/>
            Gustavo Racines — Supervisor Oficial del Contrato<br/>
            Alcaldía de Santiago de Cali
        </div>
    </div>

</body>
</html>
"""

with open(HTML_FILE, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"-> HTML generado en: {HTML_FILE}")

# Compilar PDF con Chromium headless
chrome_cmd = [
    "google-chrome",
    "--headless",
    "--no-sandbox",
    "--disable-gpu",
    "--disable-dev-shm-usage",
    "--no-pdf-header-footer",
    "--run-all-compositor-stages-before-draw",
    f"--print-to-pdf={PDF_FILE}",
    HTML_FILE
]

print("Compilando PDF institucional...")
res_pdf = subprocess.run(chrome_cmd, capture_output=True, text=True)

if os.path.exists(PDF_FILE) and os.path.getsize(PDF_FILE) > 0:
    print(f"-> ¡PDF Compilado con ÉXITO! Tamaño: {os.path.getsize(PDF_FILE):,} bytes en {PDF_FILE}")
else:
    print(f"-> Error compilando PDF: {res_pdf.stderr}")
    sys.exit(1)
