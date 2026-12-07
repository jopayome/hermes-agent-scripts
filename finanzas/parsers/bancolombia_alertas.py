
import re
import sys
import json
from datetime import datetime

def parse_bancolombia_email(snippet):
    # Regex para: "Compraste $31.950,00 en SUPERMERCADO MI TIER con tu T.Deb *9732, el 05/12/2026 a las 14:24"
    match = re.search(r'Compraste\s+\$([\d\.]+,\d{2})\s+en\s+(.*?)\s+con\s+tu\s+(.*?),\s+el\s+(\d{2}/\d{2}/\d{4})\s+a\s+las\s+(\d{2}:\d{2})', snippet)
    if match:
        monto_str = match.group(1).replace('.', '').replace(',', '.')
        return {
            "monto": float(monto_str),
            "comercio": match.group(2).strip(),
            "cuenta": match.group(3).strip(),
            "fecha": match.group(4).strip(),
            "hora": match.group(5).strip(),
            "tipo": "gasto"
        }
    return None

# Ejemplo de uso
if __name__ == "__main__":
    # Test rápido con uno de los snippets encontrados
    test_snippet = "¡Listo! Todo salió bien con tus movimientos Bancolombia: Compraste $31.950,00 en SUPERMERCADO MI TIER con tu T.Deb *9732, el 05/12/2026 a las 14:24."
    print(json.dumps(parse_bancolombia_email(test_snippet)))
