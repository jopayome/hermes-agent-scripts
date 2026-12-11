#!/usr/bin/env python3
"""Finanzas Staging Buffer — transacciones crudas (Gmail / OCR) antes de finanzas.db.

Ciclo de vida de una fila:
  pendiente  -> llega cruda (Gmail parseado, OCR, manual); puede tener match_info 'posible'
  listo      -> consolidacion no encontro duplicado firme (candidata a insertar)
  confirmado -> insertada en finanzas.db (insertar_movimiento)
  duplicado  -> RIT (Monto + ventana ±5min + Cuenta/Comercio) o hash_unico la descarto
  rechazado  -> Jimmy/Hermes la descarto
  error      -> parse fallido (monto=0) o fallo al insertar

Uso:
  python3 buffer/buffer.py ingest-gmail [--max 50] [--query "..."]
  python3 buffer/buffer.py ingest --input msgs.json            # salida de google_api.py gmail search
  python3 buffer/buffer.py ingest-ocr --input movs.json        # JSON estilo add-batch (vision_analyze)
  python3 buffer/buffer.py list [--estado X] [--limite N] [--json]
  python3 buffer/buffer.py consolidate [--auto] [--json]       # RIT vs finanzas.db
  python3 buffer/buffer.py confirmar --ids 1,2 | --todas [--dry-run] [--json]
  python3 buffer/buffer.py rechazar --ids 1,2 | --todas
  python3 buffer/buffer.py stats [--json]
  python3 buffer/buffer.py purge [--dias 30]
"""

import argparse
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent          # .../finanzas/buffer
FIN_DIR = BASE_DIR.parent                           # .../finanzas
BUFFER_DB = BASE_DIR / "buffer.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"
GOOGLE_API = Path(
    "/root/.hermes/skills/productivity/google-workspace/scripts/google_api.py"
)

sys.path.insert(0, str(FIN_DIR))
import finanzas  # noqa: E402  (motor: insertar_movimiento, resolve_cuenta_id, normalize_text, MovimientoDuplicado)

# Ruteo de remitentes -> cuenta + parser
RUTEO_BANCOS = [
    {
        "dominios": ("an.notificacionesbancolombia.com", "ayn.notificacionesbancolombia.com"),
        "cuenta": "Bancolombia",
        "parser": "bancolombia_alertas",
    },
]

VENTANA_MIN = 5  # Regla de Idempotencia Triple: ventana de tiempo +/- N minutos

ESTADOS_ACTIVOS = ("pendiente", "listo")


def get_buf_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(BUFFER_DB))
    conn.row_factory = sqlite3.Row
    return conn


