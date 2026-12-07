#!/usr/bin/env python3
"""CLI Maestro de Finanzas Personales (SQLite + Gmail + Google Sheets + Obsidian Tri-Capa).

Ubicacion: /root/hermes-agent/finanzas/finanzas.py
Base de datos: /root/hermes-agent/finanzas/finanzas.db
"""

import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "finanzas.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"
VAULT_DIR = Path("/root/hermes-agent/obsidian_vault")
DASHBOARD_MD = VAULT_DIR / "05_Hermes/02_Entregas_e_Informes/Dashboard_Finanzas.md"
SYNC_DRIVE_SCRIPT = Path("/root/hermes-agent/sincronizar_vault_drive.py")

DEFAULT_CATEGORIAS = [
    # Ingresos
    ("Honorarios", "ingreso", "Ingresos"),
    ("Salario", "ingreso", "Ingresos"),
    ("Otros Ingresos", "ingreso", "Ingresos"),
    # Gastos
    ("Alimentacion", "gasto", "Esenciales"),
    ("Mercado", "gasto", "Esenciales"),
    ("Vivienda", "gasto", "Esenciales"),
    ("Servicios Publicos", "gasto", "Esenciales"),
    ("Transporte", "gasto", "Esenciales"),
    ("Gasolina", "gasto", "Esenciales"),
    ("Salud", "gasto", "Esenciales"),
    ("Educacion", "gasto", "Desarrollo"),
    ("Suscripciones", "gasto", "Estilo de Vida"),
    ("Entretenimiento", "gasto", "Estilo de Vida"),
    ("Tecnologia y Homelab", "gasto", "Proyectos"),
    ("Impuestos y Seguridad Social", "gasto", "Obligaciones"),
    ("Pago Tarjeta / Deuda", "gasto", "Financiero"),
    ("Ahorro e Inversion", "gasto", "Ahorro"),
    ("Otros Gastos", "gasto", "General"),
    # Transferencias
    ("Transferencia entre Cuentas", "transferencia", "Interno"),
]

DEFAULT_SYNC_STATE = [
    ("schema_version", "1.0"),
    ("moneda_principal", "COP"),
    ("sheets_id", ""),
    ("last_gmail_ts", ""),
    ("last_sheets_sync", ""),
    ("last_obsidian_sync", ""),
    ("last_cron_sync", ""),
]


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def fmt_money(amount: float, currency: str = "COP") -> str:
    if currency.upper() == "COP":
        return f"${amount:,.0f} COP".replace(",", ".")
    return f"${amount:,.2f} {currency.upper()}"


def set_sync_state(conn: sqlite3.Connection, clave: str, valor: str) -> None:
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


def get_sync_state(conn: sqlite3.Connection, clave: str, default: str = "") -> str:
    row = conn.execute("SELECT valor FROM sync_state WHERE clave = ?", (clave,)).fetchone()
    return row["valor"] if row else default


def compute_hash(fecha: str, monto: float, tipo: str, cuenta_id: int, comercio: str) -> str:
    raw = f"{fecha.strip()}|{monto:.2f}|{tipo.strip().lower()}|{cuenta_id}|{comercio.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def resolve_cuenta_id(conn: sqlite3.Connection, nombre_o_id: str) -> int:
    if str(nombre_o_id).isdigit():
        row = conn.execute("SELECT id FROM cuentas WHERE id = ?", (int(nombre_o_id),)).fetchone()
        if row:
            return row["id"]
    row = conn.execute(
        "SELECT id FROM cuentas WHERE lower(nombre) = lower(?)", (nombre_o_id.strip(),)
    ).fetchone()
    if row:
        return row["id"]
    row = conn.execute(
        "SELECT id FROM cuentas WHERE lower(nombre) LIKE lower(?)", (f"%{nombre_o_id.strip()}%",)
    ).fetchone()
    if row:
        return row["id"]
    raise ValueError(f"Cuenta no encontrada: '{nombre_o_id}'. Usa 'finanzas.py cuentas list' para ver cuentas.")


