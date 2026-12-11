#!/usr/bin/env python3
"""Sincronizador SQLite -> Google Sheets ('Tablero Maestro de Finanzas').

Usa las credenciales oficiales de Google Workspace CLI (/root/.hermes/google_token.json)
via google_api.get_credentials().
"""

import sqlite3
import sys
from datetime import datetime
from pathlib import Path

GAPI_DIR = "/root/.hermes/skills/productivity/google-workspace/scripts"
if GAPI_DIR not in sys.path:
    sys.path.insert(0, GAPI_DIR)

from googleapiclient.discovery import build  # noqa: E402
import google_api  # noqa: E402

SPREADSHEET_TITLE = "Tablero Maestro de Finanzas"

TABS = [
    "Movimientos",
    "Resumen Mensual",
    "Presupuesto vs Real",
    "Cuentas y Tarjetas",
]

HEADERS = {
    "Movimientos": [
        "ID", "Fecha", "Mes", "Tipo", "Monto", "Moneda",
        "Cuenta", "Cuenta Destino", "Categoria", "Comercio",
        "Descripcion", "Origen", "Estado", "Ajuste",
    ],
    "Resumen Mensual": [
        "Mes (YYYY-MM)", "Ingresos", "Gastos", "Ahorro Neto",
        "Tasa Ahorro (%)", "Total Movimientos", "Actualizado",
    ],
    "Presupuesto vs Real": [
        "Mes (YYYY-MM)", "Categoria", "Tope Mensual", "Ejecutado",
        "Disponible", "Ejecucion (%)", "Semaforo",
    ],
    "Cuentas y Tarjetas": [
        "ID", "Cuenta", "Tipo", "Moneda", "Saldo Inicial",
        "Saldo Actual", "Cupo", "Dia Corte", "Dia Pago", "Ultimos 4",
    ],
}


def _get_sheets_service():
    creds = google_api.get_credentials()
    return build("sheets", "v4", credentials=creds, cache_discovery=False)


def _get_sync_state(conn: sqlite3.Connection, clave: str, default: str = "") -> str:
    row = conn.execute("SELECT valor FROM sync_state WHERE clave = ?", (clave,)).fetchone()
    return row[0] if row else default


def _set_sync_state(conn: sqlite3.Connection, clave: str, valor: str) -> None:
    conn.execute(
        """
        INSERT INTO sync_state (clave, valor, actualizado_en)
        VALUES (?, ?, datetime('now', 'localtime'))
        ON CONFLICT(clave) DO UPDATE SET
            valor = excluded.valor,
            actualizado_en = datetime('now', 'localtime')
        """,
        (clave, valor),
    )


def create_master_sheet(conn: sqlite3.Connection) -> tuple[str, str]:
    """Crea el Google Sheet 'Tablero Maestro de Finanzas' con 4 pestanas formateadas."""
    service = _get_sheets_service()
    body = {
        "properties": {
            "title": SPREADSHEET_TITLE,
            "locale": "es_CO",
            "timeZone": "America/Bogota",
        },
        "sheets": [
            {
                "properties": {
                    "sheetId": idx,
                    "title": title,
                    "gridProperties": {"frozenRowCount": 1},
                }
            }
            for idx, title in enumerate(TABS)
        ],
    }
    created = service.spreadsheets().create(body=body, fields="spreadsheetId,spreadsheetUrl").execute()
    sheets_id = created["spreadsheetId"]
    sheets_url = created["spreadsheetUrl"]

    # Aplicar estilo de encabezado oscuro + negrita + autofiltro en cada pestana
    requests = []
    for idx, title in enumerate(TABS):
        col_count = len(HEADERS[title])
        requests.append(
            {
                "repeatCell": {
                    "range": {
                        "sheetId": idx,
                        "startRowIndex": 0,
                        "endRowIndex": 1,
                        "startColumnIndex": 0,
                        "endColumnIndex": col_count,
                    },
                    "cell": {
                        "userEnteredFormat": {
                            "backgroundColor": {"red": 0.118, "green": 0.161, "blue": 0.231},
                            "horizontalAlignment": "CENTER",
                            "textFormat": {
                                "foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0},
                                "bold": True,
                                "fontSize": 10,
                            },
                        }
                    },
                    "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)",
                }
            }
        )
        requests.append(
            {
                "setBasicFilter": {
                    "filter": {
                        "range": {
                            "sheetId": idx,
                            "startRowIndex": 0,
                            "startColumnIndex": 0,
                            "endColumnIndex": col_count,
                        }
                    }
                }
            }
        )
        requests.append(
            {
                "autoResizeDimensions": {
                    "dimensions": {
                        "sheetId": idx,
                        "dimension": "COLUMNS",
                        "startIndex": 0,
                        "endIndex": col_count,
                    }
                }
            }
        )

    service.spreadsheets().batchUpdate(
        spreadsheetId=sheets_id, body={"requests": requests}
    ).execute()

    _set_sync_state(conn, "sheets_id", sheets_id)
    _set_sync_state(conn, "sheets_url", sheets_url)
    conn.commit()
    return sheets_id, sheets_url


