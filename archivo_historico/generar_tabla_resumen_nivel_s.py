#!/usr/bin/env python3
"""
Actualiza in-place el archivo Excel independiente en Google Drive ('8. SSI - 2026'):
  TABLA_RESUMEN_55_INTERSECCIONES_NIVEL_S_SSI_2026.xlsx (ID: 1lGKmogNC9tY8rleTauq88ui661LD1Rdc)

Incluye TODOS los componentes de las fichas de verificación desglosados en columnas separadas:
  - Semáforos a nivel de unidad: S1, S3, S4 (Total, Func., No Func., Sin Verif.)
  - Elementos del Gabinete y Comunicaciones: Controlador (16G/32G), Gabinete, UPS 1 KVA,
    Switch, Wireless LTE (Digi), Transceiver, Pigtails y Patch Cord.
  - Periféricos ITS, Peatonales y Estructura: FLIR (Sin Verif.), Bluetooth-WiFi,
    Actuador Peatonal, ANPR / Sonoro / Advertencia y Postes (T1/T1X/T2).
  - Faltantes y Daños observados en planillas firmadas en columnas APARTE.

3 Hojas:
  1. RESUMEN_55_INTERSECCIONES : Tabla maestra completa (55 filas + TOTAL con =SUM).
  2. GABINETE_Y_PERIFERICOS    : Vista focalizada y compacta de equipos de gabinete,
                                 comunicaciones, ITS, peatonales y postes (con Ctrl 16G vs 32G).
  3. RESUMEN_POR_ACTA          : Consolidado dinámico por Acta 1 a 4 con fórmulas =SUMIF.
"""
import json
import os
import sqlite3
import sys

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

sys.path.insert(0, "/root/hermes-agent")
import generar_excel_no_funcionales_ccd as gen

DB_PATH = "/root/hermes-agent/inventario_ssi.db"
M55_PATH = "/root/hermes-agent/master_55_intersecciones.json"
TOKEN_PATH = "/root/.hermes/google_token.json"
DRIVE_FOLDER_ID = "1GCDNpc0WlA-FBa8C4WKMnv9A6AJpVcSf"
DRIVE_FILE_ID = "1lGKmogNC9tY8rleTauq88ui661LD1Rdc"
FILE_NAME = "TABLA_RESUMEN_55_INTERSECCIONES_NIVEL_S_SSI_2026.xlsx"
OUT_PATH = f"/root/hermes-agent/entregables_binarios/{FILE_NAME}"

PLANILLA_APARTE = {
    1:  (2, 0, "Faltantes en campo: 1 S3 + 1 Poste T1 troncocónico (solo anclaje en piso)."),
    4:  (2, 0, "Faltantes en campo: 1 S3 + 1 Poste T1 troncocónico (solo anclaje en piso)."),
    5:  (0, 1, "Novedad en campo: falta tapa frontal de controlador Cross."),
    8:  (1, 1, "Faltante en gabinete: 1 Wireless LTE Digi (en Cómputo SM); 2 cajas de paso vandalizadas / 1 banco batería UPS desconectado."),
    13: (1, 0, "Faltante en campo: 1 S3 (vandalizado; 15/16 presentes)."),
    18: (1, 1, "Faltante en campo: 1 S3 hurtado (3/4); 1 semáforo advertencia vandalizado."),
    21: (0, 0, "Nota en planilla: 1 S1 reportado en Cómputo (24/24 registrados)."),
    28: (0, 1, "Novedad en campo: caja de paso vandalizada y sin tapa."),
    33: (2, 0, "Faltantes en campo: 1 S1 (7/8) + 1 Poste T1 por accidente de tránsito del 22/06/2026 (5/6)."),
    34: (0, 1, "Cruce excluido de recepción: pedestal demolido / cruce apagado (36 insumos CCD sin operar)."),
    38: (1, 0, "Faltante en campo: 1 S4 (0/1; ya figuraba no funcional en CCD)."),
    39: (0, 1, "Daño en campo: 1 Poste T1 siniestrado en vía."),
    40: (3, 2, "Faltantes: 1 S1 (10/11) + 2 S3 (7/9). Daños nuevos en campo: 1 S4 módulo rojo apagado (otro sin verde/carcasa) + 1 Poste T1 siniestrado."),
    42: (0, 1, "Daño en campo: 1 Pigtail con cable arrancado en intento de hurto (Transceiver y Pigtail recuperados)."),
    43: (2, 0, "Faltantes en campo: 1 S1 (26/27) + 1 S3 (16/17)."),
    45: (1, 0, "Faltante en campo: 1 S3 (6/7); se reporta 1 ménsula adicional de 5.50 m."),
    51: (1, 0, "Faltante en campo: 1 S1 por accidente de tránsito (10/11)."),
}

POSTE_T1_ITEMS = {"4.1.4.1", "4.1.4.2"}
POSTE_T2_ITEMS = {"4.1.4.4", "4.1.4.5", "4.1.4.6", "4.1.4.7", "4.1.4.22", "4.1.4.23", "4.1.4.24", "4.1.4.25"}

