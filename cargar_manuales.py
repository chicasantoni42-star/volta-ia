"""Carga manuales PDF a la base de conocimiento.

Sin argumentos carga todos los PDF de manuales/ (los de manuales/variadores quedan como 'variador',
los de manuales/motores como 'motor'). La página web usa la forma con argumentos para un solo archivo.
Uso:  python cargar_manuales.py
      python cargar_manuales.py --archivo "manuales/motores/Manual.pdf" --equipo motor
"""
import argparse
import pathlib
import sys

import kb

RAIZ = pathlib.Path(__file__).parent / "manuales"
EQUIPOS = {"variadores": "variador", "variador": "variador", "motores": "motor", "motor": "motor"}


def cargar(pdf, equipo):
    print(f"- {pdf.name} ({equipo}) ... ", end="", flush=True)
    n = kb.cargar_pdf(pdf, equipo)
    print(f"{n} fragmentos nuevos" if n else "ya estaba cargado", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archivo")
    ap.add_argument("--equipo", choices=["variador", "motor", "general"])
    a = ap.parse_args()
    kb.iniciar()
    if a.archivo:
        cargar(pathlib.Path(a.archivo), a.equipo or "general")
        return
    pdfs = sorted(RAIZ.rglob("*.pdf"))
    if not pdfs:
        print(f"No hay PDF en {RAIZ}. Pon los manuales en manuales\\variadores y manuales\\motores.")
        sys.exit(1)
    for pdf in pdfs:
        try:
            cargar(pdf, EQUIPOS.get(pdf.parent.name.lower(), "general"))
        except Exception as e:
            print(f"ERROR: {e}")
    print(f"\nListo. Base: {kb.resumen()['fragmentos']} fragmentos.")


if __name__ == "__main__":
    main()