def resolve_categoria_id(conn: sqlite3.Connection, nombre_o_id: str | None) -> int | None:
    if not nombre_o_id:
        return None
    if str(nombre_o_id).isdigit():
        row = conn.execute("SELECT id FROM categorias WHERE id = ?", (int(nombre_o_id),)).fetchone()
        if row:
            return row["id"]
    row = conn.execute(
        "SELECT id FROM categorias WHERE lower(nombre) = lower(?)", (nombre_o_id.strip(),)
    ).fetchone()
    if row:
        return row["id"]
    row = conn.execute(
        "SELECT id FROM categorias WHERE lower(nombre) LIKE lower(?)", (f"%{nombre_o_id.strip()}%",)
    ).fetchone()
    if row:
        return row["id"]
    raise ValueError(f"Categoria no encontrada: '{nombre_o_id}'. Usa 'finanzas.py categorias list'.")


def calculate_account_balances(conn: sqlite3.Connection) -> list[dict]:
    cuentas = conn.execute(
        "SELECT * FROM cuentas WHERE activa = 1 ORDER BY tipo, nombre"
    ).fetchall()
    result = []
    for c in cuentas:
        cid = c["id"]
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
        saldo_actual = float(c["saldo_inicial"]) + float(ing) - float(gas) - float(t_out) + float(t_in)
        result.append(
            {
                "id": cid,
                "nombre": c["nombre"],
                "tipo": c["tipo"],
                "moneda": c["moneda"],
                "saldo_inicial": float(c["saldo_inicial"]),
                "saldo_actual": saldo_actual,
                "cupo": float(c["cupo"]),
                "dia_corte": c["dia_corte"],
                "dia_pago": c["dia_pago"],
                "ultimos_4": c["ultimos_4"],
            }
        )
    return result


# -------------------- SUBCOMANDOS --------------------

def cmd_init(args: argparse.Namespace) -> None:
    if not SCHEMA_PATH.exists():
        print(f"ERROR: No se encontro {SCHEMA_PATH}", file=sys.stderr)
        sys.exit(1)
    conn = get_conn()
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        for nombre, tipo, grupo in DEFAULT_CATEGORIAS:
            conn.execute(
                "INSERT OR IGNORE INTO categorias (nombre, tipo, grupo) VALUES (?, ?, ?)",
                (nombre, tipo, grupo),
            )
        for clave, valor in DEFAULT_SYNC_STATE:
            conn.execute(
                "INSERT OR IGNORE INTO sync_state (clave, valor) VALUES (?, ?)",
                (clave, valor),
            )
        conn.commit()
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
        ]
        cat_count = conn.execute("SELECT COUNT(*) FROM categorias").fetchone()[0]
        payload = {"status": "ok", "db_path": str(DB_PATH), "tables": tables, "categorias_seed": cat_count}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"✅ Base de datos inicializada: {DB_PATH}")
            print(f"   Tablas ({len(tables)}): {', '.join(tables)}")
            print(f"   Categorias base cargadas: {cat_count}")
    finally:
        conn.close()


