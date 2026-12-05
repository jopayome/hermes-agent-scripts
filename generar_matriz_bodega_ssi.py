#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
📊 Generador de Matriz Maestra de Conciliación y Chequeo en Campo - Bodega SSI 2026
Cruza el archivo suministrado por el contratista (UT SCC SITS 2023) contra el peritaje oficial
de Corporación Colombia Digital (CCD) para el recibo formal de insumos.
"""

import sys
import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

CONTRATISTA_XLSX = "/root/hermes-agent/BODEGA_CONTRATISTA.xlsx"
CCD_XLSX = "/root/hermes-agent/INVENTARIO_LOTE_2_CCD.xlsx"
OUTPUT_XLSX = "/root/hermes-agent/MATRIZ_CONCILIACION_RECEPCION_BODEGA_SSI_2026.xlsx"

def cargar_contratista():
    wb = openpyxl.load_workbook(CONTRATISTA_XLSX, data_only=True)
    sheet = wb.active
    rows = list(sheet.iter_rows(values_only=True))
    
    items = []
    # Fila 3 en adelante (0-indexed es 2 en adelante)
    for r in rows[2:]:
        # Columnas C: ITEM, D: REFERENCIA, E: DESCRIPCION, F: UND, G: OBSERVACION
        if len(r) >= 6 and r[2] and str(r[2]).strip().startswith("4.1"):
            item_code = str(r[2]).strip()
            ref = str(r[3] or "").strip()
            desc = str(r[4] or "").strip()
            cant = r[5] or 0
            obs = str(r[6] or "").strip()
            items.append({
                "item": item_code,
                "referencia": ref,
                "descripcion": desc,
                "cantidad": int(cant) if str(cant).isdigit() else cant,
                "observacion_contratista": obs
            })
    return items

def cargar_ccd_bodega():
    wb = openpyxl.load_workbook(CCD_XLSX, data_only=True)
    sheet = wb.active
    header = [c for c in next(sheet.iter_rows(values_only=True))]
    
    col_interseccion = header.index("Intersección")
    col_serial = header.index("Digite serial (Si es el caso)")
    col_marca = header.index("Marca")
    col_modelo = header.index("Modelo")
    col_estado = header.index("Estado Funcional del Insumo")
    col_obs = header.index("Observaciones")
    
    bodega_items = []
    for row in sheet.iter_rows(values_only=True):
        inter = str(row[col_interseccion] or "").strip()
        if inter == "BODEGA-CALI":
            # Extraer item
            item_code = ""
            desc_completa = ""
            for col_idx in range(3, 13):
                val = str(row[col_idx] or "").strip()
                if val:
                    item_code = val.split("-")[0].strip()
                    desc_completa = val
                    break
            
            serial = str(row[col_serial] or "").strip()
            marca = str(row[col_marca] or "").strip()
            modelo = str(row[col_modelo] or "").strip()
            estado = str(row[col_estado] or "").strip()
            obs = str(row[col_obs] or "").strip()
            
            bodega_items.append({
                "item": item_code,
                "desc_raw": desc_completa,
                "serial": serial,
                "marca": marca,
                "modelo": modelo,
                "estado": estado,
                "obs": obs
            })
    return bodega_items

def generar_matriz():
    print("Leyendo datos del contratista y de CCD...")
    contratista_items = cargar_contratista()
    ccd_items = cargar_ccd_bodega()
    
    # Agrupar CCD por item
    ccd_conteo = {}
    ccd_detalles = {}
    for d in ccd_items:
        it = d["item"]
        ccd_conteo[it] = ccd_conteo.get(it, 0) + 1
        ccd_detalles.setdefault(it, []).append(d)
        
    wb = openpyxl.Workbook()
    # Eliminar hoja default
    wb.remove(wb.active)
    
    # Estilos profesionales
    font_title = Font(name="Calibri", size=14, bold=True, color="1F497D")
    font_subtitle = Font(name="Calibri", size=10, italic=True, color="595959")
    font_header = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    font_bold = Font(name="Calibri", size=10, bold=True)
    font_normal = Font(name="Calibri", size=10)
    font_alert = Font(name="Calibri", size=10, bold=True, color="C00000")
    font_ok = Font(name="Calibri", size=10, bold=True, color="375623")
    
    fill_header = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
    fill_header_sub = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
    fill_alert = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
    fill_ok = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    fill_zebra = PatternFill(start_color="F9FAFB", end_color="F9FAFB", fill_type="solid")
    
    border_thin = Side(border_style="thin", color="D9D9D9")
    border_box = Border(left=border_thin, right=border_thin, top=border_thin, bottom=border_thin)
    
    # ==========================================
    # HOJA 1: RESUMEN Y CONCILIACIÓN EJECUTIVA
    # ==========================================
    ws1 = wb.create_sheet(title="CONCILIACIÓN_BODEGA_2026")
    ws1.views.sheetView[0].showGridLines = True
    
    # Encabezado institucional
    ws1.merge_cells("A1:K1")
    ws1["A1"] = "ALCALDÍA DE SANTIAGO DE CALI - SECRETARÍA DE MOVILIDAD"
    ws1["A1"].font = font_title
    ws1["A1"].alignment = Alignment(horizontal="center", vertical="center")
    
    ws1.merge_cells("A2:K2")
    ws1["A2"] = "MATRIZ DE CONCILIACIÓN Y RECIBO TÉCNICO EN BODEGA - PROYECTO SSI (LOTE 2)"
    ws1["A2"].font = Font(name="Calibri", size=12, bold=True, color="2F5597")
    ws1["A2"].alignment = Alignment(horizontal="center", vertical="center")
    
    ws1.merge_cells("A3:K3")
    ws1["A3"] = "Cruce Oficial: Declaración UT SCC SITS 2023 vs. Peritaje Corporación Colombia Digital (CCD) | Auditor: Ing. Jimmy R. Opayome"
    ws1["A3"].font = font_subtitle
    ws1["A3"].alignment = Alignment(horizontal="center", vertical="center")
    
    headers1 = [
        "ÍTEM", "REFERENCIA", "DESCRIPCIÓN DEL INSUMO", 
        "CANT. CONTRATISTA", "CANT. CCD (PERITAJE)", "DIFERENCIA", 
        "ESTADO COMPARATIVO", "OBSERVACIÓN CONTRATISTA", "OBSERVACIONES TÉCNICAS CCD (ESTADO/FALLAS)", 
        "CHEQUEO CAMPO (OK/NO)", "OBSERVACIONES DE CAMPO (JIMMY)"
    ]
    
    ws1.append([]) # Fila 4 vacía
    ws1.append(headers1) # Fila 5
    
    for col_idx in range(1, len(headers1) + 1):
        cell = ws1.cell(row=5, column=col_idx)
        cell.font = font_header
        cell.fill = fill_header
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    
    fila_actual = 6
    for c in contratista_items:
        it = c["item"]
        cant_cont = c["cantidad"]
        cant_ccd = ccd_conteo.get(it, 0)
        dif = cant_cont - cant_ccd
        
        # Evaluar estado
        if dif == 0:
            estado_comp = "COINCIDE (100%)"
            fill_row = fill_ok
            font_st = font_ok
        elif dif < 0:
            estado_comp = f"ALERTA: FALTANTE EN REPORTE ({abs(dif)} más en CCD)"
            fill_row = fill_alert
            font_st = font_alert
        else:
            estado_comp = f"DISCREPANCIA: SOBRANTE EN REPORTE (+{dif} sobre CCD)"
            fill_row = fill_alert
            font_st = font_alert
            
        # Observaciones tecnicas agrupadas de CCD
        obs_ccd_list = []
        if it in ccd_detalles:
            estados_set = set(d["estado"] for d in ccd_detalles[it] if d["estado"])
            obs_set = set(d["obs"] for d in ccd_detalles[it] if d["obs"])
            if estados_set:
                obs_ccd_list.append(f"Estados: {', '.join(estados_set)}")
            if obs_set:
                obs_ccd_list.append(f"Notas: {'; '.join(obs_set)}")
        obs_ccd_str = " | ".join(obs_ccd_list)
        
        row_data = [
            it, c["referencia"], c["descripcion"],
            cant_cont, cant_ccd, dif,
            estado_comp, c["observacion_contratista"], obs_ccd_str,
            "", ""
        ]
        ws1.append(row_data)
        
        # Formatear fila
        for col_idx in range(1, len(headers1) + 1):
            cell = ws1.cell(row=fila_actual, column=col_idx)
            cell.font = font_normal
            cell.border = border_box
            if col_idx in [1, 2, 4, 5, 6, 10]:
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")
            
            if col_idx == 7:
                cell.fill = fill_row
                cell.font = font_st
                
        fila_actual += 1
        
    # Totales
    ws1.append([])
    tot_row = fila_actual + 1
    ws1.cell(row=tot_row, column=3, value="TOTALES:")
    ws1.cell(row=tot_row, column=3).font = font_bold
    ws1.cell(row=tot_row, column=3).alignment = Alignment(horizontal="right")
    
    ws1.cell(row=tot_row, column=4, value=f"=SUM(D6:D{fila_actual-1})")
    ws1.cell(row=tot_row, column=4).font = font_bold
    ws1.cell(row=tot_row, column=4).alignment = Alignment(horizontal="center")
    
    ws1.cell(row=tot_row, column=5, value=f"=SUM(E6:E{fila_actual-1})")
    ws1.cell(row=tot_row, column=5).font = font_bold
    ws1.cell(row=tot_row, column=5).alignment = Alignment(horizontal="center")
    
    # ==========================================
    # HOJA 2: SERIALES EQUIPOS CRÍTICOS
    # ==========================================
    ws2 = wb.create_sheet(title="SERIALES_EQUIPOS_CRITICOS")
    ws2.views.sheetView[0].showGridLines = True
    
    ws2.merge_cells("A1:H1")
    ws2["A1"] = "LISTADO DE SERIALES OFICIALES PARA PISTOLEO / COTEJO EN BODEGA (CCD PERITAJE)"
    ws2["A1"].font = font_title
    ws2["A1"].alignment = Alignment(horizontal="center", vertical="center")
    
    headers2 = [
        "ÍTEM", "EQUIPO / DESCRIPCIÓN", "MARCA", "MODELO", 
        "SERIAL OFICIAL (CCD)", "ESTADO FUNCIONAL REGISTRADO", "OBSERVACIÓN PERITAJE CCD", 
        "VERIFICACIÓN FÍSICA EN BODEGA (CONFORME / NO ENCONTRADO / DAÑADO)"
    ]
    ws2.append([])
    ws2.append(headers2)
    for col_idx in range(1, len(headers2) + 1):
        cell = ws2.cell(row=3, column=col_idx)
        cell.font = font_header
        cell.fill = fill_header_sub
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        
    criticos_items = ["4.1.3.1", "4.1.3.2", "4.1.3.4", "4.1.3.5", "4.1.3.6", "4.1.6.3", "4.1.6.4", "4.1.6.5"]
    f2_actual = 4
    for item_code in criticos_items:
        detalles = ccd_detalles.get(item_code, [])
        for d in detalles:
            row_vals = [
                d["item"],
                d["desc_raw"],
                d["marca"],
                d["modelo"],
                d["serial"] if d["serial"] else "SIN SERIAL REGISTRADO",
                d["estado"],
                d["obs"],
                ""
            ]
            ws2.append(row_vals)
            for c_idx in range(1, len(headers2) + 1):
                cell = ws2.cell(row=f2_actual, column=c_idx)
                cell.font = font_normal
                cell.border = border_box
                if c_idx in [1, 5, 8]:
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                if c_idx == 5 and d["serial"]:
                    cell.font = font_bold
            f2_actual += 1
            
    # Ajuste automático de anchos de columna
    for sheet in [ws1, ws2]:
        for col in sheet.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            col_letter = get_column_letter(col[0].column)
            sheet.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 50)
            
    ws1.column_dimensions["C"].width = 45
    ws1.column_dimensions["G"].width = 28
    ws1.column_dimensions["I"].width = 40
    ws1.column_dimensions["K"].width = 30
    
    ws2.column_dimensions["B"].width = 40
    ws2.column_dimensions["E"].width = 25
    ws2.column_dimensions["G"].width = 45
    ws2.column_dimensions["H"].width = 30

    wb.save(OUTPUT_XLSX)
    print(f"✅ Matriz generada con éxito en: {OUTPUT_XLSX}")

if __name__ == "__main__":
    generar_matriz()