def ensure_buf_schema(conn: sqlite3.Connection) -> None:
    if SCHEMA_PATH.exists():
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    else:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS staging_transacciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fuente TEXT NOT NULL DEFAULT 'manual',
                gmail_msg_id TEXT UNIQUE,
                raw_snippet TEXT NOT NULL DEFAULT '',
                raw_json TEXT NOT NULL DEFAULT '',
                fecha TEXT NOT NULL DEFAULT '',
                monto REAL NOT NULL DEFAULT 0,
                tipo TEXT NOT NULL DEFAULT 'gasto',
                cuenta TEXT NOT NULL DEFAULT '',
                destino TEXT NOT NULL DEFAULT '',
                comercio TEXT NOT NULL DEFAULT '',
                descripcion TEXT NOT NULL DEFAULT '',
                categoria TEXT NOT NULL DEFAULT '',
                estado TEXT NOT NULL DEFAULT 'pendiente',
                hash_buffer TEXT NOT NULL DEFAULT '',
                match_info TEXT NOT NULL DEFAULT '',
                error_msg TEXT NOT NULL DEFAULT '',
                creado_en TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                procesado_en TEXT
            )
            """
        )
    conn.commit()


# -------------------- Utilidades de fecha --------------------

def _descomponer_fecha(s: str) -> tuple[datetime | None, bool]:
    """-> (datetime, tiene_hora). Soporta 'YYYY-MM-DD', 'YYYY-MM-DD HH:MM[:SS]', 'DD/MM/YYYY'."""
    if not s:
        return None, False
    s = s.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M", "%d/%m/%Y %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt), True
        except ValueError:
            continue
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, fmt), False
        except ValueError:
            continue
    return None, False


def _parsear_fecha(fecha: str, hora: str = "") -> str:
    """Normaliza fecha/hora a 'YYYY-MM-DD HH:MM:00' (o 'YYYY-MM-DD' si no hay hora)."""
    if not fecha:
        return ""
    f = fecha.strip()
    h = hora.strip() if hora else ""
    if re.match(r"^\d{2}/\d{2}/\d{4}$", f):  # DD/MM/YYYY -> YYYY-MM-DD
        d, m, y = f.split("/")
        f = f"{y}-{m}-{d}"
    if h:
        return f"{f} {h}:00"
    if re.match(r"^\d{4}-\d{2}-\d{2}$", f):
        return f
    dt, _ = _descomponer_fecha(f)
    return dt.strftime("%Y-%m-%d %H:%M:00") if dt else f


# -------------------- Deduplicacion (Regla de Idempotencia Triple) --------------------

def _hash_buffer(fecha: str, monto: float, tipo: str, cuenta: str, comercio: str) -> str:
    raw = f"{fecha.strip()}|{monto:.2f}|{tipo.strip().lower()}|{finanzas.normalize_text(cuenta)}|{finanzas.normalize_text(comercio)}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def buscar_duplicado_finanzas(
    fin_conn: sqlite3.Connection,
    fecha: str,
    monto: float,
    cuenta: str,
    comercio: str,
    ventana_min: int = VENTANA_MIN,
) -> dict | None:
    """RIT contra finanzas.db: Monto igual + ventana ±N min + Cuenta/Comercio.

    Retorna {'nivel': 'firme'|'posible', 'mov_id', 'mov_fecha', 'mov_comercio', 'detalle'}
    o None. 'firme' = mismo comercio (o sin comercio que contradiga); 'posible' =
    mismo monto/cuenta/ventana pero comercio distinto (requiere revision humana).
    """
    if not fecha or monto <= 0:
        return None
    try:
        cuenta_id = finanzas.resolve_cuenta_id(fin_conn, cuenta)
    except ValueError:
        return None  # cuenta desconocida: no se puede comparar
    monto = round(float(monto), 2)
    rows = fin_conn.execute(
        """
        SELECT id, fecha, monto, tipo, comercio FROM movimientos
        WHERE cuenta_id = ? AND ABS(monto - ?) < 0.005 AND estado != 'anulado'
        """,
        (cuenta_id, monto),
    ).fetchall()
    f_dt, f_hora = _descomponer_fecha(fecha)
    if f_dt is None:
        return None
    for r in rows:
        r_dt, r_hora = _descomponer_fecha(r["fecha"])
        if r_dt is None:
            continue
        if f_hora and r_hora:
            dentro = abs((r_dt - f_dt).total_seconds()) <= ventana_min * 60
        else:
            dentro = r_dt.date() == f_dt.date()  # sin hora en alguno -> comparar por dia
        if not dentro:
            continue
        nc = finanzas.normalize_text(comercio or "")
        nr = finanzas.normalize_text(r["comercio"] or "")
        if nc and nr and nc != nr and nc not in nr and nr not in nc:
            return {
                "nivel": "posible",
                "mov_id": r["id"],
                "mov_fecha": r["fecha"],
                "mov_comercio": r["comercio"] or "",
                "detalle": "mismo monto/cuenta/ventana pero comercio distinto (revisar)",
            }
        return {
            "nivel": "firme",
            "mov_id": r["id"],
            "mov_fecha": r["fecha"],
            "mov_comercio": r["comercio"] or "",
            "detalle": f"RIT: monto {monto:,.2f} + ventana ±{ventana_min}min + cuenta/comercio",
        }
    return None


def buscar_duplicado_buffer(
    buf_conn: sqlite3.Connection,
    excluir_id: int | None,
    fecha: str,
    monto: float,
    cuenta: str,
    comercio: str,
    ventana_min: int = VENTANA_MIN,
) -> dict | None:
    """RIT intra-buffer: otra fila activa con mismo monto/ventana/cuenta-comercio."""
    rows = buf_conn.execute(
        """
        SELECT id, fecha, monto, tipo, cuenta, comercio FROM staging_transacciones
        WHERE estado IN ('pendiente', 'listo') AND id != ?
          AND ABS(monto - ?) < 0.005
        """,
        (excluir_id or -1, round(float(monto), 2)),
    ).fetchall()
    f_dt, f_hora = _descomponer_fecha(fecha)
    if f_dt is None:
        return None
    for r in rows:
        r_dt, r_hora = _descomponer_fecha(r["fecha"])
        if r_dt is None:
            continue
        if f_hora and r_hora:
            dentro = abs((r_dt - f_dt).total_seconds()) <= ventana_min * 60
        else:
            dentro = r_dt.date() == f_dt.date()
        if not dentro:
            continue
        nc = finanzas.normalize_text(comercio or "")
        nr = finanzas.normalize_text(r["comercio"] or "")
        mismo_comercio = (not nc) or (not nr) or nc == nr or nc in nr or nr in nc
        if not mismo_comercio:
            continue
        return {"buffer_id": r["id"], "buffer_fecha": r["fecha"], "buffer_comercio": r["comercio"] or ""}
    return None


# -------------------- Ingesta --------------------

def _cargar_json(texto: str):
    if not texto or not texto.strip():
        return []
    try:
        data = json.loads(texto)
    except json.JSONDecodeError:
        return None
    if isinstance(data, dict):
        return data.get("movimientos") or data.get("movs") or data.get("messages") or []
    return data


def _banco_para(msg: dict) -> dict | None:
    desde = str(msg.get("from", ""))
    asunto = str(msg.get("subject", ""))
    dominio = re.search(r"@([\w.\-]+)", desde)
    dom = dominio.group(1).lower() if dominio else ""
    for b in RUTEO_BANCOS:
        if any(d in dom for d in b["dominios"]) or any(k in asunto.lower() for k in b["dominios"]):
            return b
    if "bancolombia" in (desde + " " + asunto).lower():
        return RUTEO_BANCOS[0]
    return None


def _gmail_get_body(msg_id: str, limite: int = 2500) -> str:
    try:
        res = subprocess.run(
            [sys.executable, str(GOOGLE_API), "gmail", "get", str(msg_id)],
            capture_output=True, text=True, timeout=60,
        )
        if res.returncode != 0:
            return ""
        data = json.loads(res.stdout)
        body = str(data.get("body", ""))
        return body[:limite]
    except Exception:
        return ""


def _procesar_mensaje_gmail(buf_conn: sqlite3.Connection, msg: dict) -> str:
    """Inserta un mensaje Gmail en staging. Retorna 'nuevo'|'ya_existia'|'sin_parsear'|'reparada'."""
    msg_id = str(msg.get("id", ""))
    if not msg_id:
        return "sin_parsear"
    existente = buf_conn.execute(
        "SELECT id, estado FROM staging_transacciones WHERE gmail_msg_id = ?", (msg_id,)
    ).fetchone()
    if existente and existente["estado"] != "error":
        return "ya_existia"
    snippet = str(msg.get("snippet", ""))
    banco = _banco_para(msg)
    if not banco:
        _insertar_staging(
            buf_conn, fuente="gmail", gmail_msg_id=msg_id, snippet=snippet,
            monto=0.0, estado="error", error_msg="remitente_no_bancario",
        )
        return "sin_parsear"
    parser_mod = __import__(f"parsers.{banco['parser']}", fromlist=[banco["parser"]])
    parsed = parser_mod.parse_bancolombia_email(snippet)
    if not parsed:
        cuerpo = _gmail_get_body(msg_id)
        parsed = parser_mod.parse_bancolombia_email(cuerpo or snippet)
    if not parsed:
        _insertar_staging(
            buf_conn, fuente="gmail", gmail_msg_id=msg_id, snippet=snippet,
            monto=0.0, estado="error", error_msg="parse_fallido",
        )
        return "sin_parsear"
    extra = ""
    if parsed.get("llave"):
        extra += f" llave {parsed['llave']}"
    if parsed.get("cuenta_destino"):
        extra += f" a cuenta *{parsed['cuenta_destino']}"
    if parsed.get("cuenta"):
        extra += f" {parsed['cuenta']}"
    descripcion = f"Alerta {banco['cuenta']}{extra}"
    if existente:  # reparar fila en estado 'error'
        buf_conn.execute(
            """
            UPDATE staging_transacciones SET
                raw_snippet = ?, fecha = ?, monto = ?, tipo = ?, cuenta = ?,
                comercio = ?, descripcion = ?, estado = 'pendiente',
                error_msg = '', match_info = ''
            WHERE id = ?
            """,
            (snippet[:2000], _parsear_fecha(parsed.get("fecha", ""), parsed.get("hora", "")),
             round(float(parsed["monto"]), 2), parsed.get("tipo", "gasto"), banco["cuenta"],
             parsed.get("comercio", ""), descripcion, existente["id"]),
        )
        buf_conn.commit()
        return "reparada"
    _insertar_staging(
        buf_conn,
        fuente="gmail",
        gmail_msg_id=msg_id,
        snippet=snippet,
        fecha=_parsear_fecha(parsed.get("fecha", ""), parsed.get("hora", "")),
        monto=parsed["monto"],
        tipo=parsed.get("tipo", "gasto"),
        cuenta=banco["cuenta"],
        comercio=parsed.get("comercio", ""),
        descripcion=descripcion,
    )
    return "nuevo"


def _insertar_staging(
    buf_conn: sqlite3.Connection,
    *,
    fuente: str,
    gmail_msg_id: str | None = None,
    snippet: str = "",
    raw_json: str = "",
    fecha: str = "",
    monto: float,
    tipo: str = "gasto",
    cuenta: str = "",
    destino: str = "",
    comercio: str = "",
    descripcion: str = "",
    categoria: str = "",
    estado: str = "pendiente",
    error_msg: str = "",
) -> int | None:
    hash_b = _hash_buffer(fecha, monto, tipo, cuenta, comercio)
    cur = buf_conn.execute(
        """
        INSERT INTO staging_transacciones (
            fuente, gmail_msg_id, raw_snippet, raw_json, fecha, monto, tipo, cuenta,
            destino, comercio, descripcion, categoria, estado, hash_buffer, error_msg
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (fuente, gmail_msg_id, snippet[:2000], raw_json[:4000], fecha, round(float(monto), 2),
         tipo, cuenta.strip(), destino.strip(), comercio.strip(), descripcion.strip(),
         categoria.strip(), estado, hash_b, error_msg),
    )
    buf_conn.commit()
    return cur.lastrowid