def _build_movimientos_rows(conn: sqlite3.Connection) -> list[list]:
    rows = [HEADERS["Movimientos"]]
    q = conn.execute(
        """
        SELECT m.id, m.fecha, substr(m.fecha, 1, 7) AS mes, m.tipo, m.monto,
               c.moneda, c.nombre AS cuenta, COALESCE(cd.nombre, '') AS cuenta_destino,
               COALESCE(cat.nombre, 'Por clasificar') AS categoria,
               m.comercio, m.descripcion, m.origen, m.estado, m.es_ajuste
        FROM movimientos m
        JOIN cuentas c ON c.id = m.cuenta_id
        LEFT JOIN cuentas cd ON cd.id = m.cuenta_destino_id
        LEFT JOIN categorias cat ON cat.id = m.categoria_id
        WHERE m.estado != 'anulado'
        ORDER BY m.fecha DESC, m.id DESC
        """
    ).fetchall()
    for r in q:
        rows.append([
            r[0], r[1], r[2], r[3], float(r[4]), r[5],
            r[6], r[7], r[8], r[9], r[10], r[11], r[12],
            "Si" if r[13] else "",
        ])
    return rows


def _build_resumen_mensual_rows(conn: sqlite3.Connection, now_str: str) -> list[list]:
    rows = [HEADERS["Resumen Mensual"]]
    q = conn.execute(
        """
        SELECT substr(fecha, 1, 7) AS mes,
               COALESCE(SUM(CASE WHEN tipo = 'ingreso' THEN monto ELSE 0 END), 0) AS ingresos,
               COALESCE(SUM(CASE WHEN tipo = 'gasto' THEN monto ELSE 0 END), 0) AS gastos,
               COUNT(*) AS total_mov
        FROM movimientos
        WHERE estado != 'anulado' AND es_ajuste = 0
        GROUP BY substr(fecha, 1, 7)
        ORDER BY mes DESC
        """
    ).fetchall()
    current_mes = datetime.now().strftime("%Y-%m")
    meses_vistos = set()
    for r in q:
        mes, ing, gas, cnt = r[0], float(r[1]), float(r[2]), int(r[3])
        meses_vistos.add(mes)
        neto = ing - gas
        tasa = round((neto / ing * 100.0), 2) if ing > 0 else 0.0
        rows.append([mes, ing, gas, neto, tasa, cnt, now_str])
    if current_mes not in meses_vistos:
        rows.append([current_mes, 0.0, 0.0, 0.0, 0.0, 0, now_str])
    return rows


def _build_presupuesto_rows(conn: sqlite3.Connection) -> list[list]:
    rows = [HEADERS["Presupuesto vs Real"]]
    q = conn.execute(
        """
        SELECT p.anio_mes, cat.nombre AS categoria, p.monto_tope,
               COALESCE((
                   SELECT SUM(m.monto) FROM movimientos m
                   WHERE m.categoria_id = p.categoria_id
                     AND substr(m.fecha, 1, 7) = p.anio_mes
                     AND m.tipo = 'gasto'
                     AND m.estado != 'anulado'
                     AND m.es_ajuste = 0
               ), 0) AS ejecutado
        FROM presupuestos p
        JOIN categorias cat ON cat.id = p.categoria_id
        ORDER BY p.anio_mes DESC, cat.nombre ASC
        """
    ).fetchall()
    for r in q:
        mes, cat, tope, ejec = r[0], r[1], float(r[2]), float(r[3])
        disp = tope - ejec
        pct = round((ejec / tope * 100.0), 1) if tope > 0 else 0.0
        semaforo = "EXCEDIDO" if pct >= 100 else ("CERCA AL TOPE" if pct >= 80 else "OK")
        rows.append([mes, cat, tope, ejec, disp, pct, semaforo])
    return rows


