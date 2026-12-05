#!/usr/bin/env python3
"""
Generador del Consolidado de Validación CCD por Intersección (55 Cruces - Lote 2).
Sin filtros excluyentes de intersecciones: muestra las 55 intersecciones del Lote 2
en vía pública (excluyendo cableado, bodega, datacenter, estaciones de aire y Lote 1),
desglosando exactamente:
  - Total Insumos (CCD)
  - Verificados Físicamente (CCD)
  - Validados Funcionalmente (Funcional + No Funcional Falla Comprobada)
  - Funcional / Total
  - No Funcional (Falla Comprobada) / Total
  - Sin Verificar Funcionalidad / Total
  - No Funcional (Total Literal CCD = Falla Comprobada + Sin Verificar) / Total

Actualiza in-place el archivo en Google Drive (ID: 1F2T5pNXqdRbGmtgDU6BaGA5FsjVol_66).
"""
import json
import sqlite3
from collections import Counter
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

DB_PATH = "/root/hermes-agent/inventario_ssi.db"
M55_PATH = "/root/hermes-agent/master_55_intersecciones.json"
OUT_PATH = "/root/hermes-agent/entregables_binarios/CONSOLIDADO_INSUMOS_NO_FUNCIONALES_POR_INTERSECCION_CCD_SSI_2026.xlsx"
DRIVE_FILE_ID = "1F2T5pNXqdRbGmtgDU6BaGA5FsjVol_66"
TOKEN_PATH = "/root/.hermes/google_token.json"

# Exclusiones solicitadas explícitamente:
# 1) Cableado eléctrico/fibra y empalmes
EXCL_ITEMS = {
    "4.1.4.17", "4.1.4.18", "4.1.4.20",  # Cableado semafórico
    "4.1.7.4", "4.1.7.5",                # Fibra óptica / fusiones
    "4.1.8.16",                          # Postes SM / cableado
    "4.1.2.23",                          # Cableado estructurado datacenter
}
# 2) Bodega, Datacenter, Estaciones de aire y Lote 1 (Actros C25 K98/K99 y C25/26 K12)
EXCL_UBICS = {
    "BODEGA-CALI",
    "SECRETARÍA DE MOVILIDAD",
    "EN LA CIUDAD",
    "CALLE 25 con CARRERA 98",
    "CALLE  25 con CARRERA 99",
    "CALLE 25 y 26con CARRERA 12",
}


def get_effective_obs(r):
    """Recupera la observación efectiva (incluye 1 caso de C16 K66 donde CCD escribió el daño en Col 26)."""
    obs = str(r["observaciones"] or "").strip()
    if r["ubicación"] == "CALLE 16 con CARRERA66" and r["item"] == "4.1.4.8" and not obs:
        return "Led rojo no funciona"
    return obs


def classify_non_functional(estado_literal, obs_raw):
    """
    Para los registros que CCD NO marcó como 'Instalado Funcional', determina si:
      - 'No Funcional (Falla Comprobada)': CCD comprobó explícitamente falla, daño,
        LED averiado, vandalismo, hurto, incompleto o no enciende por ningún medio.
      - 'Sin Verificar Funcionalidad': CCD no pudo validar funcionamiento en campo
        (observación en blanco en cruce apagado/SM, interfaz bloqueada, equipo apagado
        al momento de la intervención, 'no se puede validar', 'no se verifica').
    """
    obs = str(obs_raw or "").strip().lower()
    est = str(estado_literal or "").strip().lower()

    # Incompleto (actuadores sin placa por vandalismo) -> Falla comprobada
    if est == "incompleto":
        return "No Funcional (Falla Comprobada)"

    # Observación vacía en un registro marcado 'Instalado no funcional' -> Sin Verificar
    if not obs:
        return "Sin Verificar Funcionalidad"

    # Evidencia explícita de daño físico / falla comprobada que prevalece sobre texto de bloqueo
    proven_keywords = [
        "dañado",
        "cables cortados",
        "por ningun medio",
        "falta placa",
        "falta por hurto",
        "cable abierto",
        "almacenado no funcional",
        "vandalismo",
        "vandalizado",
    ]
    if any(k in obs for k in proven_keywords):
        # Excepción puntual: "no se puede validar funcionamiento debido a vandalismo" o
        # "interfaz bloqueada ... contratista afirma que el cable de la interfaz fue vandalizado"
        # Si dice explícitamente "no se puede validar", prima la imposibilidad de validación
        if "no se puede validar" in obs:
            return "Sin Verificar Funcionalidad"
        return "No Funcional (Falla Comprobada)"

    # Patrones claros de equipo no verificado funcionalmente (apagado / interfaz bloqueada / no se verifica)
    unval_patterns = [
        "no se puede validar",
        "interfaz bloqueada",
        "interfaz esta bloqueada",
        "no se observa el funcionamiento",
        "instalado funcional, pero al validar",
        "se encuentra funcional , pero a la hora",
        "no esta encendido al realizar el inventario",
        "no se encuentra encendido",
        "no se encuentra endendido",
        "no se encuentra encendida",
        "no se evidencia funcionamiento o encendido",
        "no se verifica que este encendido",
        "no esta instalado ni encendido",
    ]
    if any(p in obs for p in unval_patterns) or obs == "sin energia":
        return "Sin Verificar Funcionalidad"

    return "No Funcional (Falla Comprobada)"