def ingest_gmail(max_mensajes: int = 50, query: str | None = None) -> dict:
    """Consulta Gmail (dominios Bancolombia) y alimenta el buffer. Idempotente por gmail_msg_id."""
    buf_conn = get_buf_conn()
    try:
        ensure_buf_schema(buf_conn)
        q = query or "from:an.notificacionesbancolombia.com OR from:ayn.notificacionesbancolombia.com newer_than:2d"
        res = subprocess.run(
            [sys.executable, str(GOOGLE_API), "gmail", "search", q, "--max", str(max_mensajes)],
            capture_output=True, text=True, timeout=120,
        )
        if res.returncode != 0:
            raise RuntimeError(f"google_api.py gmail search fallo (rc={res.returncode}): {res.stderr.strip()[:400]}")
        out = res.stdout.strip()
        if not out or out == "No messages found.":
            msgs = []
        else:
            msgs = json.loads(out)
        nuevos = ya = sin_parsear = reparadas = 0
        for m in msgs:
            r = _procesar_mensaje_gmail(buf_conn, m)
            if r == "nuevo":
                nuevos += 1
            elif r == "reparada":
                reparadas += 1
            elif r == "ya_existia":
                ya += 1
            else:
                sin_parsear += 1
        return {
            "status": "ok",
            "query": q,
            "mensajes_consultados": len(msgs),
            "nuevos": nuevos,
            "reparadas": reparadas,
            "ya_existian": ya,
            "sin_parsear": sin_parsear,
        }
    finally:
        buf_conn.close()