def cmd_cuentas(args: argparse.Namespace) -> None:
    conn = get_conn()
    try:
        if args.action == "list":
            rows = calculate_account_balances(conn)
            if args.json:
                print(json.dumps(rows, ensure_ascii=False, indent=2))
                return
            if not rows:
                print("No hay cuentas registradas. Usa: finanzas.py cuentas add --nombre '...' --tipo ahorros")
                return
            print("🏦 Cuentas Activas:")
            for r in rows:
                extra = ""
                if r["tipo"] == "tarjeta_credito":
                    extra = f" | Cupo: {fmt_money(r['cupo'], r['moneda'])} | Corte: día {r['dia_corte'] or '-'} | Pago: día {r['dia_pago'] or '-'}"
                print(f"  [{r['id']}] {r['nombre']} ({r['tipo']}) -> {fmt_money(r['saldo_actual'], r['moneda'])}{extra}")
        elif args.action == "add":
            if not args.nombre or not args.tipo:
                raise ValueError("--nombre y --tipo son obligatorios para crear una cuenta.")
            conn.execute(
                """
                INSERT INTO cuentas (nombre, tipo, moneda, saldo_inicial, cupo, dia_corte, dia_pago, ultimos_4)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    args.nombre.strip(),
                    args.tipo,
                    args.moneda.upper(),
                    args.saldo_inicial,
                    args.cupo,
                    args.dia_corte,
                    args.dia_pago,
                    args.ultimos_4 or "",
                ),
            )
            conn.commit()
            print(f"✅ Cuenta creada: {args.nombre} ({args.tipo}, {args.moneda.upper()})")
    finally:
        conn.close()


def cmd_categorias(args: argparse.Namespace) -> None:
    conn = get_conn()
    try:
        if args.action == "list":
            rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, nombre, tipo, grupo FROM categorias WHERE activa = 1 ORDER BY tipo, grupo, nombre"
                ).fetchall()
            ]
            if args.json:
                print(json.dumps(rows, ensure_ascii=False, indent=2))
                return
            print("🏷️ Categorias Activas:")
            for r in rows:
                print(f"  [{r['id']:>2}] {r['tipo']:<13} | {r['grupo']:<15} | {r['nombre']}")
        elif args.action == "add":
            if not args.nombre or not args.tipo:
                raise ValueError("--nombre y --tipo son obligatorios.")
            conn.execute(
                "INSERT INTO categorias (nombre, tipo, grupo) VALUES (?, ?, ?)",
                (args.nombre.strip(), args.tipo, args.grupo.strip()),
            )
            conn.commit()
            print(f"✅ Categoria creada: {args.nombre} ({args.tipo} / {args.grupo})")
    finally:
        conn.close()


def cmd_add(args: argparse.Namespace) -> None:
    conn = get_conn()
    try:
        cuenta_id = resolve_cuenta_id(conn, args.cuenta)
        cuenta_destino_id = resolve_cuenta_id(conn, args.destino) if args.destino else None
        if args.tipo == "transferencia" and not cuenta_destino_id:
            raise ValueError("Para tipo 'transferencia' debes especificar --destino.")
        categoria_id = resolve_categoria_id(conn, args.categoria)
        fecha = args.fecha or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        estado = "confirmado" if categoria_id or args.tipo == "transferencia" else "por_clasificar"
        hash_unico = compute_hash(fecha, args.monto, args.tipo, cuenta_id, args.comercio or args.descripcion)

        cur = conn.execute(
            """
            INSERT INTO movimientos (
                fecha, monto, tipo, cuenta_id, cuenta_destino_id, categoria_id,
                comercio, descripcion, origen, hash_unico, gmail_msg_id, estado
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fecha,
                args.monto,
                args.tipo,
                cuenta_id,
                cuenta_destino_id,
                categoria_id,
                args.comercio or "",
                args.descripcion or "",
                args.origen,
                hash_unico,
                args.gmail_msg_id,
                estado,
            ),
        )
        conn.commit()
        payload = {
            "status": "ok",
            "id": cur.lastrowid,
            "fecha": fecha,
            "tipo": args.tipo,
            "monto": args.monto,
            "estado": estado,
            "hash_unico": hash_unico,
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"✅ Movimiento #{cur.lastrowid} registrado: {args.tipo.upper()} {fmt_money(args.monto)} ({args.comercio or args.descripcion or 'sin detalle'}) [{estado}]")
    except sqlite3.IntegrityError as e:
        print(f"⚠️ Duplicado detectado (no insertado): {e}", file=sys.stderr)
        sys.exit(2)
    finally:
        conn.close()


def cmd_movimientos(args: argparse.Namespace) -> None:
    conn = get_conn()
    try:
        where = ["m.estado != 'anulado'"]
        params: list = []
        if args.mes:
            where.append("substr(m.fecha, 1, 7) = ?")
            params.append(args.mes)
        if args.estado:
            where.append("m.estado = ?")
            params.append(args.estado)
        params.append(args.limite)
        sql = f"""
            SELECT m.id, m.fecha, m.tipo, m.monto, c.nombre AS cuenta, c.moneda,
                   COALESCE(cat.nombre, 'Por clasificar') AS categoria,
                   m.comercio, m.descripcion, m.origen, m.estado
            FROM movimientos m
            JOIN cuentas c ON c.id = m.cuenta_id
            LEFT JOIN categorias cat ON cat.id = m.categoria_id
            WHERE {' AND '.join(where)}
            ORDER BY m.fecha DESC, m.id DESC
            LIMIT ?
        """
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
            return
        if not rows:
            print("No hay movimientos para el filtro indicado.")
            return
        print(f"📒 Ultimos {len(rows)} movimientos:")
        for r in rows:
            detalle = r["comercio"] or r["descripcion"] or "-"
            print(f"  #{r['id']} | {r['fecha'][:16]} | {r['tipo']:<13} | {fmt_money(r['monto'], r['moneda'])} | {r['cuenta']} | {r['categoria']} | {detalle}")
    finally:
        conn.close()


