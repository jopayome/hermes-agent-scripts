#!/usr/bin/env python3
"""
🎯 cazador_pareto.py — Cazador Mensual de Comandos Pareto 80/20 (Solo Lectura sobre state.db)
Analiza las peticiones reales de Jimmy en Telegram, identifica:
  1. Top comandos repetitivos (candidatos a Fast-Path o Skill dedicado).
  2. Salud de los atajos actuales del Fast-Path (cuáles sí se usan y cuáles llevan 0 usos).
  3. Consumo de tokens y eficiencia de caché del periodo.
Guarda el reporte Markdown en Obsidian (05_Hermes/02_Entregas_e_Informes/) y opcionalmente
sincroniza Tri-Capa (--publish) y envía resumen ejecutivo a Telegram (--telegram).
"""

import argparse
import collections
import os
import re
import sqlite3
import subprocess
import urllib.parse
import urllib.request
from datetime import datetime

DB_PATH = "/root/.hermes/state.db"
VAULT_DIR = "/root/hermes-agent/obsidian_vault"
OUT_DIR = os.path.join(VAULT_DIR, "05_Hermes", "02_Entregas_e_Informes")
ENV_PATH = "/root/.hermes/.env"

IGNORE_NOISE = {
    "si", "sí", "si pf", "sí pf", "ok", "okay", "listo", "hola", "gracias",
    "vale", "perfecto", "autorizado", "no", "/new", "/reset", "/status", "/usage",
}

FASTPATH_BUCKETS = [
    ("Domótica (casa/luces/comedor/tv)", r"\b(casa|comedor|balc[oó]n|impresora|apagar luces|encender tv|apagar tv|/casa|/comedor|/balcon)\b"),
    ("H10 / Control Parental", r"\b(estado(\s+de)?\s+h10|castigo|(cortar|quitar|poner|restaurar|levantar)\s+internet)\b"),
    ("Tokens / Crédito GCP", r"\b(consumo de tokens|saldo de tokens|^tokens$)\b"),
    ("Cierre de jornada", r"\b(cierra el d[ií]a|consolida la jornada|cierre de jornada)\b"),
    ("Sincronizar Vault", r"\b(sincroniza(r)? (el )?(vault|obsidian|segundo cerebro))\b"),
    ("Delegación a Anti", r"(^@?anti\b|dile a anti|p[ií]dele a anti)"),
    ("URLs -> extract_url", r"https?://\S+"),
]


def clean_msg(raw: str) -> str:
    txt = re.sub(r'^\[Replying to:\s*".*?"\]\s*', '', (raw or "").strip(), flags=re.DOTALL)
    txt = re.sub(r'^\[[^\]]+\]\s*', '', txt).strip()
    txt = re.sub(r'\s+', ' ', txt).strip()
    return txt