def ingest_mensajes_json(texto: str) -> dict:
    """Ingesta desde JSON con formato gmail search (google_api.py). Para pruebas/manual."""
    buf_conn = get_buf_conn()
    try:
        ensure_buf_schema(buf_conn)
        msgs = _cargar_json(texto)
        if msgs is None:
            return {"status": "error", "error": "JSON invalido"}
        nuevos = ya = sin_parsear = reparadas = 0
        for m in msgs:
            r = _procesar_mensaje_gmail(buf_conn, m)
            if r == "nuevo":
                nuevos += 1
            elif r == "reparada":
                reparadas += 1
            elif r == "ya_existia":
                ya += 1
            else:
                sin_parsear += 1
        return {"status": "ok", "mensajes": len(msgs), "nuevos": nuevos, "reparadas": reparadas, "ya_existian": ya, "sin_parsear": sin_parsear}
    finally:
        buf_conn.close()


def ingest_ocr(texto: str) -> dict:
    """Ingesta OCR (vision_analyze -> JSON estilo add-batch) al buffer, fuente='ocr'."""
    buf_conn = get_buf_conn()
    try:
        ensure_buf_schema(buf_conn)
        data = _cargar_json(texto)
        if data is None:
            return {"status": "error", "error": "JSON invalido"}
        if isinstance(data, dict):
            data = data.get("movimientos") or data.get("movs") or []
        nuevos = errores = 0
        for item in data:
            if not isinstance(item, dict):
                errores += 1
                continue
            try:
                monto = float(item.get("monto", item.get("valor", 0)))
                tipo = str(item.get("tipo", "gasto")).strip().lower()
                if tipo not in ("ingreso", "gasto", "transferencia"):
                    raise ValueError(f"tipo invalido: {tipo}")
                if monto <= 0:
                    raise ValueError("monto debe ser > 0")
                comercio = item.get("comercio") or item.get("concepto") or item.get("detalle") or ""
                _insertar_staging(
                    buf_conn,
                    fuente="ocr",
                    fecha=_parsear_fecha(str(item.get("fecha", ""))),
                    monto=monto,
                    tipo=tipo,
                    cuenta=str(item.get("cuenta") or item.get("cuenta_origen") or ""),
                    destino=str(item.get("destino") or item.get("cuenta_destino") or ""),
                    comercio=str(comercio),
                    descripcion=str(item.get("descripcion") or ""),
                    categoria=str(item.get("categoria") or ""),
                    raw_json=json.dumps(item, ensure_ascii=False),
                )
                nuevos += 1
            except Exception as exc:
                _insertar_staging(
                    buf_conn, fuente="ocr", monto=0.0, estado="error",
                    error_msg=f"ingest_ocr: {exc}", raw_json=json.dumps(item, ensure_ascii=False),
                )
                errores += 1
        return {"status": "ok", "items": len(data), "nuevos": nuevos, "errores": errores}
    finally:
        buf_conn.close()


