"""
Parsers de alertas transaccionales Bancolombia (correos de notificaciones).

Dominios oficiales (skill finanzas): an.notificacionesbancolombia.com y
ayn.notificacionesbancolombia.com.

Formatos reales observados (dic 2026):
  1. Compra:  "Compraste $31.950,00 en SUPERMERCADO MI TIER con tu T.Deb *9732, el 05/12/2026 a las 14:24"
  2. QR:      "JIMMY RICARDO OPAYOME ALVARADO pagaste $20000.00 por codigo QR desde tu cuenta *4043 a la llave 0087238337 el 09/12/2026 a las 13:02"
  3. Transf. entrante: "Recibiste una transferencia por $70000 de CAROLINA SCARPETTA en tu cuenta **4043, el 09/12/2026 a las 19:52"
  4. Transf. saliente: "Transferiste $100000 desde tu cuenta *4043 a la cuenta *91201652958 el 09/12/2026 a las 13:34"
  5. Retiro:  "Retiraste $100.000,00 en Cajero ... el DD/MM/YYYY a las HH:MM"

Montos admitidos: "31.950,00" (miles con punto + decimales coma), "20000.00" (decimales punto),
"70000" (sin decimales).
"""

import json
import re

# Monto generico: coma-decimal con miles | punto-decimal | entero
_M = r"([\d\.]+,\d{2}|\d+\.\d{2}|\d+)"

# --- Patrones especificos (fecha+hora obligatorias) --------------------------

# 1. Compra / pago con tarjeta
_RE_COMPRA = re.compile(
    rf"(?:Compraste|Pagaste)\s+\${_M}\s+en\s+(.+?)\s+con\s+tu\s+(.+?),\s+el\s+(\d{{2}}/\d{{2}}/\d{{4}})\s+a\s+las\s+(\d{{2}}:\d{{2}})",
    re.IGNORECASE,
)
# 2. Pago por codigo QR (llave)
_RE_QR = re.compile(
    rf"pagaste\s+\${_M}\s+por codigo QR desde tu cuenta \*\d+\s+a la llave\s+(\d+)\s+el\s+(\d{{2}}/\d{{2}}/\d{{4}})\s+a\s+las\s+(\d{{2}}:\d{{2}})",
    re.IGNORECASE,
)
# 3. Transferencia entrante
_RE_TRANSF_IN = re.compile(
    rf"Recibiste una transferencia por \${_M}\s+de\s+(.+?)(?:,\s+el\s+|\s+en tu cuenta\s+\*\*\d+,\s+el\s+)(\d{{2}}/\d{{2}}/\d{{4}})\s+a\s+las\s+(\d{{2}}:\d{{2}})",
    re.IGNORECASE,
)
# 4. Transferencia saliente (a otra cuenta)
_RE_TRANSF_OUT = re.compile(
    rf"Transferiste\s+\${_M}\s+desde tu cuenta \*\d+\s+a la cuenta\s+\*(\d+)\s+el\s+(\d{{2}}/\d{{2}}/\d{{4}})\s+a\s+las\s+(\d{{2}}:\d{{2}})",
    re.IGNORECASE,
)

# --- Patrones de verbo genericos (con o sin fecha) ----------------------------

_VERBOS = [
    (r"(?:Recibiste|Te consignaron|Abonaron)", r"(?:de|por|en)", "ingreso"),
    (r"(?:Transferiste|Consignaste)", r"(?:a|para)", "gasto"),
    (r"(?:Retiraste|Realizaste un retiro)", r"(?:en|de)", "gasto"),
]


def _match_verbo(texto: str, verbo: str, prep: str, tipo: str) -> dict | None:
    m = re.search(
        rf"{verbo}\s+\${_M}\s+{prep}\s+(.+?),\s+el\s+(\d{{2}}/\d{{2}}/\d{{4}})\s+a\s+las\s+(\d{{2}}:\d{{2}})",
        texto, re.IGNORECASE,
    )
    if m:
        return {
            "monto": _monto_a_float(m.group(1)),
            "comercio": m.group(2).strip(),
            "tipo": tipo,
            "fecha": m.group(3).strip(),
            "hora": m.group(4).strip(),
        }
    m = re.search(
        rf"{verbo}\s+\${_M}\s+{prep}\s+(.+?)(?:[,.]|$)",
        texto, re.IGNORECASE,
    )
    if m:
        return {
            "monto": _monto_a_float(m.group(1)),
            "comercio": m.group(2).strip(),
            "tipo": tipo,
        }
    return None