def cmd_balance(args: argparse.Namespace) -> None:
    mes = args.mes or datetime.now().strftime("%Y-%m")
    conn = get_conn()
    try:
        cuentas = calculate_account_balances(conn)
        ingresos = conn.execute(
            "SELECT COALESCE(SUM(monto), 0) FROM movimientos WHERE substr(fecha, 1, 7) = ? AND tipo = 'ingreso' AND estado != 'anulado'",
            (mes,),
        ).fetchone()[0]
        gastos = conn.execute(
            "SELECT COALESCE(SUM(monto), 0) FROM movimientos WHERE substr(fecha, 1, 7) = ? AND tipo = 'gasto' AND estado != 'anulado'",
            (mes,),
        ).fetchone()[0]
        neto = float(ingresos) - float(gastos)
        tasa_ahorro = (neto / float(ingresos) * 100.0) if ingresos > 0 else 0.0
        por_clasificar = conn.execute(
            "SELECT COUNT(*) FROM movimientos WHERE estado = 'por_clasificar'"
        ).fetchone()[0]

        payload = {
            "mes": mes,
            "ingresos": float(ingresos),
            "gastos": float(gastos),
            "ahorro_neto": neto,
            "tasa_ahorro_pct": round(tasa_ahorro, 2),
            "por_clasificar": por_clasificar,
            "cuentas": cuentas,
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return
        print(f"📊 Balance Financiero — {mes}")
        print(f"   Ingresos:    {fmt_money(ingresos)}")
        print(f"   Gastos:      {fmt_money(gastos)}")
        print(f"   Ahorro Neto: {fmt_money(neto)} ({tasa_ahorro:.1f}%)")
        if por_clasificar:
            print(f"   ⚠️ Pendientes por clasificar: {por_clasificar}")
        if cuentas:
            print("\n🏦 Saldos por Cuenta:")
            for c in cuentas:
                print(f"   - {c['nombre']} ({c['tipo']}): {fmt_money(c['saldo_actual'], c['moneda'])}")
    finally:
        conn.close()


def cmd_presupuesto(args: argparse.Namespace) -> None:
    mes = args.mes or datetime.now().strftime("%Y-%m")
    conn = get_conn()
    try:
        if args.action == "set":
            if not args.categoria or not args.tope:
                raise ValueError("--categoria y --tope son obligatorios.")
            cat_id = resolve_categoria_id(conn, args.categoria)
            conn.execute(
                """
                INSERT INTO presupuestos (anio_mes, categoria_id, monto_tope)
                VALUES (?, ?, ?)
                ON CONFLICT(anio_mes, categoria_id) DO UPDATE SET monto_tope = excluded.monto_tope
                """,
                (mes, cat_id, args.tope),
            )
            conn.commit()
            print(f"✅ Presupuesto {mes} actualizado: {args.categoria} -> {fmt_money(args.tope)}")
        elif args.action == "list":
            rows = conn.execute(
                """
                SELECT p.anio_mes, cat.nombre AS categoria, p.monto_tope,
                       COALESCE((
                           SELECT SUM(m.monto) FROM movimientos m
                           WHERE m.categoria_id = p.categoria_id
                             AND substr(m.fecha, 1, 7) = p.anio_mes
                             AND m.tipo = 'gasto'
                             AND m.estado != 'anulado'
                       ), 0) AS ejecutado
                FROM presupuestos p
                JOIN categorias cat ON cat.id = p.categoria_id
                WHERE p.anio_mes = ?
                ORDER BY cat.nombre
                """,
                (mes,),
            ).fetchall()
            out = []
            for r in rows:
                pct = (r["ejecutado"] / r["monto_tope"] * 100.0) if r["monto_tope"] > 0 else 0.0
                semaforo = "EXCEDIDO" if pct >= 100 else ("CERCA AL TOPE" if pct >= 80 else "OK")
                out.append(
                    {
                        "anio_mes": r["anio_mes"],
                        "categoria": r["categoria"],
                        "tope": float(r["monto_tope"]),
                        "ejecutado": float(r["ejecutado"]),
                        "porcentaje": round(pct, 1),
                        "estado": semaforo,
                    }
                )
            if args.json:
                print(json.dumps(out, ensure_ascii=False, indent=2))
                return
            if not out:
                print(f"No hay presupuestos configurados para {mes}.")
                return
            print(f"🎯 Presupuesto vs Real — {mes}:")
            for item in out:
                print(
                    f"   - {item['categoria']}: {fmt_money(item['ejecutado'])} / {fmt_money(item['tope'])} "
                    f"({item['porcentaje']}%) [{item['estado']}]"
                )
    finally:
        conn.close()


def cmd_vencimientos(args: argparse.Namespace) -> None:
    conn = get_conn()
    try:
        if args.action == "add":
            if not args.nombre or args.dia is None:
                raise ValueError("--nombre y --dia son obligatorios.")
            cuenta_id = resolve_cuenta_id(conn, args.cuenta) if args.cuenta else None
            cat_id = resolve_categoria_id(conn, args.categoria) if args.categoria else None
            conn.execute(
                """
                INSERT INTO obligaciones_fijas (nombre, cuenta_id, categoria_id, monto_estimado, dia_vencimiento, frecuencia, notas)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (args.nombre.strip(), cuenta_id, cat_id, args.monto, args.dia, args.frecuencia, args.notas or ""),
            )
            conn.commit()
            print(f"✅ Obligacion fija creada: {args.nombre} (día {args.dia}, {fmt_money(args.monto)})")
        elif args.action == "list":
            rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT o.id, o.nombre, o.monto_estimado, o.dia_vencimiento, o.frecuencia,
                           COALESCE(c.nombre, '-') AS cuenta, o.notas
                    FROM obligaciones_fijas o
                    LEFT JOIN cuentas c ON c.id = o.cuenta_id
                    WHERE o.activa = 1
                    ORDER BY o.dia_vencimiento
                    """
                ).fetchall()
            ]
            if args.json:
                print(json.dumps(rows, ensure_ascii=False, indent=2))
                return
            if not rows:
                print("No hay obligaciones fijas registradas.")
                return
            print("📅 Obligaciones Fijas y Vencimientos:")
            for r in rows:
                print(f"   - Día {r['dia_vencimiento']:02d} | {r['nombre']} ({r['frecuencia']}) | {fmt_money(r['monto_estimado'])} | Cuenta: {r['cuenta']}")
    finally:
        conn.close()