# -------------------- Consolidacion (RIT vs finanzas.db) --------------------

def consolidate(fin_conn: sqlite3.Connection, auto: bool = False) -> dict:
    """Compara staging activo contra finanzas.db (RIT) y marca duplicados / listos.

    Con auto=True, inserta directamente las filas que auto-categorizan por reglas;
    las 'por_clasificar' quedan 'listo' esperando confirmacion humana.
    """
    buf_conn = get_buf_conn()
    try:
        ensure_buf_schema(buf_conn)
        rows = buf_conn.execute(
            "SELECT * FROM staging_transacciones WHERE estado IN ('pendiente', 'listo') ORDER BY id"
        ).fetchall()
        resumen = {"revisadas": 0, "duplicados": 0, "posibles": 0, "listos": 0,
                   "auto_insertados": 0, "errores": 0, "detalle": []}
        for r in rows:
            if r["monto"] <= 0:
                continue
            det = {"id": r["id"], "fecha": r["fecha"], "monto": r["monto"], "tipo": r["tipo"],
                   "cuenta": r["cuenta"], "comercio": r["comercio"] or "-"}
            resumen["revisadas"] += 1
            dup = buscar_duplicado_finanzas(fin_conn, r["fecha"], r["monto"], r["cuenta"], r["comercio"])
            if dup:
                buf_conn.execute(
                    "UPDATE staging_transacciones SET match_info = ?, procesado_en = datetime('now','localtime') WHERE id = ?",
                    (json.dumps(dup, ensure_ascii=False), r["id"]),
                )
                if dup["nivel"] == "firme":
                    buf_conn.execute("UPDATE staging_transacciones SET estado = 'duplicado' WHERE id = ?", (r["id"],))
                    resumen["duplicados"] += 1
                    det.update({"resultado": "duplicado", "match": dup})
                else:
                    resumen["posibles"] += 1
                    det.update({"resultado": "posible_duplicado", "match": dup})
                resumen["detalle"].append(det)
                continue
            if auto:
                try:
                    kwargs = dict(
                        tipo=r["tipo"], monto=r["monto"], cuenta=r["cuenta"] or "",
                        destino=r["destino"] or None, categoria=r["categoria"] or None,
                        comercio=r["comercio"] or "", descripcion=r["descripcion"] or "",
                        fecha=r["fecha"] or None,
                        origen="gmail" if r["fuente"] == "gmail" else "extracto",
                        gmail_msg_id=r["gmail_msg_id"], dry_run=True,
                    )
                    payload = finanzas.insertar_movimiento(fin_conn, **kwargs)
                    if payload["estado"] == "confirmado":
                        finanzas.insertar_movimiento(fin_conn, **{**kwargs, "dry_run": False})
                        buf_conn.execute(
                            "UPDATE staging_transacciones SET estado = 'confirmado', procesado_en = datetime('now','localtime') WHERE id = ?",
                            (r["id"],),
                        )
                        resumen["auto_insertados"] += 1
                        det.update({"resultado": "auto_insertado", "mov_id": payload["id"]})
                    else:
                        buf_conn.execute("UPDATE staging_transacciones SET estado = 'listo' WHERE id = ?", (r["id"],))
                        resumen["listos"] += 1
                        det.update({"resultado": "listo_por_clasificar"})
                except finanzas.MovimientoDuplicado:
                    buf_conn.execute(
                        "UPDATE staging_transacciones SET estado = 'duplicado', match_info = 'hash_unico exacto', procesado_en = datetime('now','localtime') WHERE id = ?",
                        (r["id"],),
                    )
                    resumen["duplicados"] += 1
                    det.update({"resultado": "duplicado", "match": "hash_unico"})
                except Exception as exc:
                    buf_conn.execute(
                        "UPDATE staging_transacciones SET estado = 'error', error_msg = ?, procesado_en = datetime('now','localtime') WHERE id = ?",
                        (str(exc)[:300], r["id"]),
                    )
                    resumen["errores"] += 1
                    det.update({"resultado": "error", "error": str(exc)})
            else:
                buf_conn.execute("UPDATE staging_transacciones SET estado = 'listo' WHERE id = ?", (r["id"],))
                resumen["listos"] += 1
                det.update({"resultado": "listo"})
            resumen["detalle"].append(det)
        buf_conn.commit()
        fin_conn.commit()
        return resumen
    finally:
        buf_conn.close()


