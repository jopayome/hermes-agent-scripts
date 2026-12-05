import sys, os, subprocess
from pypdf import PdfReader

# Script para extraer texto de un PDF y opcionalmente sintetizar audio
def extraer_y_resumir_pdf(pdf_path, max_paginas=5):
    if not os.path.exists(pdf_path):
        return f"Error: El archivo {pdf_path} no existe."
    
    reader = PdfReader(pdf_path)
    texto = ""
    total = len(reader.pages)
    limite = min(total, max_paginas)
    
    for i in range(limite):
        p = reader.pages[i].extract_text() or ""
        texto += f"\n--- Página {i+1} ---\n" + p
        
    return texto

if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(extraer_y_resumir_pdf(sys.argv[1]))