KEYS = [
    "tot", "fn", "nf", "sv",
    # Semáforos
    "s1_t", "s1_fn", "s1_nf", "s1_sv",
    "s3_t", "s3_fn", "s3_nf", "s3_sv",
    "s4_t", "s4_fn", "s4_nf", "s4_sv",
    # Gabinete y comunicaciones
    "ctrl16_t", "ctrl32_t", "ctrl_t", "ctrl_fn", "ctrl_nf", "ctrl_sv",
    "gab_fn",
    "ups_t", "ups_fn", "ups_nf", "ups_sv",
    "sw_t", "sw_fn", "sw_nf", "sw_sv",
    "digi_t", "digi_fn", "digi_nf", "digi_sv",
    "trx_t", "trx_fn", "trx_nf", "trx_sv",
    "pig_t", "pig_fn", "pig_nf", "pig_sv",
    "pc_t", "pc_fn", "pc_sv",
    # ITS, peatonales y postes
    "flir",
    "bt_t", "bt_fn", "bt_nf", "bt_sv",
    "act_t", "act_fn", "act_nf", "act_sv",
    "anpr_sv", "son_sv", "adv_fn", "misc_fn", "misc_sv",
    "pt1_t", "pt2_t", "pos_t", "pos_fn", "pos_sv",
    # Planilla aparte
    "falt", "dano",
]


def fmt_state(fn, nf, sv):
    tot = fn + nf + sv
    if tot == 0:
        return "-"
    if nf == 0 and sv == 0:
        return f"{fn} Func."
    parts = []
    if fn > 0:
        parts.append(f"{fn}F")
    if nf > 0:
        parts.append(f"{nf}NF")
    if sv > 0:
        parts.append(f"{sv}SV")
    return " / ".join(parts)