# -------------------- Confirmacion / rechazo --------------------

def confirmar(ids: list[int] | None = None, todas: bool = False, dry_run: bool = False) -> dict:
    """Inserta filas 'pendiente'/'listo' en finanzas.db via insertar_movimiento."""
    fin_conn = finanzas.get_conn()
    buf_conn = get_buf_conn()
    try:
        finanzas.ensure_schema(fin_conn)
        ensure_buf_schema(buf_conn)
        if ids:
            ph = ",".join("?" * len(ids))
            rows = buf_conn.execute(
                f"SELECT * FROM staging_transacciones WHERE estado IN ('pendiente', 'listo') AND id IN ({ph}) ORDER BY id",
                ids,
            ).fetchall()
        elif todas:
            rows = buf_conn.execute(
                "SELECT * FROM staging_transacciones WHERE estado IN ('pendiente', 'listo') ORDER BY id"
            ).fetchall()
        else:
            raise ValueError("Usa --ids 1,2,3 o --todas")
        resumen = {"confirmados": 0, "duplicados": 0, "errores": 0, "dry_run": dry_run, "detalle": []}
        for r in rows:
            det = {"id": r["id"], "fecha": r["fecha"], "monto": r["monto"], "tipo": r["tipo"],
                   "cuenta": r["cuenta"], "comercio": r["comercio"] or "-"}
            if r["monto"] <= 0:
                continue
            try:
                payload = finanzas.insertar_movimiento(
                    fin_conn,
                    tipo=r["tipo"], monto=r["monto"], cuenta=r["cuenta"] or "",
                    destino=r["destino"] or None, categoria=r["categoria"] or None,
                    comercio=r["comercio"] or "", descripcion=r["descripcion"] or "",
                    fecha=r["fecha"] or None,
                    origen="gmail" if r["fuente"] == "gmail" else "extracto",
                    gmail_msg_id=r["gmail_msg_id"], dry_run=dry_run,
                )
                if not dry_run:
                    buf_conn.execute(
                        "UPDATE staging_transacciones SET estado = 'confirmado', match_info = ?, procesado_en = datetime('now','localtime') WHERE id = ?",
                        (json.dumps({"mov_id": payload["id"], "estado_mov": payload["estado"]}, ensure_ascii=False), r["id"]),
                    )
                resumen["confirmados"] += 1
                det.update({"mov_id": payload["id"] if not dry_run else None, "estado_mov": payload["estado"]})
            except finanzas.MovimientoDuplicado:
                buf_conn.execute(
                    "UPDATE staging_transacciones SET estado = 'duplicado', match_info = 'hash_unico exacto', procesado_en = datetime('now','localtime') WHERE id = ?",
                    (r["id"],),
                )
                resumen["duplicados"] += 1
                det.update({"resultado": "duplicado"})
            except Exception as exc:
                buf_conn.execute(
                    "UPDATE staging_transacciones SET estado = 'error', error_msg = ?, procesado_en = datetime('now','localtime') WHERE id = ?",
                    (str(exc)[:300], r["id"]),
                )
                resumen["errores"] += 1
                det.update({"resultado": "error", "error": str(exc)})
            resumen["detalle"].append(det)
        buf_conn.commit()
        fin_conn.commit()
        return resumen
    finally:
        buf_conn.close()
        fin_conn.close()