def classify_row(r):
    """Retorna (clasificacion_final, obs_efectiva)."""
    est = str(r["estado_funcional_del_insumo"] or "").strip()
    obs = get_effective_obs(r)
    if est == "Instalado Funcional":
        return "Funcional", obs
    return classify_non_functional(est, obs), obs


def fmt_ratio(num, den):
    if den == 0:
        return "0 / 0"
    return f"{num} / {den}"


def main():
    with open(M55_PATH, "r", encoding="utf-8") as f:
        m55 = json.load(f)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    summary_rows = []
    item_group_rows = []
    unit_rows = []

    # Totales de control para verificación en consola
    grand_tot = 0
    grand_func = 0
    grand_falla = 0
    grand_sin_ver = 0
    grand_nf_ccd = 0
    grand_val_func = 0

    for loc in m55:
        item_54 = loc["item"]
        inter_name = loc["interseccion"]
        acta = loc.get("acta", "")
        ubic_db = loc.get("ubicacion_db") or ""
        cond_54 = loc.get("condicion_5_4", "")
        mod_54 = loc.get("equipos_5_4", "")

        # #47 C28XTV 25 comparte ubicación con #54 C30XTV 25 ('TRANSVERSAL 25 con CALLE 28 y 30').
        # Se contabilizan los 4 insumos únicamente en #54 para evitar doble conteo.
        if item_54 == 47:
            summary_rows.append({
                "loc": loc,
                "tot": 0, "verif_fis": 0, "val_func": 0,
                "func": 0, "falla": 0, "sin_ver": 0, "nf_ccd": 0,
                "notas": "Insumos agrupados por CCD bajo 'TRANSVERSAL 25 con CALLE 28 y 30' y contabilizados en el ítem #54 (C30XTV 25) para evitar doble conteo.",
                "shared_or_empty": True,
            })
            continue

        if not ubic_db or ubic_db in EXCL_UBICS:
            summary_rows.append({
                "loc": loc,
                "tot": 0, "verif_fis": 0, "val_func": 0,
                "func": 0, "falla": 0, "sin_ver": 0, "nf_ccd": 0,
                "notas": "Sin registros de equipos Lote 2 en la base oficial de inventario físico de CCD.",
                "shared_or_empty": True,
            })
            continue

        cur.execute(
            "SELECT * FROM inventario_ssi WHERE ubicación = ? ORDER BY item, rowid",
            (ubic_db,),
        )
        all_rows = [r for r in cur.fetchall() if str(r["item"] or "").strip() not in EXCL_ITEMS]

        if not all_rows:
            summary_rows.append({
                "loc": loc,
                "tot": 0, "verif_fis": 0, "val_func": 0,
                "func": 0, "falla": 0, "sin_ver": 0, "nf_ccd": 0,
                "notas": "Sin registros de equipos en la base oficial de inventario físico de CCD (cruce no inventariado por CCD).",
                "shared_or_empty": True,
            })
            continue

        c_tot = 0
        c_func = 0
        c_falla = 0
        c_sin_ver = 0
        falla_summary = Counter()
        sin_ver_summary = Counter()

        # Agrupar por ítem contractual dentro del cruce
        by_item = {}
        for r in all_rows:
            it_code = str(r["item"] or "").strip()
            by_item.setdefault(it_code, []).append(r)

        for it_code in sorted(by_item.keys()):
            rows_it = by_item[it_code]
            g_tot = len(rows_it)
            g_func = 0
            g_falla = 0
            g_sin_ver = 0
            obs_counter = Counter()

            for r in rows_it:
                cls, eff_obs = classify_row(r)
                if cls == "Funcional":
                    g_func += 1
                elif cls == "No Funcional (Falla Comprobada)":
                    g_falla += 1
                    lbl = f"{r['descripción']}: {eff_obs}" if eff_obs else f"{r['descripción']} (sin detalle)"
                    falla_summary[lbl] += 1
                    obs_counter[f"[FALLA] {eff_obs or r['estado_funcional_del_insumo']}"] += 1
                else:
                    g_sin_ver += 1
                    short_obs = eff_obs if eff_obs else "Sin observación CCD (cruce apagado / SM)"
                    sin_ver_summary[short_obs] += 1
                    obs_counter[f"[SIN VERIF.] {short_obs}"] += 1

                unit_rows.append((loc, r, cls, eff_obs))

            g_nf_ccd = g_falla + g_sin_ver
            g_val_func = g_func + g_falla

            c_tot += g_tot
            c_func += g_func
            c_falla += g_falla
            c_sin_ver += g_sin_ver

            obs_text = "; ".join(f"({cnt}x) {txt}" for txt, cnt in obs_counter.most_common()) if obs_counter else "Todos funcionales según CCD"

            first_r = rows_it[0]
            marcas = sorted({str(r["marca"] or "").strip() for r in rows_it if str(r["marca"] or "").strip()})
            modelos = sorted({str(r["modelo"] or "").strip() for r in rows_it if str(r["modelo"] or "").strip()})

            item_group_rows.append({
                "loc": loc,
                "item_code": it_code,
                "desc": first_r["descripción"],
                "marca": " / ".join(marcas) or "-",
                "modelo": " / ".join(modelos) or "-",
                "tot": g_tot,
                "val_func": g_val_func,
                "func": g_func,
                "falla": g_falla,
                "sin_ver": g_sin_ver,
                "nf_ccd": g_nf_ccd,
                "obs": obs_text,
            })

        c_nf_ccd = c_falla + c_sin_ver
        c_val_func = c_func + c_falla

        assert c_func + c_falla + c_sin_ver == c_tot, f"Mismatch en {ubic_db}"
        assert c_val_func + c_sin_ver == c_tot, f"Val+SinVer mismatch en {ubic_db}"

        parts = []
        if c_falla > 0:
            top_f = "; ".join(f"({cnt}x) {txt}" for txt, cnt in falla_summary.most_common(4))
            parts.append(f"FALLAS ({c_falla}): {top_f}")
        if c_sin_ver > 0:
            top_s = "; ".join(f"({cnt}x) {txt}" for txt, cnt in sin_ver_summary.most_common(3))
            parts.append(f"SIN VERIFICAR ({c_sin_ver}): {top_s}")
        if not parts:
            parts.append("100% de los insumos inventariados reportados como 'Instalado Funcional' por CCD.")

        summary_rows.append({
            "loc": loc,
            "tot": c_tot,
            "verif_fis": c_tot,  # 100% VERIFICACIÓN = SI en CCD
            "val_func": c_val_func,
            "func": c_func,
            "falla": c_falla,
            "sin_ver": c_sin_ver,
            "nf_ccd": c_nf_ccd,
            "notas": " | ".join(parts),
            "shared_or_empty": False,
        })

        grand_tot += c_tot
        grand_func += c_func
        grand_falla += c_falla
        grand_sin_ver += c_sin_ver
        grand_nf_ccd += c_nf_ccd
        grand_val_func += c_val_func

    assert grand_func + grand_falla + grand_sin_ver == grand_tot
    assert grand_val_func + grand_sin_ver == grand_tot
    assert len(summary_rows) == 55

    # =========================================================================
    # CONSTRUCCIÓN DEL LIBRO EXCEL
    # =========================================================================
    wb = openpyxl.Workbook()
    font_family = "Arial"

    # Paleta sobria y profesional
    hdr_fill = PatternFill(start_color="184C78", end_color="184C78", fill_type="solid")
    sub_hdr_fill = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
    blue_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    green_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    red_fill = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
    amber_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
    rose_fill = PatternFill(start_color="F8CBAD", end_color="F8CBAD", fill_type="solid")
    gray_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
    tot_fill = PatternFill(start_color="D9D9D9", end_color="D9D9D9", fill_type="solid")

    hdr_font = Font(name=font_family, size=9, bold=True, color="FFFFFF")
    title_font = Font(name=font_family, size=12, bold=True, color="184C78")
    sub_font = Font(name=font_family, size=9, italic=True, color="333333")
    bold_font = Font(name=font_family, size=9, bold=True, color="000000")
    reg_font = Font(name=font_family, size=9, color="000000")
    muted_font = Font(name=font_family, size=9, italic=True, color="666666")
    blue_bold = Font(name=font_family, size=9, bold=True, color="1F4E78")
    green_bold = Font(name=font_family, size=9, bold=True, color="375623")
    red_bold = Font(name=font_family, size=9, bold=True, color="C00000")
    amber_bold = Font(name=font_family, size=9, bold=True, color="806000")

    thin_side = Side(border_style="thin", color="BFBFBF")
    med_top = Side(border_style="medium", color="184C78")
    border_all = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
    border_tot = Border(left=thin_side, right=thin_side, top=med_top, bottom=med_top)

    # =========================================================================
    # HOJA 1: 1_RESUMEN_55_INTERSECCIONES
    # =========================================================================
    ws1 = wb.active
    ws1.title = "1_RESUMEN_55_INTERSECCIONES"
    ws1.views.sheetView[0].showGridLines = True

    ws1["A1"] = "CONSOLIDADO COMPLETO DE VALIDACIÓN CCD — 55 INTERSECCIONES LOTE 2 EN VÍA PÚBLICA (SIN FILTROS EXCLUYENTES)"
    ws1["A1"].font = title_font
    ws1["A2"] = (
        f"Alcance: Todas las 55 intersecciones del Lote 2 ({grand_tot:,} insumos en vía). "
        "Excluye: cableado, Bodega, Datacenter, Estaciones de Aire y Lote 1 (C25 K98/K99 y C25/26 K12). "
        "Identidad exacta por cruce: Funcional + No Funcional (Falla Comprobada) + Sin Verificar Funcionalidad = Total Insumos (100%)."
    )
    ws1["A2"].font = sub_font

    headers1 = [
        "Ítem\n5.4",
        "Acta\nVerificación",
        "Intersección\n(Tabla 5.4)",
        "Ubicación Oficial\nBase CCD",
        "Total\nInsumos\n(CCD)",
        "Verificados\nFísicamente\n(CCD)",
        "Validados\nFuncionalmente\n(Func. + Falla)",
        "Funcional /\nTotal",
        "No Funcional\n(Falla Comprob.) /\nTotal",
        "Sin Verificar\nFuncionalidad /\nTotal",
        "No Funcional\n(Literal CCD) /\nTotal",
        "Cant.\nValidados\nFunc.",
        "Cant.\nFuncional",
        "Cant. No Func.\n(Falla\nComprob.)",
        "Cant.\nSin\nVerificar",
        "Cant. No Func.\n(Literal\nCCD)",
        "Condición Cruce\n(Tabla 5.4)",
        "Modalidad\n(Tabla 5.4)",
        "Resumen de Hallazgos CCD y Notas de Verificación",
    ]
    r1 = 4
    for col_i, h in enumerate(headers1, 1):
        c = ws1.cell(row=r1, column=col_i, value=h)
        c.fill = sub_hdr_fill if col_i in (12, 13, 14, 15, 16) else hdr_fill
        c.font = hdr_font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border_all
    ws1.row_dimensions[r1].height = 38

    start_row1 = 5
    for sr in summary_rows:
        r1 += 1
        loc = sr["loc"]
        t = sr["tot"]
        vals = [
            loc["item"],
            loc.get("acta", ""),
            loc["interseccion"],
            loc.get("ubicacion_db") or "(Sin registro CCD)",
            t,
            fmt_ratio(sr["verif_fis"], t),
            fmt_ratio(sr["val_func"], t),
            fmt_ratio(sr["func"], t),
            fmt_ratio(sr["falla"], t),
            fmt_ratio(sr["sin_ver"], t),
            fmt_ratio(sr["nf_ccd"], t),
            sr["val_func"],
            sr["func"],
            sr["falla"],
            sr["sin_ver"],
            sr["nf_ccd"],
            loc.get("condicion_5_4", ""),
            loc.get("equipos_5_4", ""),
            sr["notas"],
        ]
        for col_i, val in enumerate(vals, 1):
            c = ws1.cell(row=r1, column=col_i, value=val)
            c.border = border_all
            if sr["shared_or_empty"]:
                c.fill = gray_fill
                c.font = muted_font
                c.alignment = Alignment(
                    horizontal="center" if col_i in (1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18) else "left",
                    vertical="center",
                    wrap_text=(col_i == 19),
                )
                continue

            if col_i in (1, 2, 17, 18):
                c.font = reg_font
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_i in (3, 4):
                c.font = bold_font if col_i == 3 else reg_font
                c.alignment = Alignment(horizontal="left", vertical="center")
            elif col_i == 5:
                c.font = bold_font
                c.alignment = Alignment(horizontal="center", vertical="center")
                c.number_format = "#,##0"
            elif col_i == 6:
                c.font = reg_font
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_i == 7:
                c.font = blue_bold
                c.fill = blue_fill
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_i == 8:
                c.font = green_bold if sr["func"] > 0 else muted_font
                if sr["func"] > 0:
                    c.fill = green_fill
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_i == 9:
                c.font = red_bold if sr["falla"] > 0 else muted_font
                if sr["falla"] > 0:
                    c.fill = red_fill
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_i == 10:
                c.font = amber_bold if sr["sin_ver"] > 0 else muted_font
                if sr["sin_ver"] > 0:
                    c.fill = amber_fill
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_i == 11:
                c.font = red_bold if sr["nf_ccd"] > 0 else muted_font
                if sr["nf_ccd"] > 0:
                    c.fill = rose_fill
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_i in (12, 13, 14, 15, 16):
                c.font = reg_font
                c.alignment = Alignment(horizontal="center", vertical="center")
                c.number_format = "#,##0"
            else:
                c.font = reg_font
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

        ws1.row_dimensions[r1].height = 24 if len(sr["notas"]) < 110 else 36

    end_row1 = r1
    # Fila TOTAL con fórmulas SUM nativas
    r1 += 1
    ws1.cell(row=r1, column=1, value="TOTAL").font = bold_font
    ws1.cell(row=r1, column=3, value="TOTAL CONSOLIDADO (55 INTERSECCIONES LOTE 2)").font = bold_font
    ws1.cell(row=r1, column=5, value=f"=SUM(E{start_row1}:E{end_row1})").number_format = "#,##0"
    ws1.cell(row=r1, column=6, value=fmt_ratio(grand_tot, grand_tot))
    ws1.cell(row=r1, column=7, value=fmt_ratio(grand_val_func, grand_tot))
    ws1.cell(row=r1, column=8, value=fmt_ratio(grand_func, grand_tot))
    ws1.cell(row=r1, column=9, value=fmt_ratio(grand_falla, grand_tot))
    ws1.cell(row=r1, column=10, value=fmt_ratio(grand_sin_ver, grand_tot))
    ws1.cell(row=r1, column=11, value=fmt_ratio(grand_nf_ccd, grand_tot))
    ws1.cell(row=r1, column=12, value=f"=SUM(L{start_row1}:L{end_row1})").number_format = "#,##0"
    ws1.cell(row=r1, column=13, value=f"=SUM(M{start_row1}:M{end_row1})").number_format = "#,##0"
    ws1.cell(row=r1, column=14, value=f"=SUM(N{start_row1}:N{end_row1})").number_format = "#,##0"
    ws1.cell(row=r1, column=15, value=f"=SUM(O{start_row1}:O{end_row1})").number_format = "#,##0"
    ws1.cell(row=r1, column=16, value=f"=SUM(P{start_row1}:P{end_row1})").number_format = "#,##0"
    pct_val = grand_val_func / grand_tot * 100
    pct_fn = grand_func / grand_tot * 100
    pct_fl = grand_falla / grand_tot * 100
    pct_sv = grand_sin_ver / grand_tot * 100
    ws1.cell(
        row=r1,
        column=19,
        value=(
            f"Validados Func.: {pct_val:.1f}% | Funcional: {pct_fn:.1f}% | "
            f"No Func. (Falla Comprob.): {pct_fl:.1f}% | Sin Verificar: {pct_sv:.1f}%"
        ),
    )

    for col_i in range(1, len(headers1) + 1):
        c = ws1.cell(row=r1, column=col_i)
        c.fill = tot_fill
        c.border = border_tot
        if col_i == 7:
            c.font = blue_bold
        elif col_i == 8:
            c.font = green_bold
        elif col_i in (9, 11):
            c.font = red_bold
        elif col_i == 10:
            c.font = amber_bold
        else:
            c.font = bold_font
        c.alignment = Alignment(
            horizontal="center" if col_i not in (3, 4, 19) else "left",
            vertical="center",
        )
    ws1.row_dimensions[r1].height = 28

    ws1.freeze_panes = "E5"
    ws1.auto_filter.ref = f"A4:S{end_row1}"

    # =========================================================================
    # HOJA 2: 2_POR_INTERSECCION_E_ITEM
    # =========================================================================
    ws2 = wb.create_sheet(title="2_POR_INTERSECCION_E_ITEM")
    ws2.views.sheetView[0].showGridLines = True

    ws2["A1"] = f"DESGLOSE COMPLETO POR INTERSECCIÓN E ÍTEM CONTRACTUAL — TODOS LOS {grand_tot:,} INSUMOS LOTE 2 EN VÍA"
    ws2["A1"].font = title_font
    ws2["A2"] = "Muestra cada tipo de equipo instalado en cada una de las intersecciones del Lote 2 con su conteo exacto de Funcional, No Funcional (Falla Comprobada) y Sin Verificar."
    ws2["A2"].font = sub_font

    headers2 = [
        "Ítem 5.4",
        "Acta",
        "Intersección (Tabla 5.4)",
        "Ubicación CCD",
        "Ítem\nContractual",
        "Descripción del Insumo",
        "Marca",
        "Modelo",
        "Total\nÍtem",
        "Validados Func. /\nTotal",
        "Funcional /\nTotal",
        "No Func. (Falla) /\nTotal",
        "Sin Verificar /\nTotal",
        "No Func. (Literal CCD) /\nTotal",
        "Cant.\nFuncional",
        "Cant.\nNo Func.\n(Falla)",
        "Cant.\nSin\nVerificar",
        "Observaciones y Hallazgos CCD",
    ]
    r2 = 4
    for col_i, h in enumerate(headers2, 1):
        c = ws2.cell(row=r2, column=col_i, value=h)
        c.fill = sub_hdr_fill if col_i in (15, 16, 17) else hdr_fill
        c.font = hdr_font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border_all
    ws2.row_dimensions[r2].height = 34

    start_row2 = 5
    for gr in item_group_rows:
        r2 += 1
        loc = gr["loc"]
        t = gr["tot"]
        vals2 = [
            loc["item"],
            loc.get("acta", ""),
            loc["interseccion"],
            loc["ubicacion_db"],
            gr["item_code"],
            gr["desc"],
            gr["marca"],
            gr["modelo"],
            t,
            fmt_ratio(gr["val_func"], t),
            fmt_ratio(gr["func"], t),
            fmt_ratio(gr["falla"], t),
            fmt_ratio(gr["sin_ver"], t),
            fmt_ratio(gr["nf_ccd"], t),
            gr["func"],
            gr["falla"],
            gr["sin_ver"],
            gr["obs"],
        ]
        for col_i, val in enumerate(vals2, 1):
            c = ws2.cell(row=r2, column=col_i, value=val)
            c.border = border_all
            if col_i == 10:
                c.font = blue_bold
                c.fill = blue_fill
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_i == 11:
                c.font = green_bold if gr["func"] > 0 else muted_font
                if gr["func"] > 0:
                    c.fill = green_fill
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_i == 12:
                c.font = red_bold if gr["falla"] > 0 else muted_font
                if gr["falla"] > 0:
                    c.fill = red_fill
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_i == 13:
                c.font = amber_bold if gr["sin_ver"] > 0 else muted_font
                if gr["sin_ver"] > 0:
                    c.fill = amber_fill
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_i == 14:
                c.font = red_bold if gr["nf_ccd"] > 0 else muted_font
                if gr["nf_ccd"] > 0:
                    c.fill = rose_fill
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_i in (1, 2, 5, 9, 15, 16, 17):
                c.font = bold_font if col_i == 9 else reg_font
                c.alignment = Alignment(horizontal="center", vertical="center")
                if col_i in (9, 15, 16, 17):
                    c.number_format = "#,##0"
            else:
                c.font = reg_font
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=(col_i == 18))

    end_row2 = r2
    r2 += 1
    ws2.cell(row=r2, column=1, value="TOTAL")
    ws2.cell(row=r2, column=3, value=f"TOTAL GENERAL ({len(item_group_rows)} GRUPOS ÍTEM/CRUCE)")
    ws2.cell(row=r2, column=9, value=f"=SUM(I{start_row2}:I{end_row2})").number_format = "#,##0"
    ws2.cell(row=r2, column=10, value=fmt_ratio(grand_val_func, grand_tot))
    ws2.cell(row=r2, column=11, value=fmt_ratio(grand_func, grand_tot))
    ws2.cell(row=r2, column=12, value=fmt_ratio(grand_falla, grand_tot))
    ws2.cell(row=r2, column=13, value=fmt_ratio(grand_sin_ver, grand_tot))
    ws2.cell(row=r2, column=14, value=fmt_ratio(grand_nf_ccd, grand_tot))
    ws2.cell(row=r2, column=15, value=f"=SUM(O{start_row2}:O{end_row2})").number_format = "#,##0"
    ws2.cell(row=r2, column=16, value=f"=SUM(P{start_row2}:P{end_row2})").number_format = "#,##0"
    ws2.cell(row=r2, column=17, value=f"=SUM(Q{start_row2}:Q{end_row2})").number_format = "#,##0"
    for col_i in range(1, len(headers2) + 1):
        c = ws2.cell(row=r2, column=col_i)
        c.fill = tot_fill
        c.border = border_tot
        c.font = bold_font
        c.alignment = Alignment(horizontal="center" if col_i not in (3, 4, 6, 18) else "left", vertical="center")
    ws2.row_dimensions[r2].height = 26

    ws2.freeze_panes = "E5"
    ws2.auto_filter.ref = f"A4:R{end_row2}"

    # =========================================================================
    # HOJA 3: 3_SABANA_1917_INSUMOS_LOTE2
    # =========================================================================
    ws3 = wb.create_sheet(title=f"3_SABANA_{grand_tot}_INSUMOS")
    ws3.views.sheetView[0].showGridLines = True

    ws3["A1"] = f"SÁBANA UNITARIA (1 A 1) DE TODOS LOS {grand_tot:,} INSUMOS LOTE 2 EN VÍA PÚBLICA (BASE OFICIAL CCD)"
    ws3["A1"].font = title_font
    ws3["A2"] = "Utilice los filtros en la columna 'Clasificación Validación Funcional' para filtrar en 1 clic: Funcional, No Funcional (Falla Comprobada) o Sin Verificar Funcionalidad."
    ws3["A2"].font = sub_font

    headers3 = [
        "#",
        "Ítem 5.4",
        "Acta",
        "Intersección (Tabla 5.4)",
        "Ubicación CCD",
        "Ítem Contractual",
        "Código Referencia",
        "Descripción del Insumo",
        "Marca",
        "Modelo",
        "Serial Real / Placa",
        "Verificación\nFísica CCD",
        "Estado Literal CCD",
        "Clasificación\nValidación Funcional",
        "Observación Literal CCD",
        "Longitud (X)",
        "Latitud (Y)",
    ]
    r3 = 4
    for col_i, h in enumerate(headers3, 1):
        c = ws3.cell(row=r3, column=col_i, value=h)
        c.fill = hdr_fill
        c.font = hdr_font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border_all
    ws3.row_dimensions[r3].height = 32

    for idx_u, (loc, ur, cls, eff_obs) in enumerate(unit_rows, 1):
        r3 += 1
        sn_alt = str(ur["digite_serial_si_es_el_caso"] or "").strip()
        sn_pri = str(ur["serial_del_insumo"] or "").strip()
        sn = sn_alt if (sn_alt and sn_alt.lower() != "aplica") else (sn_pri or "S/N")

        vals3 = [
            idx_u,
            loc["item"],
            loc.get("acta", ""),
            loc["interseccion"],
            loc["ubicacion_db"],
            ur["item"],
            ur["código"],
            ur["descripción"],
            ur["marca"],
            ur["modelo"],
            sn,
            "SI",
            ur["estado_funcional_del_insumo"],
            cls,
            eff_obs,
            ur["x"],
            ur["y"],
        ]
        for col_i, val in enumerate(vals3, 1):
            c = ws3.cell(row=r3, column=col_i, value=val)
            c.border = border_all
            if col_i == 14:
                if cls == "Funcional":
                    c.font = green_bold
                    c.fill = green_fill
                elif cls == "No Funcional (Falla Comprobada)":
                    c.font = red_bold
                    c.fill = red_fill
                else:
                    c.font = amber_bold
                    c.fill = amber_fill
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_i in (1, 2, 3, 6, 11, 12, 13):
                c.font = reg_font
                c.alignment = Alignment(horizontal="center", vertical="center")
            else:
                c.font = reg_font
                c.alignment = Alignment(horizontal="left", vertical="center")

    ws3.freeze_panes = "E5"
    ws3.auto_filter.ref = f"A4:Q{r3}"

    # Anchos de columna bien balanceados
    widths1 = [8, 17, 23, 30, 11, 14, 16, 14, 18, 17, 17, 11, 11, 13, 11, 13, 15, 13, 68]
    for i, w in enumerate(widths1, 1):
        ws1.column_dimensions[get_column_letter(i)].width = w

    widths2 = [9, 17, 23, 30, 12, 34, 13, 14, 10, 16, 13, 16, 15, 17, 11, 11, 11, 58]
    for i, w in enumerate(widths2, 1):
        ws2.column_dimensions[get_column_letter(i)].width = w

    widths3 = [7, 9, 17, 23, 30, 12, 22, 34, 13, 14, 19, 12, 20, 28, 52, 13, 13]
    for i, w in enumerate(widths3, 1):
        ws3.column_dimensions[get_column_letter(i)].width = w

    wb.save(OUT_PATH)

    # Reporte de verificación exacto en consola
    n_con_inv = sum(1 for s in summary_rows if s["tot"] > 0)
    n_sin_inv = sum(1 for s in summary_rows if s["tot"] == 0)
    n_con_falla = sum(1 for s in summary_rows if s["falla"] > 0)
    n_con_sin_ver = sum(1 for s in summary_rows if s["sin_ver"] > 0)
    n_100_func = sum(1 for s in summary_rows if s["tot"] > 0 and s["func"] == s["tot"])

    print("=" * 72)
    print("CONSOLIDADO 55 INTERSECCIONES GENERADO EXITOSAMENTE")
    print("=" * 72)
    print(f"Intersecciones totales en Hoja 1 : {len(summary_rows)} (Con inventario CCD: {n_con_inv} | Sin/Agrupada: {n_sin_inv})")
    print(f"  - 100% Funcionales según CCD   : {n_100_func}")
    print(f"  - Con Fallas Comprobadas (>0)  : {n_con_falla}")
    print(f"  - Con Sin Verificar (>0)       : {n_con_sin_ver}")
    print("-" * 72)
    print(f"Total Insumos Lote 2 en vía      : {grand_tot}")
    print(f"  Verificados Físicamente (CCD)  : {grand_tot} / {grand_tot} (100.0%)")
    print(f"  Validados Funcionalmente       : {grand_val_func} / {grand_tot} ({grand_val_func/grand_tot*100:.2f}%)")
    print(f"    -> Funcional                 : {grand_func} / {grand_tot} ({grand_func/grand_tot*100:.2f}%)")
    print(f"    -> No Func. (Falla Comprob.) : {grand_falla} / {grand_tot} ({grand_falla/grand_tot*100:.2f}%)")
    print(f"  Sin Verificar Funcionalidad    : {grand_sin_ver} / {grand_tot} ({grand_sin_ver/grand_tot*100:.2f}%)")
    print(f"  No Func. (Total Literal CCD)   : {grand_nf_ccd} / {grand_tot} ({grand_nf_ccd/grand_tot*100:.2f}%)")
    print(f"Check suma exacta                : {grand_func} + {grand_falla} + {grand_sin_ver} = {grand_func + grand_falla + grand_sin_ver} (== {grand_tot})")
    print(f"Filas Hoja 2 (grupos ítem/cruce) : {len(item_group_rows)}")
    print(f"Filas Hoja 3 (sábana unitaria)   : {len(unit_rows)}")
    print("=" * 72)

    # Subida in-place a Google Drive conservando el mismo File ID
    creds = Credentials.from_authorized_user_file(TOKEN_PATH)
    drive = build("drive", "v3", credentials=creds)
    media = MediaFileUpload(
        OUT_PATH,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        resumable=True,
    )
    up = drive.files().update(
        fileId=DRIVE_FILE_ID,
        media_body=media,
        fields="id, name, webViewLink",
    ).execute()
    print("DRIVE UPDATED IN-PLACE:", up)


if __name__ == "__main__":
    main()