def main():
    with open(M55_PATH, "r", encoding="utf-8") as f:
        m55 = json.load(f)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    rows_55 = []
    totals = {k: 0 for k in KEYS}

    for loc in m55:
        it54 = loc["item"]
        acta = loc.get("acta", "")
        inter = loc["interseccion"].replace("  ", " ").strip()
        ubic = loc.get("ubicacion_db") or ""

        d = {k: 0 for k in KEYS}
        falt_c, dano_c, det_campo = PLANILLA_APARTE.get(it54, (0, 0, "Sin faltantes ni daños adicionales en planilla."))
        d["falt"] = falt_c
        d["dano"] = dano_c
        ctrl_sn = "-"

        if it54 == 47:
            det_campo = "Insumos agrupados por CCD en nodo #54 (C30XTV 25) para evitar doble conteo."
            rows_55.append((it54, acta, inter, ubic, ctrl_sn, d, det_campo, True))
            continue

        cur.execute("SELECT * FROM inventario_ssi WHERE ubicación = ?", (ubic,))
        db_rows = [r for r in cur.fetchall() if str(r["item"] or "").strip() not in gen.EXCL_ITEMS]

        if not db_rows:
            det_campo = "Sin equipos registrados en inventario base CCD."
            rows_55.append((it54, acta, inter, ubic, ctrl_sn, d, det_campo, True))
            continue

        ctrl_sns = []
        for r in db_rows:
            it = str(r["item"] or "").strip()
            d["tot"] += 1

            if it == "4.1.5.2":
                d["flir"] += 1
                d["sv"] += 1
                continue

            cls, _ = gen.classify_row(r)
            if cls == "Funcional":
                d["fn"] += 1
                st = "fn"
            elif cls == "No Funcional (Falla Comprobada)":
                d["nf"] += 1
                st = "nf"
            else:
                d["sv"] += 1
                st = "sv"

            if it in ("4.1.4.8", "4.1.4.9"):
                d["s1_t"] += 1; d[f"s1_{st}"] += 1
            elif it == "4.1.4.10":
                d["s3_t"] += 1; d[f"s3_{st}"] += 1
            elif it == "4.1.4.11":
                d["s4_t"] += 1; d[f"s4_{st}"] += 1
            elif it in ("4.1.3.1", "4.1.3.2"):
                d["ctrl_t"] += 1; d[f"ctrl_{st}"] += 1
                if it == "4.1.3.1": d["ctrl16_t"] += 1
                else: d["ctrl32_t"] += 1
                sn = str(r["digite_serial_si_es_el_caso"] or r["serial_del_insumo"] or "").strip()
                if sn and sn.lower() not in ("aplica", "sin serial"):
                    ctrl_sns.append(sn)
            elif it == "4.1.3.3":
                d["gab_fn"] += 1  # Todos los 46 gabinetes son funcionales en CCD
            elif it == "4.1.3.4":
                d["ups_t"] += 1; d[f"ups_{st}"] += 1
            elif it == "4.1.3.5":
                d["sw_t"] += 1; d[f"sw_{st}"] += 1
            elif it == "4.1.3.6":
                d["digi_t"] += 1; d[f"digi_{st}"] += 1
            elif it == "4.1.7.1":
                d["trx_t"] += 1; d[f"trx_{st}"] += 1
            elif it == "4.1.7.2":
                d["pig_t"] += 1; d[f"pig_{st}"] += 1
            elif it == "4.1.7.3":
                d["pc_t"] += 1
                if st == "fn": d["pc_fn"] += 1
                else: d["pc_sv"] += 1
            elif it == "4.1.6.3":
                d["bt_t"] += 1; d[f"bt_{st}"] += 1
            elif it == "4.1.4.16":
                d["act_t"] += 1; d[f"act_{st}"] += 1
            elif it == "4.1.6.4":
                d["anpr_sv"] += 1; d["misc_sv"] += 1
            elif it == "4.1.4.15":
                d["son_sv"] += 1; d["misc_sv"] += 1
            elif it == "4.1.4.14":
                d["adv_fn"] += 1; d["misc_fn"] += 1
            elif it in POSTE_T1_ITEMS:
                d["pt1_t"] += 1; d["pos_t"] += 1
                if st == "fn": d["pos_fn"] += 1
                else: d["pos_sv"] += 1
            elif it in POSTE_T2_ITEMS:
                d["pt2_t"] += 1; d["pos_t"] += 1
                if st == "fn": d["pos_fn"] += 1
                else: d["pos_sv"] += 1
            else:
                raise RuntimeError(f"Ítem no mapeado: {it} en {ubic}")

        # Verificación matemática 100% estricta en cada intersección
        sum_fn = (d["s1_fn"] + d["s3_fn"] + d["s4_fn"] + d["ctrl_fn"] + d["gab_fn"] + d["ups_fn"] +
                  d["sw_fn"] + d["digi_fn"] + d["trx_fn"] + d["pig_fn"] + d["pc_fn"] +
                  d["bt_fn"] + d["act_fn"] + d["misc_fn"] + d["pos_fn"])
        sum_nf = (d["s1_nf"] + d["s3_nf"] + d["s4_nf"] + d["ctrl_nf"] + d["ups_nf"] +
                  d["sw_nf"] + d["digi_nf"] + d["trx_nf"] + d["pig_nf"] + d["bt_nf"] + d["act_nf"])
        sum_sv = (d["s1_sv"] + d["s3_sv"] + d["s4_sv"] + d["ctrl_sv"] + d["ups_sv"] +
                  d["sw_sv"] + d["digi_sv"] + d["trx_sv"] + d["pig_sv"] + d["pc_sv"] +
                  d["flir"] + d["bt_sv"] + d["act_sv"] + d["misc_sv"] + d["pos_sv"])
        assert sum_fn == d["fn"] and sum_nf == d["nf"] and sum_sv == d["sv"], f"Descuadre en #{it54}: {sum_fn}/{d['fn']} {sum_nf}/{d['nf']} {sum_sv}/{d['sv']}"
        assert d["fn"] + d["nf"] + d["sv"] == d["tot"]

        ctrl_sn = ", ".join(ctrl_sns) if ctrl_sns else "Satélite / Sin ctrl"
        for k in KEYS:
            totals[k] += d[k]
        rows_55.append((it54, acta, inter, ubic, ctrl_sn, d, det_campo, False))

    assert totals["fn"] + totals["nf"] + totals["sv"] == totals["tot"] == 1917

    # =========================================================================
    # ESTILOS COMUNES
    # =========================================================================
    wb = openpyxl.Workbook()
    font_name = "Arial"

    c_navy   = PatternFill("solid", fgColor="184C78")
    c_slate  = PatternFill("solid", fgColor="2F5597")
    c_s1     = PatternFill("solid", fgColor="1F4E78")
    c_s3     = PatternFill("solid", fgColor="2E75B6")
    c_s4     = PatternFill("solid", fgColor="385723")
    c_gab    = PatternFill("solid", fgColor="44546A")
    c_com    = PatternFill("solid", fgColor="548235")
    c_its    = PatternFill("solid", fgColor="595959")
    c_cp     = PatternFill("solid", fgColor="833C0C")

    green_bg  = PatternFill("solid", fgColor="E2EFDA")
    red_bg    = PatternFill("solid", fgColor="FCE4D6")
    amber_bg  = PatternFill("solid", fgColor="FFF2CC")
    orange_bg = PatternFill("solid", fgColor="FBE5D6")
    gray_bg   = PatternFill("solid", fgColor="F2F2F2")
    tot_bg    = PatternFill("solid", fgColor="D9D9D9")

    f_title  = Font(name=font_name, size=12, bold=True, color="184C78")
    f_sub    = Font(name=font_name, size=9, italic=True, color="333333")
    f_hdr    = Font(name=font_name, size=8, bold=True, color="FFFFFF")
    f_grp    = Font(name=font_name, size=8.5, bold=True, color="FFFFFF")
    f_reg    = Font(name=font_name, size=8.5, color="000000")
    f_bold   = Font(name=font_name, size=8.5, bold=True, color="000000")
    f_muted  = Font(name=font_name, size=8.5, italic=True, color="7F7F7F")
    f_green  = Font(name=font_name, size=8.5, bold=True, color="375623")
    f_red    = Font(name=font_name, size=8.5, bold=True, color="C00000")
    f_amber  = Font(name=font_name, size=8.5, bold=True, color="806000")
    f_orange = Font(name=font_name, size=8.5, bold=True, color="833C0C")

    thin = Side(border_style="thin", color="BFBFBF")
    med  = Side(border_style="medium", color="184C78")
    b_all = Border(left=thin, right=thin, top=thin, bottom=thin)
    b_tot = Border(left=thin, right=thin, top=med, bottom=med)

    # =========================================================================
    # HOJA 1: RESUMEN_55_INTERSECCIONES (TODOS LOS COMPONENTES DESGLOSADOS)
    # =========================================================================
    ws1 = wb.active
    ws1.title = "RESUMEN_55_INTERSECCIONES"
    ws1.views.sheetView[0].showGridLines = True

    ws1["A1"] = "TABLA RESUMEN COMPLETA POR INTERSECCIÓN — SEMÁFOROS (S1/S3/S4) + GABINETE, COMUNICACIONES, ITS Y POSTES (55 CRUCES)"
    ws1["A1"].font = f_title
    ws1["A2"] = (
        "Conteo a nivel de unidad completa por componente de ficha de verificación (sin cableado, Bodega, Datacenter ni Lote 1). "
        "Todas las cámaras FLIR (98) en 'Sin Verificar'. Faltantes y daños observados en planillas firmadas en columnas APARTE (BA–BC). "
        "Cuadre 100% exacto: Funcionales (1.239) + No Funcionales CCD (250) + Sin Verificar incl. FLIR (428) = 1.917."
    )
    ws1["A2"].font = f_sub

    # Definición de columnas de Hoja 1 (1..48 = A..AV)
    # Cada tupla: (header, key_or_None, group_fill, semantic_type)
    # semantic_type: 'id','tot','fn','nf','sv','falt','dano','det'
    col_defs1 = [
        ("Ítem\n5.4", None, c_navy, "id"),
        ("Acta", None, c_navy, "id"),
        ("Intersección\n(Tabla 5.4)", None, c_navy, "id_left"),
        ("Ubicación Base CCD", None, c_navy, "id_left"),
        # Balance general (5..8)
        ("Insumos\nCCD", "tot", c_slate, "tot"),
        ("Funcionales", "fn", c_slate, "fn_hi"),
        ("No Func.\n(CCD)", "nf", c_slate, "nf_hi"),
        ("Sin Verif.\n(incl. FLIR)", "sv", c_slate, "sv_hi"),
        # S1 (9..12)
        ("S1\nTot", "s1_t", c_s1, "tot"),
        ("S1\nFunc", "s1_fn", c_s1, "fn"),
        ("S1\nNoFunc", "s1_nf", c_s1, "nf"),
        ("S1\nSinVer", "s1_sv", c_s1, "sv"),
        # S3 (13..16)
        ("S3\nTot", "s3_t", c_s3, "tot"),
        ("S3\nFunc", "s3_fn", c_s3, "fn"),
        ("S3\nNoFunc", "s3_nf", c_s3, "nf"),
        ("S3\nSinVer", "s3_sv", c_s3, "sv"),
        # S4 (17..20)
        ("S4\nTot", "s4_t", c_s4, "tot"),
        ("S4\nFunc", "s4_fn", c_s4, "fn"),
        ("S4\nNoFunc", "s4_nf", c_s4, "nf"),
        ("S4\nSinVer", "s4_sv", c_s4, "sv"),
        # Gabinete y Control (21..30)
        ("Ctrl\nFunc", "ctrl_fn", c_gab, "fn"),
        ("Ctrl\nNoFunc", "ctrl_nf", c_gab, "nf"),
        ("Ctrl\nSinVer", "ctrl_sv", c_gab, "sv"),
        ("Gabinete\nFunc", "gab_fn", c_gab, "fn"),
        ("UPS\nFunc", "ups_fn", c_gab, "fn"),
        ("UPS\nNoFunc", "ups_nf", c_gab, "nf"),
        ("UPS\nSinVer", "ups_sv", c_gab, "sv"),
        ("Switch\nFunc", "sw_fn", c_gab, "fn"),
        ("Switch\nNoFunc", "sw_nf", c_gab, "nf"),
        ("Switch\nSinVer", "sw_sv", c_gab, "sv"),
        # Comunicaciones / Fibra en Gabinete (31..41)
        ("Digi\nFunc", "digi_fn", c_com, "fn"),
        ("Digi\nNoFunc", "digi_nf", c_com, "nf"),
        ("Digi\nSinVer", "digi_sv", c_com, "sv"),
        ("Transc.\nFunc", "trx_fn", c_com, "fn"),
        ("Transc.\nNoFunc", "trx_nf", c_com, "nf"),
        ("Transc.\nSinVer", "trx_sv", c_com, "sv"),
        ("Pigtail\nFunc", "pig_fn", c_com, "fn"),
        ("Pigtail\nNoFunc", "pig_nf", c_com, "nf"),
        ("Pigtail\nSinVer", "pig_sv", c_com, "sv"),
        ("PatchC\nFunc", "pc_fn", c_com, "fn"),
        ("PatchC\nSinVer", "pc_sv", c_com, "sv"),
        # ITS, Peatonales y Postes (42..52)
        ("FLIR\nSinVer", "flir", c_its, "sv"),
        ("BT-WiFi\nFunc", "bt_fn", c_its, "fn"),
        ("BT-WiFi\nNoFunc", "bt_nf", c_its, "nf"),
        ("BT-WiFi\nSinVer", "bt_sv", c_its, "sv"),
        ("Actuad.\nFunc", "act_fn", c_its, "fn"),
        ("Actuad.\nNoFunc", "act_nf", c_its, "nf"),
        ("Actuad.\nSinVer", "act_sv", c_its, "sv"),
        ("Adv/Son/ANPR\nFunc", "misc_fn", c_its, "fn"),
        ("Adv/Son/ANPR\nSinVer", "misc_sv", c_its, "sv"),
        ("Postes\nFunc", "pos_fn", c_its, "fn"),
        ("Postes\nSinVer", "pos_sv", c_its, "sv"),
        # Planillas aparte (53..55)
        ("Falt.\nCampo", "falt", c_cp, "falt"),
        ("Daños\nCampo", "dano", c_cp, "dano"),
        ("Detalle Faltantes / Novedades Planillas Firmadas (Aparte)", None, c_cp, "det"),
    ]
    ncols1 = len(col_defs1)  # 55 cols (A..BC)

    groups1 = [
        (1, 4, "IDENTIFICACIÓN", c_navy),
        (5, 8, "BALANCE GENERAL (CCD)", c_slate),
        (9, 12, "SEMÁFOROS S1", c_s1),
        (13, 16, "SEMÁFOROS S3", c_s3),
        (17, 20, "SEMÁFOROS S4", c_s4),
        (21, 30, "GABINETE: CONTROLADOR, GABINETE, UPS Y SWITCH", c_gab),
        (31, 41, "COMUNICACIONES: DIGI, TRANSCEIVER, PIGTAIL Y PATCH CORD", c_com),
        (42, 52, "ITS (FLIR, BT), PEATONALES (ACTUADOR, SONORO, ADV.) Y POSTES", c_its),
        (53, 55, "PLANILLAS CAMPO (APARTE)", c_cp),
    ]
    for c1, c2, lbl, fill in groups1:
        ws1.merge_cells(start_row=3, start_column=c1, end_row=3, end_column=c2)
        cell = ws1.cell(row=3, column=c1, value=lbl)
        cell.font = f_grp
        cell.alignment = Alignment(horizontal="center", vertical="center")
        for cc in range(c1, c2 + 1):
            ws1.cell(row=3, column=cc).fill = fill
            ws1.cell(row=3, column=cc).border = b_all
    ws1.row_dimensions[3].height = 22

    for ci, (h, _, fill, _) in enumerate(col_defs1, 1):
        c = ws1.cell(row=4, column=ci, value=h)
        c.fill = fill
        c.font = f_hdr
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = b_all
    ws1.row_dimensions[4].height = 28

    start_r = 5
    r_idx = 4
    for it54, acta, inter, ubic, ctrl_sn, d, det_campo, is_empty in rows_55:
        r_idx += 1
        for ci, (_, key, _, sem) in enumerate(col_defs1, 1):
            if ci == 1: val = it54
            elif ci == 2: val = acta
            elif ci == 3: val = inter
            elif ci == 4: val = ubic or "(Sin registro CCD)"
            elif ci == ncols1: val = det_campo
            else: val = d[key]

            c = ws1.cell(row=r_idx, column=ci, value=val)
            c.border = b_all
            if is_empty:
                c.fill = gray_bg
                c.font = f_muted
                c.alignment = Alignment(horizontal="left" if sem in ("id_left", "det") else "center", vertical="center", wrap_text=(sem == "det"))
                continue

            if sem == "id":
                c.font = f_reg
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif sem == "id_left":
                c.font = f_bold if ci == 3 else f_reg
                c.alignment = Alignment(horizontal="left", vertical="center")
            elif sem == "det":
                c.font = f_orange if (d["falt"] > 0 or d["dano"] > 0) else f_muted
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            else:
                c.number_format = "#,##0"
                c.alignment = Alignment(horizontal="center", vertical="center")
                if sem == "tot":
                    c.font = f_bold if val > 0 else f_muted
                elif sem in ("fn", "fn_hi"):
                    c.font = f_green if val > 0 else f_muted
                    if sem == "fn_hi" and val > 0:
                        c.fill = green_bg
                elif sem in ("nf", "nf_hi"):
                    c.font = f_red if val > 0 else f_muted
                    if val > 0:
                        c.fill = red_bg
                elif sem in ("sv", "sv_hi"):
                    c.font = f_amber if val > 0 else f_muted
                    if sem == "sv_hi" and val > 0:
                        c.fill = amber_bg
                elif sem in ("falt", "dano"):
                    c.font = f_orange if val > 0 else f_muted
                    if val > 0:
                        c.fill = orange_bg
        ws1.row_dimensions[r_idx].height = 20 if len(det_campo) < 85 else 30

    end_r = r_idx
    r_tot = end_r + 1
    ws1.cell(row=r_tot, column=1, value="TOT")
    ws1.cell(row=r_tot, column=3, value="TOTAL CONSOLIDADO (55 INTERSECCIONES LOTE 2)")
    for ci in range(5, ncols1):
        cl = get_column_letter(ci)
        ws1.cell(row=r_tot, column=ci, value=f"=SUM({cl}{start_r}:{cl}{end_r})").number_format = "#,##0"
    ws1.cell(
        row=r_tot, column=ncols1,
        value=f"Cuadre 100%: {totals['fn']} Func + {totals['nf']} NoFunc + {totals['sv']} SinVer (98 FLIR) = {totals['tot']} | Aparte: {totals['falt']} falt., {totals['dano']} daños."
    )
    for ci, (_, _, _, sem) in enumerate(col_defs1, 1):
        c = ws1.cell(row=r_tot, column=ci)
        c.fill = tot_bg
        c.border = b_tot
        if sem in ("fn", "fn_hi"): c.font = f_green
        elif sem in ("nf", "nf_hi"): c.font = f_red
        elif sem in ("sv", "sv_hi"): c.font = f_amber
        elif sem in ("falt", "dano"): c.font = f_orange
        else: c.font = f_bold
        c.alignment = Alignment(horizontal="left" if sem in ("id_left", "det") else "center", vertical="center")
    ws1.row_dimensions[r_tot].height = 26

    ws1.freeze_panes = "E5"
    ws1.auto_filter.ref = f"A4:{get_column_letter(ncols1)}{end_r}"

    for ci, (_, _, _, sem) in enumerate(col_defs1, 1):
        if ci == 1: w = 6.5
        elif ci == 2: w = 17
        elif ci == 3: w = 22
        elif ci == 4: w = 28
        elif ci == ncols1: w = 52
        elif ci in (5, 6, 7, 8): w = 9.5
        elif ci in (49, 50): w = 10.5
        else: w = 7.2
        ws1.column_dimensions[get_column_letter(ci)].width = w

    # =========================================================================
    # HOJA 2: GABINETE_Y_PERIFERICOS (VISTA DEDICADA IMPRIMIBLE DE GABINETE + COM + ITS + POSTES)
    # =========================================================================
    ws2 = wb.create_sheet("GABINETE_Y_PERIFERICOS")
    ws2.views.sheetView[0].showGridLines = True
    ws2["A1"] = "DETALLE POR INTERSECCIÓN DE EQUIPOS DE GABINETE, COMUNICACIONES, ITS, PEATONALES Y POSTES (55 CRUCES)"
    ws2["A1"].font = f_title
    ws2["A2"] = "Convención de celda: 'F' = Funcional | 'NF' = No Funcional (Falla Comprobada CCD) | 'SV' = Sin Verificar Funcionalidad | '-' = No aplica en el cruce."
    ws2["A2"].font = f_sub

    h2 = [
        "Ítem\n5.4", "Acta", "Intersección", "Serial\nControlador",
        "Ctrl\n16G", "Ctrl\n32G", "Estado\nCtrl", "Gabinete", "UPS\n1 KVA", "Switch",
        "Wireless\n(Digi)", "Transceiver", "Pigtails", "Patch\nCord",
        "FLIR\n(SinVer)", "Bluetooth\nWiFi", "Actuador\nPeat.", "ANPR /\nSonoro / Adv.",
        "Postes\nT1 / T1X", "Postes\nT2", "Total\nGab.+Perif.",
    ]
    h2_fills = [c_navy]*4 + [c_gab]*6 + [c_com]*4 + [c_its]*6 + [c_slate]
    for ci, h in enumerate(h2, 1):
        c = ws2.cell(row=4, column=ci, value=h)
        c.fill = h2_fills[ci - 1]
        c.font = f_hdr
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = b_all
    ws2.row_dimensions[4].height = 30

    r2 = 4
    for it54, acta, inter, ubic, ctrl_sn, d, det_campo, is_empty in rows_55:
        r2 += 1
        tot_gp = d["tot"] - d["s1_t"] - d["s3_t"] - d["s4_t"]
        misc_str = []
        if d["adv_fn"]: misc_str.append(f"{d['adv_fn']} Adv(F)")
        if d["son_sv"]: misc_str.append(f"{d['son_sv']} Son(SV)")
        if d["anpr_sv"]: misc_str.append(f"{d['anpr_sv']} ANPR(SV)")

        vals2 = [
            it54, acta, inter, ctrl_sn,
            d["ctrl16_t"], d["ctrl32_t"],
            fmt_state(d["ctrl_fn"], d["ctrl_nf"], d["ctrl_sv"]),
            fmt_state(d["gab_fn"], 0, 0),
            fmt_state(d["ups_fn"], d["ups_nf"], d["ups_sv"]),
            fmt_state(d["sw_fn"], d["sw_nf"], d["sw_sv"]),
            fmt_state(d["digi_fn"], d["digi_nf"], d["digi_sv"]),
            fmt_state(d["trx_fn"], d["trx_nf"], d["trx_sv"]),
            fmt_state(d["pig_fn"], d["pig_nf"], d["pig_sv"]),
            fmt_state(d["pc_fn"], 0, d["pc_sv"]),
            f"{d['flir']} SV" if d["flir"] else "-",
            fmt_state(d["bt_fn"], d["bt_nf"], d["bt_sv"]),
            fmt_state(d["act_fn"], d["act_nf"], d["act_sv"]),
            ", ".join(misc_str) if misc_str else "-",
            d["pt1_t"], d["pt2_t"], tot_gp,
        ]
        for ci, val in enumerate(vals2, 1):
            c = ws2.cell(row=r2, column=ci, value=val)
            c.border = b_all
            if is_empty:
                c.fill = gray_bg; c.font = f_muted
                c.alignment = Alignment(horizontal="left" if ci == 3 else "center", vertical="center")
                continue
            if ci == 3:
                c.font = f_bold; c.alignment = Alignment(horizontal="left", vertical="center")
            elif ci in (1, 2, 4):
                c.font = f_reg; c.alignment = Alignment(horizontal="center", vertical="center")
            elif ci in (5, 6, 19, 20, 21):
                c.number_format = "#,##0"
                c.font = f_bold if val > 0 else f_muted
                c.alignment = Alignment(horizontal="center", vertical="center")
            else:
                s = str(val)
                c.alignment = Alignment(horizontal="center", vertical="center")
                if "NF" in s:
                    c.font = f_red; c.fill = red_bg
                elif "SV" in s:
                    c.font = f_amber; c.fill = amber_bg
                elif "Func" in s or "(F)" in s:
                    c.font = f_green
                else:
                    c.font = f_muted
        ws2.row_dimensions[r2].height = 20

    r2_tot = r2 + 1
    ws2.cell(row=r2_tot, column=1, value="TOT")
    ws2.cell(row=r2_tot, column=3, value="TOTAL EQUIPOS GABINETE, COMUNICACIONES, ITS Y POSTES (55 CRUCES)")
    ws2.cell(row=r2_tot, column=5, value=f"=SUM(E5:E{r2})").number_format = "#,##0"
    ws2.cell(row=r2_tot, column=6, value=f"=SUM(F5:F{r2})").number_format = "#,##0"
    ws2.cell(row=r2_tot, column=7, value=fmt_state(totals["ctrl_fn"], totals["ctrl_nf"], totals["ctrl_sv"]))
    ws2.cell(row=r2_tot, column=8, value=fmt_state(totals["gab_fn"], 0, 0))
    ws2.cell(row=r2_tot, column=9, value=fmt_state(totals["ups_fn"], totals["ups_nf"], totals["ups_sv"]))
    ws2.cell(row=r2_tot, column=10, value=fmt_state(totals["sw_fn"], totals["sw_nf"], totals["sw_sv"]))
    ws2.cell(row=r2_tot, column=11, value=fmt_state(totals["digi_fn"], totals["digi_nf"], totals["digi_sv"]))
    ws2.cell(row=r2_tot, column=12, value=fmt_state(totals["trx_fn"], totals["trx_nf"], totals["trx_sv"]))
    ws2.cell(row=r2_tot, column=13, value=fmt_state(totals["pig_fn"], totals["pig_nf"], totals["pig_sv"]))
    ws2.cell(row=r2_tot, column=14, value=fmt_state(totals["pc_fn"], 0, totals["pc_sv"]))
    ws2.cell(row=r2_tot, column=15, value=f"{totals['flir']} SV")
    ws2.cell(row=r2_tot, column=16, value=fmt_state(totals["bt_fn"], totals["bt_nf"], totals["bt_sv"]))
    ws2.cell(row=r2_tot, column=17, value=fmt_state(totals["act_fn"], totals["act_nf"], totals["act_sv"]))
    ws2.cell(row=r2_tot, column=18, value=f"{totals['adv_fn']}F / {totals['son_sv']+totals['anpr_sv']}SV")
    ws2.cell(row=r2_tot, column=19, value=f"=SUM(S5:S{r2})").number_format = "#,##0"
    ws2.cell(row=r2_tot, column=20, value=f"=SUM(T5:T{r2})").number_format = "#,##0"
    ws2.cell(row=r2_tot, column=21, value=f"=SUM(U5:U{r2})").number_format = "#,##0"

    for ci in range(1, 22):
        c = ws2.cell(row=r2_tot, column=ci)
        c.fill = tot_bg; c.border = b_tot; c.font = f_bold
        c.alignment = Alignment(horizontal="left" if ci == 3 else "center", vertical="center")
    ws2.row_dimensions[r2_tot].height = 25

    ws2.freeze_panes = "E5"
    ws2.auto_filter.ref = f"A4:U{r2}"
    w2_list = [7, 17, 22, 13, 6.5, 6.5, 11, 9.5, 11, 11, 11, 11, 11, 10, 9.5, 11, 11, 14, 9, 8.5, 11]
    for ci, w in enumerate(w2_list, 1):
        ws2.column_dimensions[get_column_letter(ci)].width = w

    # =========================================================================
    # HOJA 3: RESUMEN_POR_ACTA (FÓRMULAS =SUMIF DINÁMICAS A HOJA 1)
    # =========================================================================
    ws3 = wb.create_sheet("RESUMEN_POR_ACTA")
    ws3.views.sheetView[0].showGridLines = True
    ws3["A1"] = "RESUMEN CONSOLIDADO POR ACTA — SEMÁFOROS, GABINETE, COMUNICACIONES, ITS Y PLANILLAS"
    ws3["A1"].font = f_title
    ws3["A2"] = "Calculado dinámicamente con fórmulas =SUMIF() desde la hoja 'RESUMEN_55_INTERSECCIONES'."
    ws3["A2"].font = f_sub

    # Columnas en Hoja 3 (totales por familia + estado general + planillas aparte)
    sh1 = "RESUMEN_55_INTERSECCIONES"
    h3_spec = [
        ("Acta Consolidada", None, c_navy),
        ("Cruces", "COUNT", c_navy),
        ("Insumos\nCCD", "E", c_slate),
        ("Func.", "F", c_slate),
        ("No Func.\n(CCD)", "G", c_slate),
        ("Sin Verif.\n(incl. FLIR)", "H", c_slate),
        ("S1\nNoFunc", "K", c_s1),
        ("S3\nNoFunc", "O", c_s3),
        ("S4\nNoFunc", "S", c_s4),
        ("Ctrl\n(Tot)", "U+V+W", c_gab),
        ("Gab.\n(Tot)", "X", c_gab),
        ("UPS\n(Tot)", "Y+Z+AA", c_gab),
        ("Switch\n(Tot)", "AB+AC+AD", c_gab),
        ("Digi\n(Tot)", "AE+AF+AG", c_com),
        ("Transc.\n(Tot)", "AH+AI+AJ", c_com),
        ("Pigtail\n(Tot)", "AK+AL+AM", c_com),
        ("PatchC\n(Tot)", "AN+AO", c_com),
        ("FLIR\n(SinVer)", "AP", c_its),
        ("BT-WiFi\n(Tot)", "AQ+AR+AS", c_its),
        ("Actuad.\n(Tot)", "AT+AU+AV", c_its),
        ("Postes\n(Tot)", "AY+AZ", c_its),
        ("Falt.\nCampo", "BA", c_cp),
        ("Daños\nCampo", "BB", c_cp),
    ]
    for ci, (h, _, fl) in enumerate(h3_spec, 1):
        c = ws3.cell(row=4, column=ci, value=h)
        c.fill = fl; c.font = f_hdr
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = b_all
    ws3.row_dimensions[4].height = 30

    actas_list = [
        "Acta 1 (No. 086)",
        "Acta 2 (No. 095)",
        "Acta 3 (Corredores 2, 5 y 6)",
        "Acta 4 (Corredores 3 y 4)",
    ]
    for r_a, aname in enumerate(actas_list, 5):
        ws3.cell(row=r_a, column=1, value=aname).font = f_bold
        for ci, (_, expr, _) in enumerate(h3_spec[1:], 2):
            if expr == "COUNT":
                f_str = f'=COUNTIF({sh1}!$B${start_r}:$B${end_r}, A{r_a})'
            else:
                cols = expr.split("+")
                f_str = "=" + "+".join(
                    f'SUMIF({sh1}!$B${start_r}:$B${end_r}, A{r_a}, {sh1}!{cl}${start_r}:{cl}${end_r})'
                    for cl in cols
                )
            c = ws3.cell(row=r_a, column=ci, value=f_str)
            c.number_format = "#,##0"
            c.alignment = Alignment(horizontal="center", vertical="center")
            c.font = f_green if ci == 4 else (f_red if ci in (5, 7, 8, 9) else (f_amber if ci in (6, 18) else (f_orange if ci in (22, 23) else f_reg)))
        for ci in range(1, len(h3_spec) + 1):
            ws3.cell(row=r_a, column=ci).border = b_all
        ws3.row_dimensions[r_a].height = 22

    r3_tot = 9
    ws3.cell(row=r3_tot, column=1, value="TOTAL GENERAL (4 ACTAS — 55 CRUCES)")
    for ci in range(2, len(h3_spec) + 1):
        cl = get_column_letter(ci)
        ws3.cell(row=r3_tot, column=ci, value=f"=SUM({cl}5:{cl}8)").number_format = "#,##0"
    for ci in range(1, len(h3_spec) + 1):
        c = ws3.cell(row=r3_tot, column=ci)
        c.fill = tot_bg; c.border = b_tot; c.font = f_bold
        c.alignment = Alignment(horizontal="left" if ci == 1 else "center", vertical="center")
    ws3.row_dimensions[r3_tot].height = 25

    ws3.column_dimensions["A"].width = 32
    for ci in range(2, len(h3_spec) + 1):
        ws3.column_dimensions[get_column_letter(ci)].width = 9.5

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    wb.save(OUT_PATH)

    print("=" * 78)
    print(f"EXCEL ACTUALIZADO CON GABINETE + COMUNICACIONES + ITS + POSTES: {FILE_NAME}")
    print("=" * 78)
    print(f"  TOTAL CCD          : {totals['tot']} (= {totals['fn']} Func + {totals['nf']} NoFunc + {totals['sv']} SinVer)")
    print(f"  Semáforos          : S1={totals['s1_t']} ({totals['s1_nf']} NF) | S3={totals['s3_t']} ({totals['s3_nf']} NF) | S4={totals['s4_t']} ({totals['s4_nf']} NF)")
    print(f"  Gabinete/Control   : Ctrl={totals['ctrl_t']} (16G:{totals['ctrl16_t']}, 32G:{totals['ctrl32_t']} | {totals['ctrl_fn']}F/{totals['ctrl_nf']}NF/{totals['ctrl_sv']}SV) | Gab={totals['gab_fn']} | UPS={totals['ups_t']} ({totals['ups_nf']}NF) | Sw={totals['sw_t']} ({totals['sw_nf']}NF)")
    print(f"  Comunicaciones     : Digi={totals['digi_t']} ({totals['digi_nf']}NF) | Transc={totals['trx_t']} ({totals['trx_nf']}NF) | Pigtail={totals['pig_t']} ({totals['pig_nf']}NF) | PatchC={totals['pc_t']}")
    print(f"  ITS/Peat./Postes   : FLIR={totals['flir']} SV | BT={totals['bt_t']} ({totals['bt_nf']}NF) | Actuad={totals['act_t']} ({totals['act_nf']}NF) | Adv={totals['adv_fn']} | Son={totals['son_sv']} | ANPR={totals['anpr_sv']} | Postes={totals['pos_t']} (T1:{totals['pt1_t']}, T2:{totals['pt2_t']})")
    print(f"  APARTE Planillas   : {totals['falt']} faltantes | {totals['dano']} daños campo")
    print("=" * 78)

    creds = Credentials.from_authorized_user_file(TOKEN_PATH)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    drive = build("drive", "v3", credentials=creds)
    media = MediaFileUpload(OUT_PATH, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", resumable=True)
    up = drive.files().update(fileId=DRIVE_FILE_ID, media_body=media, fields="id,name,webViewLink").execute()
    print("ACTUALIZADO IN-PLACE EN DRIVE:", up)


if __name__ == "__main__":
    main()