def rechazar(ids: list[int] | None = None, todas: bool = False) -> dict:
    buf_conn = get_buf_conn()
    try:
        ensure_buf_schema(buf_conn)
        if ids:
            ph = ",".join("?" * len(ids))
            cur = buf_conn.execute(
                f"UPDATE staging_transacciones SET estado = 'rechazado', procesado_en = datetime('now','localtime') WHERE id IN ({ph})",
                ids,
            )
        elif todas:
            cur = buf_conn.execute(
                "UPDATE staging_transacciones SET estado = 'rechazado', procesado_en = datetime('now','localtime') WHERE estado IN ('pendiente', 'listo')"
            )
        else:
            raise ValueError("Usa --ids 1,2,3 o --todas")
        buf_conn.commit()
        return {"status": "ok", "rechazadas": cur.rowcount}
    finally:
        buf_conn.close()


def listar(estado: str | None = None, limite: int = 30) -> list[dict]:
    buf_conn = get_buf_conn()
    try:
        ensure_buf_schema(buf_conn)
        sql = "SELECT * FROM staging_transacciones"
        params: list = []
        if estado:
            sql += " WHERE estado = ?"
            params.append(estado)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limite)
        return [dict(r) for r in buf_conn.execute(sql, params).fetchall()]
    finally:
        buf_conn.close()


def stats() -> dict:
    buf_conn = get_buf_conn()
    try:
        ensure_buf_schema(buf_conn)
        por_estado = {
            r["estado"]: r["n"]
            for r in buf_conn.execute(
                "SELECT estado, COUNT(*) AS n FROM staging_transacciones GROUP BY estado"
            ).fetchall()
        }
        por_fuente = {
            r["fuente"]: r["n"]
            for r in buf_conn.execute(
                "SELECT fuente, COUNT(*) AS n FROM staging_transacciones GROUP BY fuente"
            ).fetchall()
        }
        total = buf_conn.execute("SELECT COUNT(*) FROM staging_transacciones").fetchone()[0]
        return {"total": total, "por_estado": por_estado, "por_fuente": por_fuente}
    finally:
        buf_conn.close()


def purge(dias: int = 30) -> dict:
    buf_conn = get_buf_conn()
    try:
        ensure_buf_schema(buf_conn)
        limite = (datetime.now() - timedelta(days=dias)).strftime("%Y-%m-%d %H:%M:%S")
        cur = buf_conn.execute(
            """
            DELETE FROM staging_transacciones
            WHERE estado IN ('confirmado', 'duplicado', 'rechazado')
              AND procesado_en IS NOT NULL AND procesado_en < ?
            """,
            (limite,),
        )
        buf_conn.commit()
        return {"status": "ok", "eliminadas": cur.rowcount}
    finally:
        buf_conn.close()