def cmd_sync_gmail(args: argparse.Namespace) -> None:
    conn = get_conn()
    try:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        set_sync_state(conn, "last_gmail_sync_attempt", now)
        conn.commit()
        msg = f"[{now}] sync-gmail: motor listo (parsers bancarios pendientes de configuracion en Fase 3)."
        if args.json:
            print(json.dumps({"status": "ready", "timestamp": now, "message": msg}, ensure_ascii=False))
        else:
            print(msg)
    finally:
        conn.close()


def cmd_sync_sheets(args: argparse.Namespace) -> None:
    conn = get_conn()
    try:
        import sheets_sync

        res = sheets_sync.sync_to_sheets(conn)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            accion = "creado y sincronizado" if res["created"] else "sincronizado"
            print(f"✅ [{res['timestamp']}] Tablero Maestro {accion}: {res['sheets_url']}")
            print(f"   ID: {res['sheets_id']}")
            for tab, cnt in res["counts"].items():
                print(f"   - {tab}: {cnt} fila(s)")
    finally:
        conn.close()


def cmd_publish_obsidian(args: argparse.Namespace) -> None:
    mes = args.mes or datetime.now().strftime("%Y-%m")
    conn = get_conn()
    try:
        cuentas = calculate_account_balances(conn)
        ingresos = conn.execute(
            "SELECT COALESCE(SUM(monto), 0) FROM movimientos WHERE substr(fecha, 1, 7) = ? AND tipo = 'ingreso' AND estado != 'anulado'",
            (mes,),
        ).fetchone()[0]
        gastos = conn.execute(
            "SELECT COALESCE(SUM(monto), 0) FROM movimientos WHERE substr(fecha, 1, 7) = ? AND tipo = 'gasto' AND estado != 'anulado'",
            (mes,),
        ).fetchone()[0]
        neto = float(ingresos) - float(gastos)
        sheets_id = get_sync_state(conn, "sheets_id", "")
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        sheet_link = (
            f"[Abrir Google Sheet Maestro](https://docs.google.com/spreadsheets/d/{sheets_id}/edit)"
            if sheets_id
            else "_Pendiente de creacion en Fase 2_"
        )

        lines = [
            f"# Dashboard Financiero — {mes}",
            "",
            f"**Actualizado:** {now}  ",
            f"**Tablero Maestro en Drive:** {sheet_link}",
            "",
            "## Resumen del Mes (BLUF)",
            f"* **Ingresos:** {fmt_money(ingresos)}",
            f"* **Gastos:** {fmt_money(gastos)}",
            f"* **Ahorro Neto:** {fmt_money(neto)}",
            "",
            "## Saldos por Cuenta",
            "| Cuenta | Tipo | Moneda | Saldo Actual |",
            "| :--- | :--- | :--- | ---: |",
        ]
        if cuentas:
            for c in cuentas:
                lines.append(f"| {c['nombre']} | {c['tipo']} | {c['moneda']} | {fmt_money(c['saldo_actual'], c['moneda'])} |")
        else:
            lines.append("| _Sin cuentas registradas_ | - | COP | $0 COP |")

        DASHBOARD_MD.parent.mkdir(parents=True, exist_ok=True)
        DASHBOARD_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

        if not args.no_push:
            subprocess.run(["git", "-C", str(VAULT_DIR), "pull", "--rebase", "--autostash", "origin", "main"], check=True, timeout=30)
            subprocess.run(["git", "-C", str(VAULT_DIR), "add", str(DASHBOARD_MD)], check=True, timeout=30)
            diff = subprocess.run(["git", "-C", str(VAULT_DIR), "diff", "--cached", "--quiet"], timeout=30)
            if diff.returncode != 0:
                subprocess.run(
                    ["git", "-C", str(VAULT_DIR), "commit", "-m", f"finanzas: actualizar Dashboard_Finanzas ({mes})"],
                    check=True, timeout=30,
                )
                subprocess.run(["git", "-C", str(VAULT_DIR), "push", "origin", "main"], check=True, timeout=45)
            if SYNC_DRIVE_SCRIPT.exists():
                subprocess.run([sys.executable, str(SYNC_DRIVE_SCRIPT), str(DASHBOARD_MD)], check=True, timeout=60)

        set_sync_state(conn, "last_obsidian_sync", now)
        conn.commit()
        print(f"✅ Dashboard publicado en Tri-Capa: {DASHBOARD_MD}")
    finally:
        conn.close()