def send_telegram(text: str):
    if not os.path.exists(ENV_PATH):
        return
    env = {}
    for line in open(ENV_PATH, encoding="utf-8"):
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.strip().split("=", 1)
            env[k] = v.strip().strip('"').strip("'")
    tok = env.get("TELEGRAM_BOT_TOKEN")
    chat = (env.get("TELEGRAM_ALLOWED_USERS") or "").split(",")[0].strip()
    if not tok or not chat:
        return
    data = urllib.parse.urlencode({"chat_id": chat, "text": text[:3900]}).encode("utf-8")
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=data)
    try:
        urllib.request.urlopen(req, timeout=10)
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--publish", action="store_true", help="Guardar en Obsidian + Git + Drive")
    ap.add_argument("--telegram", action="store_true", help="Enviar resumen ejecutivo a Telegram")
    args = ap.parse_args()

    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    cur = conn.cursor()

    cutoff_sql = f"-{args.days} days"
    rows = cur.execute("""
        SELECT m.content, m.timestamp
        FROM messages m
        JOIN sessions s ON s.id = m.session_id
        WHERE m.role = 'user' AND s.source = 'telegram'
          AND m.content IS NOT NULL AND m.timestamp >= strftime('%s', 'now', ?)
        ORDER BY m.timestamp DESC
    """, (cutoff_sql,)).fetchall()

    tok_row = cur.execute("""
        SELECT count(*), coalesce(sum(api_call_count),0), coalesce(sum(input_tokens),0),
               coalesce(sum(output_tokens),0), coalesce(sum(cache_read_tokens),0)
        FROM sessions
        WHERE source = 'telegram' AND started_at >= strftime('%s', 'now', ?)
    """, (cutoff_sql,)).fetchone()
    conn.close()

    total_msgs = len(rows)
    cmd_counts = collections.Counter()
    fp_counts = collections.Counter()

    for raw, _ in rows:
        c = clean_msg(raw)
        if not c or c.startswith(("[System", "CRON", "@image:")):
            continue
        cl = re.sub(r"[^\w\sáéíóúñ/:-]", "", c.lower()).strip()
        cl = re.sub(r"\s+", " ", cl)
        for name, pat in FASTPATH_BUCKETS:
            if re.search(pat, cl):
                fp_counts[name] += 1
                break
        if cl and cl not in IGNORE_NOISE and len(cl) <= 90:
            cmd_counts[cl] += 1

    actionable_total = sum(cmd_counts.values()) or 1
    top_cmds = [(k, v) for k, v in cmd_counts.most_common(15) if v >= 2]

    sesiones, llamadas, in_tok, out_tok, cache_tok = tok_row
    cache_pct = (cache_tok * 100.0 / max(in_tok + cache_tok, 1))

    hoy = datetime.now()
    ym = hoy.strftime("%Y-%m")
    fecha_str = hoy.strftime("%Y-%m-%d %H:%M")

    lines = [
        f"# 🎯 Reporte Pareto de Peticiones Hermes ({ym})",
        "",
        f"**Fecha:** {fecha_str} | **Ventana analizada:** últimos {args.days} días | **Mensajes Telegram:** {total_msgs}",
        "",
        "## Resumen de Eficiencia (Tokens y Caché)",
        f"* **Sesiones:** {sesiones} | **Llamadas LLM:** {llamadas}",
        f"* **Tokens nuevos entrada:** {in_tok:,} | **Salida:** {out_tok:,} | **Leídos de caché:** {cache_tok:,} (**{cache_pct:.1f} %** desde caché)",
        "",
        "## 1. Pareto de Peticiones Repetitivas (Candidatas a Optimizar)",
        "| # | Petición normalizada | Veces | % | Acumulado |",
        "| :---: | :--- | :---: | :---: | :---: |",
    ]
    acum = 0.0
    if top_cmds:
        for idx, (cmd, cnt) in enumerate(top_cmds, 1):
            pct = cnt * 100.0 / actionable_total
            acum += pct
            lines.append(f"| {idx} | `{cmd}` | {cnt} | {pct:.1f} % | {acum:.1f} % |")
    else:
        lines.append("| — | *(Sin peticiones repetidas >=2 veces en la ventana)* | 0 | 0 % | 0 % |")

    lines += [
        "",
        "## 2. Uso Real de Atajos Fast-Path Minimalista",
        "| Atajo Fast-Path | Usos (30d) | Estado |",
        "| :--- | :---: | :--- |",
    ]
    for name, _ in FASTPATH_BUCKETS:
        n = fp_counts.get(name, 0)
        estado = "Activo" if n > 0 else "Sin uso (evaluar poda)"
        lines.append(f"| {name} | {n} | {estado} |")

    report_md = "\n".join(lines) + "\n"
    print(report_md)

    drive_link = ""
    if args.publish:
        os.makedirs(OUT_DIR, exist_ok=True)
        out_file = os.path.join(OUT_DIR, f"Pareto_Peticiones_{ym}.md")
        with open(out_file, "w", encoding="utf-8") as f:
            f.write(report_md)
        subprocess.run(["git", "-C", VAULT_DIR, "add", out_file], check=False, timeout=30)
        subprocess.run(["git", "-C", VAULT_DIR, "commit", "-m", f"docs(hermes): reporte Pareto peticiones {ym}"], check=False, timeout=30)
        subprocess.run(["git", "-C", VAULT_DIR, "pull", "--rebase", "--autostash", "origin", "main"], check=False, timeout=30)
        subprocess.run(["git", "-C", VAULT_DIR, "push", "origin", "main"], check=False, timeout=45)
        sync = subprocess.run(
            ["python3", "/root/hermes-agent/sincronizar_vault_drive.py", out_file],
            capture_output=True, text=True, timeout=60
        )
        m_link = re.search(r"https://docs\.google\.com/\S+", sync.stdout)
        if m_link:
            drive_link = m_link.group(0)

    if args.telegram:
        top3 = "\n".join(f"• {cnt}x `{cmd}`" for cmd, cnt in top_cmds[:5]) or "• Sin repeticiones >=2x"
        sin_uso = [name for name, _ in FASTPATH_BUCKETS if fp_counts.get(name, 0) == 0]
        msg = (
            f"🎯 Pareto Mensual Hermes ({ym} · {args.days}d)\n"
            f"Mensajes: {total_msgs} | Caché: {cache_pct:.1f}%\n\n"
            f"Top repetitivas:\n{top3}\n\n"
            f"Atajos sin uso: {', '.join(sin_uso) if sin_uso else 'Ninguno'}"
        )
        if drive_link:
            msg += f"\n\nReporte completo (TCL): {drive_link}"
        send_telegram(msg)


if __name__ == "__main__":
    main()