# -------------------- CLI --------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Finanzas Staging Buffer (Gmail/OCR -> finanzas.db)")
    p.add_argument("--json", action="store_true", help="Salida JSON")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", help="Salida JSON")
    sub = p.add_subparsers(dest="command", required=True)

    pg = sub.add_parser("ingest-gmail", parents=[common], help="Consulta Gmail (Bancolombia) y alimenta el buffer")
    pg.add_argument("--max", type=int, default=50)
    pg.add_argument("--query", default=None)
    pg.set_defaults(func="ingest_gmail")

    pj = sub.add_parser("ingest", parents=[common], help="Ingesta desde JSON formato gmail search (pruebas/manual)")
    pj.add_argument("--input", default="-")
    pj.set_defaults(func="ingest_json")

    po = sub.add_parser("ingest-ocr", parents=[common], help="Ingesta OCR: JSON estilo add-batch (vision_analyze)")
    po.add_argument("--input", default="-")
    po.set_defaults(func="ingest_ocr")

    pl = sub.add_parser("list", parents=[common], help="Lista filas del buffer")
    pl.add_argument("--estado", choices=["pendiente", "listo", "duplicado", "confirmado", "rechazado", "error"])
    pl.add_argument("--limite", type=int, default=30)
    pl.set_defaults(func="list")

    pc = sub.add_parser("consolidate", parents=[common], help="RIT vs finanzas.db: marca duplicados y listos")
    pc.add_argument("--auto", action="store_true", help="Inserta directo las que auto-categorizan")
    pc.set_defaults(func="consolidate")

    pcf = sub.add_parser("confirmar", parents=[common], help="Inserta filas seleccionadas en finanzas.db")
    pcf.add_argument("--ids", default="")
    pcf.add_argument("--todas", action="store_true")
    pcf.add_argument("--dry-run", action="store_true")
    pcf.set_defaults(func="confirmar")

    pr = sub.add_parser("rechazar", parents=[common], help="Marca filas como rechazadas")
    pr.add_argument("--ids", default="")
    pr.add_argument("--todas", action="store_true")
    pr.set_defaults(func="rechazar")

    ps = sub.add_parser("stats", parents=[common], help="Conteos por estado y fuente")
    ps.set_defaults(func="stats")

    pp = sub.add_parser("purge", parents=[common], help="Limpia filas procesadas antiguas")
    pp.add_argument("--dias", type=int, default=30)
    pp.set_defaults(func="purge")
    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    cmd = args.command

    def _ids() -> list[int] | None:
        if args.todas:
            return None
        if not args.ids:
            raise ValueError("--ids o --todas requerido")
        return [int(x) for x in args.ids.split(",") if x.strip()]

    try:
        if cmd == "ingest-gmail":
            res = ingest_gmail(max_mensajes=args.max, query=args.query)
        elif cmd == "ingest":
            texto = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
            res = ingest_mensajes_json(texto)
        elif cmd == "ingest-ocr":
            texto = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
            res = ingest_ocr(texto)
        elif cmd == "list":
            res = listar(estado=args.estado, limite=args.limite)
        elif cmd == "consolidate":
            fin_conn = finanzas.get_conn()
            try:
                finanzas.ensure_schema(fin_conn)
                res = consolidate(fin_conn, auto=args.auto)
            finally:
                fin_conn.close()
        elif cmd == "confirmar":
            res = confirmar(ids=_ids(), todas=args.todas, dry_run=args.dry_run)
        elif cmd == "rechazar":
            res = rechazar(ids=_ids(), todas=args.todas)
        elif cmd == "stats":
            res = stats()
        elif cmd == "purge":
            res = purge(dias=args.dias)
        else:
            raise ValueError(f"comando desconocido: {cmd}")

        if cmd == "list":
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            elif not res:
                print("Buffer vacio (filtro sin resultados).")
            else:
                print(f"📥 Staging Buffer ({len(res)} fila(s)):")
                for r in res:
                    print(
                        f"  #{r['id']} [{r['estado']:<10}] {r['fuente']:<5} | {r['fecha'] or '-':<16} | "
                        f"{r['tipo']:<12} | ${r['monto']:,.2f} | {r['cuenta'] or '-':<12} | {r['comercio'] or '-'}"
                    )
        else:
            print(json.dumps(res, ensure_ascii=False, indent=2))
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