def _monto_a_float(s: str) -> float:
    s = s.strip()
    if "," in s:                      # "31.950,00" / "31950,00" -> miles con punto, decimales coma
        return float(s.replace(".", "").replace(",", "."))
    if "." in s:                      # "20000.00" (decimales punto) o "1.000.000" (miles sin decimales)
        partes = s.split(".")
        if len(partes) == 2 and len(partes[1]) == 2:
            return float(s)
        return float(s.replace(".", ""))
    return float(s)                   # "70000"


def parse_bancolombia_email(texto: str) -> dict | None:
    """Extrae monto, tipo, comercio, cuenta (tarjeta), fecha y hora de una alerta.

    Retorna dict con: monto (float), tipo, comercio, cuenta, fecha, hora
    o None si no reconoce ningun patron.
    """
    if not texto:
        return None

    m = _RE_COMPRA.search(texto)
    if m:
        return {
            "monto": _monto_a_float(m.group(1)),
            "comercio": m.group(2).strip(),
            "cuenta": m.group(3).strip(),
            "fecha": m.group(4).strip(),
            "hora": m.group(5).strip(),
            "tipo": "gasto",
        }

    m = _RE_QR.search(texto)
    if m:
        return {
            "monto": _monto_a_float(m.group(1)),
            "comercio": "QR Bancolombia",
            "cuenta": "",
            "fecha": m.group(3).strip(),
            "hora": m.group(4).strip(),
            "tipo": "gasto",
            "llave": m.group(2).strip(),
        }

    m = _RE_TRANSF_IN.search(texto)
    if m:
        return {
            "monto": _monto_a_float(m.group(1)),
            "comercio": m.group(2).strip(),
            "cuenta": "",
            "fecha": m.group(3).strip(),
            "hora": m.group(4).strip(),
            "tipo": "ingreso",
        }

    m = _RE_TRANSF_OUT.search(texto)
    if m:
        return {
            "monto": _monto_a_float(m.group(1)),
            "comercio": "Transferencia",
            "cuenta": "",
            "fecha": m.group(3).strip(),
            "hora": m.group(4).strip(),
            "tipo": "gasto",
            "cuenta_destino": m.group(2).strip(),
        }

    for verbo, prep, tipo in _VERBOS:
        d = _match_verbo(texto, verbo, prep, tipo)
        if d:
            d.setdefault("cuenta", "Cajero" if tipo == "gasto" and "Retiraste" in verbo else "")
            return d

    # Fallback: "$monto en <comercio>"
    m = re.search(
        rf"\${_M}\s+en\s+([A-Za-z0-9ÁÉÍÓÚÑáéíóúñ\.\*\- ]+?)(?:[,.]|$)",
        texto, re.IGNORECASE,
    )
    if m:
        return {
            "monto": _monto_a_float(m.group(1)),
            "comercio": m.group(2).strip(),
            "cuenta": "",
            "tipo": "gasto",
        }

    # Ultimo recurso: solo monto
    m = re.search(rf"\${_M}", texto)
    if m:
        return {
            "monto": _monto_a_float(m.group(1)),
            "comercio": "",
            "cuenta": "",
            "tipo": "gasto",
        }
    return None


if __name__ == "__main__":
    ejemplos = [
        "¡Listo! Todo salió bien con tus movimientos Bancolombia: Compraste $31.950,00 en SUPERMERCADO MI TIER con tu T.Deb *9732, el 05/12/2026 a las 14:24.",
        "¡Listo! Todo salió bien con tus movimientos Bancolombia: JIMMY RICARDO OPAYOME ALVARADO pagaste $20000.00 por codigo QR desde tu cuenta *4043 a la llave 0087238337 el 09/12/2026 a las 13:02.",
        "¡Listo! Todo salió bien con tus movimientos Bancolombia: Recibiste una transferencia por $70000 de CAROLINA SCARPETTA en tu cuenta **4043, el 09/12/2026 a las 19:52.",
        "¡Listo! Todo salió bien con tus movimientos Bancolombia: Transferiste $100000 desde tu cuenta *4043 a la cuenta *91201652958 el 09/12/2026 a las 13:34.",
        "Recibiste $500.000,00 de PAGO NOMINA, el 10/12/2026 a las 08:00",
    ]
    for t in ejemplos:
        print(json.dumps(parse_bancolombia_email(t), ensure_ascii=False))
