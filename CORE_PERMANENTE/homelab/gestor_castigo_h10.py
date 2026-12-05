#!/usr/bin/env python3
"""
CLI para que Hermes Agent controle el Modo Castigo de la H10 vía Tailscale.
Soporta castigos temporales con minutos (ej: castigo samu on 30 o castigo samu 30).
"""
import sys
import json
import urllib.request
import urllib.error

H10_URL = 'http://100.75.71.10:8085'

def get_status():
    try:
        with urllib.request.urlopen(f'{H10_URL}/status', timeout=5) as res:
            data = json.loads(res.read().decode())
            samu_castigado = data.get('samuel', False)
            santi_castigado = data.get('santiago', False)
            switch_castigado = data.get('switch', False)

            if samu_castigado and santi_castigado and switch_castigado:
                resumen = "BLOQUEADO TOTALMENTE (Modo Castigo Activo para todos - Solo WhatsApp)"
            elif not samu_castigado and not santi_castigado and not switch_castigado:
                resumen = "INTERNET ABIERTO PARA TODOS (Sin restricciones)"
            else:
                partes = []
                if samu_castigado: partes.append("Samu BLOQUEADO")
                else: partes.append("Samu ABIERTO")
                if santi_castigado: partes.append("Santi BLOQUEADO")
                else: partes.append("Santi ABIERTO")
                if switch_castigado: partes.append("Switch BLOQUEADO")
                else: partes.append("Switch ABIERTO")
                resumen = "BLOQUEO PARCIAL (" + ", ".join(partes) + ")"

            data['estado_internet_interpretado'] = resumen
            print(json.dumps(data, indent=2, ensure_ascii=False))
    except Exception as e:
        print(f'Error conectando con la H10: {e}')
        sys.exit(1)

def set_castigo(target, action, minutes=None):
    try:
        url = f'{H10_URL}/castigo?target={target}&action={action}'
        if minutes:
            url += f'&minutes={minutes}'
        with urllib.request.urlopen(url, timeout=5) as res:
            data = json.loads(res.read().decode())
            print(json.dumps(data, indent=2))
    except Exception as e:
        print(f'Error ejecutando castigo en la H10: {e}')
        sys.exit(1)

def main():
    if len(sys.argv) < 2:
        print('Uso: castigo [status | <samu|santi|switch|todos> <on|off> [minutos] | <samu|santi|switch|todos> <minutos>]')
        sys.exit(1)

    cmd = sys.argv[1].lower()
    if cmd == 'status':
        get_status()
        return

    if len(sys.argv) == 3 and sys.argv[2].isdigit():
        set_castigo(cmd, 'on', sys.argv[2])
        return

    if len(sys.argv) < 3:
        print('Falta la accion: on u off')
        sys.exit(1)

    action = sys.argv[2].lower()
    minutes = None
    if len(sys.argv) >= 4 and sys.argv[3].isdigit():
        minutes = sys.argv[3]

    set_castigo(cmd, action, minutes)

if __name__ == '__main__':
    main()