def cmd_sync_all(args: argparse.Namespace) -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"=== [Finanzas Sync] Inicio {now} ===")
    cmd_sync_gmail(args)
    cmd_sync_sheets(args)
    conn = get_conn()
    try:
        set_sync_state(conn, "last_cron_sync", now)
        conn.commit()
    finally:
        conn.close()
    print(f"=== [Finanzas Sync] Fin {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ===")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="CLI Maestro de Finanzas Personales")
    parser.add_argument("--json", action="store_true", help="Salida estructurada en JSON")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Inicializa finanzas.db y categorias base")
    p_init.set_defaults(func=cmd_init)

    p_cuentas = sub.add_parser("cuentas", help="Gestiona cuentas bancarias y tarjetas")
    p_cuentas.add_argument("action", choices=["list", "add"])
    p_cuentas.add_argument("--nombre")
    p_cuentas.add_argument("--tipo", choices=["ahorros", "corriente", "billetera", "tarjeta_credito", "efectivo", "inversion", "otro"])
    p_cuentas.add_argument("--moneda", default="COP")
    p_cuentas.add_argument("--saldo-inicial", type=float, default=0.0)
    p_cuentas.add_argument("--cupo", type=float, default=0.0)
    p_cuentas.add_argument("--dia-corte", type=int)
    p_cuentas.add_argument("--dia-pago", type=int)
    p_cuentas.add_argument("--ultimos-4", default="")
    p_cuentas.set_defaults(func=cmd_cuentas)

    p_cat = sub.add_parser("categorias", help="Lista o crea categorias")
    p_cat.add_argument("action", choices=["list", "add"])
    p_cat.add_argument("--nombre")
    p_cat.add_argument("--tipo", choices=["ingreso", "gasto", "transferencia"])
    p_cat.add_argument("--grupo", default="General")
    p_cat.set_defaults(func=cmd_categorias)

    p_add = sub.add_parser("add", help="Registra un ingreso, gasto o transferencia")
    p_add.add_argument("--tipo", required=True, choices=["ingreso", "gasto", "transferencia"])
    p_add.add_argument("--monto", required=True, type=float)
    p_add.add_argument("--cuenta", required=True, help="Nombre o ID de la cuenta origen")
    p_add.add_argument("--destino", help="Cuenta destino (solo para transferencias)")
    p_add.add_argument("--categoria", help="Nombre o ID de la categoria")
    p_add.add_argument("--comercio", default="")
    p_add.add_argument("--descripcion", default="")
    p_add.add_argument("--fecha", help="YYYY-MM-DD o YYYY-MM-DD HH:MM:SS")
    p_add.add_argument("--origen", default="manual", choices=["telegram", "gmail", "manual", "extracto"])
    p_add.add_argument("--gmail-msg-id", default=None)
    p_add.set_defaults(func=cmd_add)

    p_mov = sub.add_parser("movimientos", help="Lista movimientos recientes")
    p_mov.add_argument("--mes", help="Filtro YYYY-MM")
    p_mov.add_argument("--estado", choices=["confirmado", "por_clasificar", "anulado"])
    p_mov.add_argument("--limite", type=int, default=20)
    p_mov.set_defaults(func=cmd_movimientos)

    p_bal = sub.add_parser("balance", help="Muestra balance mensual y saldos")
    p_bal.add_argument("--mes", help="Mes YYYY-MM (por defecto actual)")
    p_bal.set_defaults(func=cmd_balance)

    p_pres = sub.add_parser("presupuesto", help="Consulta o configura presupuestos mensuales")
    p_pres.add_argument("action", choices=["list", "set"])
    p_pres.add_argument("--mes", help="Mes YYYY-MM")
    p_pres.add_argument("--categoria")
    p_pres.add_argument("--tope", type=float)
    p_pres.set_defaults(func=cmd_presupuesto)

    p_venc = sub.add_parser("vencimientos", help="Lista o registra obligaciones fijas")
    p_venc.add_argument("action", choices=["list", "add"])
    p_venc.add_argument("--nombre")
    p_venc.add_argument("--dia", type=int)
    p_venc.add_argument("--monto", type=float, default=0.0)
    p_venc.add_argument("--cuenta")
    p_venc.add_argument("--categoria")
    p_venc.add_argument("--frecuencia", default="mensual", choices=["mensual", "quincenal", "bimestral", "trimestral", "semestral", "anual"])
    p_venc.add_argument("--notas", default="")
    p_venc.set_defaults(func=cmd_vencimientos)

    p_sg = sub.add_parser("sync-gmail", help="Ejecuta ingesta incremental de alertas bancarias en Gmail")
    p_sg.set_defaults(func=cmd_sync_gmail)

    p_ss = sub.add_parser("sync-sheets", help="Sincroniza SQLite hacia el Google Sheet Maestro")
    p_ss.set_defaults(func=cmd_sync_sheets)

    p_obs = sub.add_parser("publish-obsidian", help="Actualiza Dashboard_Finanzas.md en Tri-Capa")
    p_obs.add_argument("--mes", help="Mes YYYY-MM")
    p_obs.add_argument("--no-push", action="store_true", help="Solo escribe local sin git push ni Drive")
    p_obs.set_defaults(func=cmd_publish_obsidian)

    p_all = sub.add_parser("sync-all", help="Ejecuta el ciclo completo de sincronizacion del cronjob")
    p_all.set_defaults(func=cmd_sync_all)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