def _build_cuentas_rows(conn: sqlite3.Connection) -> list[list]:
    rows = [HEADERS["Cuentas y Tarjetas"]]
    cuentas = conn.execute(
        "SELECT id, nombre, tipo, moneda, saldo_inicial, cupo, dia_corte, dia_pago, ultimos_4 FROM cuentas WHERE activa = 1 ORDER BY id"
    ).fetchall()
    for c in cuentas:
        cid = c[0]
        ing = conn.execute(
            "SELECT COALESCE(SUM(monto), 0) FROM movimientos WHERE cuenta_id = ? AND tipo = 'ingreso' AND estado != 'anulado'",
            (cid,),
        ).fetchone()[0]
        gas = conn.execute(
            "SELECT COALESCE(SUM(monto), 0) FROM movimientos WHERE cuenta_id = ? AND tipo = 'gasto' AND estado != 'anulado'",
            (cid,),
        ).fetchone()[0]
        t_out = conn.execute(
            "SELECT COALESCE(SUM(monto), 0) FROM movimientos WHERE cuenta_id = ? AND tipo = 'transferencia' AND estado != 'anulado'",
            (cid,),
        ).fetchone()[0]
        t_in = conn.execute(
            "SELECT COALESCE(SUM(monto), 0) FROM movimientos WHERE cuenta_destino_id = ? AND tipo = 'transferencia' AND estado != 'anulado'",
            (cid,),
        ).fetchone()[0]
        saldo_actual = float(c[4]) + float(ing) - float(gas) - float(t_out) + float(t_in)
        rows.append([
            cid, c[1], c[2], c[3], float(c[4]), saldo_actual,
            float(c[5]), c[6] if c[6] is not None else "",
            c[7] if c[7] is not None else "", c[8] or "",
        ])
    return rows


def sync_to_sheets(conn: sqlite3.Connection) -> dict:
    """Crea (si no existe) y sincroniza las 4 pestanas del Tablero Maestro de Finanzas."""
    sheets_id = _get_sync_state(conn, "sheets_id", "")
    sheets_url = _get_sync_state(conn, "sheets_url", "")
    created_now = False

    if not sheets_id:
        sheets_id, sheets_url = create_master_sheet(conn)
        created_now = True

    service = _get_sheets_service()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    tab_data = {
        "Movimientos": _build_movimientos_rows(conn),
        "Resumen Mensual": _build_resumen_mensual_rows(conn, now_str),
        "Presupuesto vs Real": _build_presupuesto_rows(conn),
        "Cuentas y Tarjetas": _build_cuentas_rows(conn),
    }

    # Limpiar rangos previos y escribir bloque completo
    service.spreadsheets().values().batchClear(
        spreadsheetId=sheets_id,
        body={"ranges": [f"'{t}'!A1:Z5000" for t in TABS]},
    ).execute()

    data_payload = [
        {"range": f"'{t}'!A1", "values": tab_data[t]}
        for t in TABS
    ]
    service.spreadsheets().values().batchUpdate(
        spreadsheetId=sheets_id,
        body={"valueInputOption": "USER_ENTERED", "data": data_payload},
    ).execute()

    _set_sync_state(conn, "last_sheets_sync", now_str)
    conn.commit()

    return {
        "status": "ok",
        "created": created_now,
        "sheets_id": sheets_id,
        "sheets_url": sheets_url or f"https://docs.google.com/spreadsheets/d/{sheets_id}/edit",
        "counts": {t: max(0, len(tab_data[t]) - 1) for t in TABS},
        "timestamp": now_str,
    }
