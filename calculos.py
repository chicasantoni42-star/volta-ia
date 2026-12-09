"""Calculadoras eléctricas para motores (criterios NEC / NOM-001-SEDE, que usa las mismas tablas).

Todo se calcula aquí con tablas y fórmulas (no lo inventa la IA):
- Corriente a plena carga: tabla NEC 430.250 (trifásico) y 430.248 (monofásico); si no está en tabla, fórmula.
- Conductor del circuito: 125 % de la corriente (NEC 430.22), cobre THHN/THWN-2 a 75 °C (tabla 310.16).
- Protección contra cortocircuito: interruptor de tiempo inverso hasta 250 %, fusible de doble elemento hasta 175 % (430.52).
- Relé térmico (sobrecarga): 125 % si FS ≥ 1.15, si no 115 % (430.32).
- Caída de tensión con la resistencia del cobre (NEC cap. 9, tabla 8).
"""
import math
import re

# Corriente a plena carga, motores de inducción trifásicos (NEC 430.250)
TABLA_3F = {
    208: {0.5: 2.4, 0.75: 3.5, 1: 4.6, 1.5: 6.6, 2: 7.5, 3: 10.6, 5: 16.7, 7.5: 24.2, 10: 30.8, 15: 46.2, 20: 59.4, 25: 74.8,
          30: 88, 40: 114, 50: 143, 60: 169, 75: 211, 100: 273, 125: 343, 150: 396, 200: 528},
    230: {0.5: 2.2, 0.75: 3.2, 1: 4.2, 1.5: 6.0, 2: 6.8, 3: 9.6, 5: 15.2, 7.5: 22, 10: 28, 15: 42, 20: 54, 25: 68,
          30: 80, 40: 104, 50: 130, 60: 154, 75: 192, 100: 248, 125: 312, 150: 360, 200: 480},
    460: {0.5: 1.1, 0.75: 1.6, 1: 2.1, 1.5: 3.0, 2: 3.4, 3: 4.8, 5: 7.6, 7.5: 11, 10: 14, 15: 21, 20: 27, 25: 34,
          30: 40, 40: 52, 50: 65, 60: 77, 75: 96, 100: 124, 125: 156, 150: 180, 200: 240},
    575: {0.5: 0.9, 0.75: 1.3, 1: 1.7, 1.5: 2.4, 2: 2.7, 3: 3.9, 5: 6.1, 7.5: 9, 10: 11, 15: 17, 20: 22, 25: 27,
          30: 32, 40: 41, 50: 52, 60: 62, 75: 77, 100: 99, 125: 125, 150: 144, 200: 192},
}
# Monofásicos (NEC 430.248)
TABLA_1F = {
    115: {0.17: 4.4, 0.25: 5.8, 0.33: 7.2, 0.5: 9.8, 0.75: 13.8, 1: 16, 1.5: 20, 2: 24, 3: 34, 5: 56, 7.5: 80, 10: 100},
    230: {0.17: 2.2, 0.25: 2.9, 0.33: 3.6, 0.5: 4.9, 0.75: 6.9, 1: 8, 1.5: 10, 2: 12, 3: 17, 5: 28, 7.5: 40, 10: 50},
}
# Equivalencias de tensión de red → columna de la tabla
COLUMNA_3F = {200: 208, 208: 208, 220: 230, 230: 230, 240: 230, 380: 460, 400: 460, 415: 460, 440: 460, 460: 460, 480: 460,
              550: 575, 575: 575, 600: 575}
COLUMNA_1F = {110: 115, 115: 115, 120: 115, 127: 115, 208: 230, 220: 230, 230: 230, 240: 230}

# Cobre THHN/THWN-2, columna de 75 °C (NEC 310.16): calibre → (amperes, ohm/km en c.c. a 75 °C, mm² aprox.)
CONDUCTORES = [
    ("14 AWG", 20, 10.1, 2.08), ("12 AWG", 25, 6.33, 3.31), ("10 AWG", 35, 3.97, 5.26), ("8 AWG", 50, 2.51, 8.37),
    ("6 AWG", 65, 1.61, 13.3), ("4 AWG", 85, 1.01, 21.2), ("3 AWG", 100, 0.804, 26.7), ("2 AWG", 115, 0.636, 33.6),
    ("1 AWG", 130, 0.505, 42.4), ("1/0 AWG", 150, 0.400, 53.5), ("2/0 AWG", 175, 0.317, 67.4), ("3/0 AWG", 200, 0.251, 85.0),
    ("4/0 AWG", 230, 0.199, 107), ("250 kcmil", 255, 0.169, 127), ("300 kcmil", 285, 0.141, 152), ("350 kcmil", 310, 0.120, 177),
    ("400 kcmil", 335, 0.105, 203), ("500 kcmil", 380, 0.0846, 253),
]
# Tamaños comerciales de interruptores y fusibles (NEC 240.6)
COMERCIALES = [15, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 90, 100, 110, 125, 150, 175, 200, 225, 250, 300, 350, 400, 450,
               500, 600, 700, 800, 1000, 1200]
# Tamaños comerciales de variadores (kW)
VARIADORES_KW = [0.37, 0.55, 0.75, 1.1, 1.5, 2.2, 3, 4, 5.5, 7.5, 11, 15, 18.5, 22, 30, 37, 45, 55, 75, 90, 110, 132, 160, 200]


def _hp(potencia, unidad):
    return potencia if unidad == "hp" else potencia / 0.746


def _tabla(fases, v):
    if fases == 3:
        col = COLUMNA_3F.get(int(v))
        return col, TABLA_3F.get(col)
    col = COLUMNA_1F.get(int(v))
    return col, TABLA_1F.get(col)


def _comercial_max(valor):
    """El mayor tamaño comercial que no pasa del valor; si ninguno corresponde, NEC permite el siguiente (430.52 excepción 1)."""
    abajo = [s for s in COMERCIALES if s <= valor]
    arriba = [s for s in COMERCIALES if s >= valor]
    return (abajo[-1] if abajo else COMERCIALES[0]), (arriba[0] if arriba else COMERCIALES[-1])


def calcular(potencia, unidad="hp", voltaje=460, fases=3, longitud=30, caida_max=3.0, fs=1.15, fp=None, eficiencia=None):
    """Devuelve un dict con todos los resultados y los pasos explicados."""
    potencia, voltaje, longitud, caida_max, fs = float(potencia), float(voltaje), float(longitud or 0), float(caida_max or 3), float(fs or 1.0)
    if potencia <= 0 or voltaje <= 0:
        raise ValueError("La potencia y la tensión tienen que ser mayores que cero.")
    hp = _hp(potencia, unidad)
    kw = hp * 0.746
    col, tabla = _tabla(fases, voltaje)
    pasos = []
    fuente = ""
    if tabla and round(hp, 2) in tabla:
        i_plena = tabla[round(hp, 2)]
        fuente = f"Tabla NEC {'430.250' if fases == 3 else '430.248'} ({col} V, {_n(hp)} HP)"
    else:
        # Fórmula con valores típicos de eficiencia y factor de potencia según el tamaño
        ef = (eficiencia or (0.80 if kw < 1 else 0.86 if kw < 7.5 else 0.91 if kw < 37 else 0.94)) / (100 if (eficiencia or 0) > 1 else 1)
        pf = fp or (0.75 if kw < 1 else 0.82 if kw < 7.5 else 0.85 if kw < 37 else 0.88)
        raiz = math.sqrt(3) if fases == 3 else 1
        i_plena = kw * 1000 / (raiz * voltaje * ef * pf)
        fuente = (f"Fórmula: I = P ÷ ({'√3 × ' if fases == 3 else ''}V × η × FP) = {_n(kw * 1000, 0)} W ÷ "
                  f"({'1.732 × ' if fases == 3 else ''}{_n(voltaje, 0)} × {_n(ef, 2)} × {_n(pf, 2)})")
    pasos.append(("Corriente a plena carga", f"{_n(i_plena)} A", fuente))

    # Conductor: 125 % y caída de tensión
    i_cond = i_plena * 1.25
    idx = next((k for k, c in enumerate(CONDUCTORES) if c[1] >= i_cond), len(CONDUCTORES) - 1)
    por_ampacidad = CONDUCTORES[idx][0]
    k_caida = math.sqrt(3) if fases == 3 else 2
    caida_pct = None
    while True:
        nombre, amp, ohm_km, mm2 = CONDUCTORES[idx]
        caida_v = k_caida * i_plena * ohm_km * longitud / 1000 if longitud else 0
        caida_pct = caida_v / voltaje * 100
        if caida_pct <= caida_max or idx == len(CONDUCTORES) - 1:
            break
        idx += 1
    pasos.append(("Corriente para el conductor", f"{_n(i_cond)} A", f"125 % × {_n(i_plena)} A (NEC 430.22)"))
    texto_cond = f"{nombre} cobre THHN/THWN-2 (≈ {_n(mm2)} mm², {amp} A a 75 °C)"
    razon = f"Por ampacidad basta {por_ampacidad}" + (f"; se subió a {nombre} para que la caída de tensión no pase de {_n(caida_max)} %" if nombre != por_ampacidad else "")
    pasos.append(("Calibre del conductor", texto_cond, razon + " (tabla 310.16)"))
    if longitud:
        pasos.append(("Caída de tensión", f"{_n(caida_v)} V = {_n(caida_pct, 2)} %",
                      f"{'√3' if fases == 3 else '2'} × {_n(i_plena)} A × {ohm_km} Ω/km × {_n(longitud, 0)} m ÷ 1000"))

    # Protecciones
    br_max = i_plena * 2.5
    br, br_sig = _comercial_max(br_max)
    fu_max = i_plena * 1.75
    fu, fu_sig = _comercial_max(fu_max)
    br_txt = f"{br} A" if br >= i_plena * 1.25 else f"{br_sig} A"
    fu_txt = f"{fu} A" if fu >= i_plena * 1.25 else f"{fu_sig} A"
    pasos.append(("Interruptor termomagnético (máximo)", br_txt, f"Hasta 250 % × {_n(i_plena)} A = {_n(br_max)} A → tamaño comercial (NEC 430.52)"))
    pasos.append(("Fusible de doble elemento (máximo)", fu_txt, f"Hasta 175 % × {_n(i_plena)} A = {_n(fu_max)} A → tamaño comercial"))
    factor = 1.25 if fs >= 1.15 else 1.15
    pasos.append(("Relé térmico (sobrecarga)", f"{_n(i_plena * factor)} A máximo",
                  f"{int(factor * 100)} % × corriente de placa (FS {_n(fs, 2)}, NEC 430.32). Ajústalo a la corriente de placa real"))

    # Variador
    kw_var = next((k for k in VARIADORES_KW if k >= kw * 0.97), VARIADORES_KW[-1])   # 15 HP = 11.2 kW usa un variador de 11 kW (15 HP)
    pasos.append(("Variador sugerido", f"{_n(kw_var, 2)} kW ({_n(kw_var / 0.746)} HP), corriente de salida ≥ {_n(i_plena)} A",
                  "Servicio normal; para cargas pesadas (bandas cargadas, trituradoras, compresores) sube un tamaño"))

    return {"hp": round(hp, 2), "kw": round(kw, 2), "voltaje": voltaje, "fases": fases, "longitud": longitud,
            "corriente": round(i_plena, 2), "conductor": nombre, "caida_pct": round(caida_pct, 2) if longitud else None,
            "interruptor": br_txt, "fusible": fu_txt, "termico": round(i_plena * factor, 2), "variador_kw": kw_var,
            "pasos": [{"dato": a, "resultado": b, "como": c} for a, b, c in pasos]}


def _n(x, dec=1):
    s = f"{x:.{dec}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


# ---------- Desde el chat: "motor de 15 HP a 460 V, 40 m" ----------
PIDE_CALCULO = re.compile(r"calibre|cable|conductor|breaker|interruptor|termomagn|fusible|t[eé]rmico|protecci[oó]n|"
                          r"corriente nominal|plena carga|ca[ií]da de tensi[oó]n|qu[eé] variador|tama[nñ]o del variador|"
                          r"wire size|cable size|overload", re.I)


def desde_texto(texto):
    """Si el mensaje pide un cálculo y trae potencia y tensión, devuelve el bloque Markdown; si no, ''."""
    if not PIDE_CALCULO.search(texto or ""):
        return ""
    t = texto.replace(",", ".")
    m_hp = re.search(r"(\d+(?:\.\d+)?)\s*(hp|cv|caballos)\b", t, re.I)
    m_kw = re.search(r"(\d+(?:\.\d+)?)\s*kw\b", t, re.I)
    m_v = re.search(r"(\d{3})\s*(v|volts?|voltios)\b", t, re.I)
    if not (m_hp or m_kw) or not m_v:
        return ""
    m_l = re.search(r"(\d+(?:\.\d+)?)\s*(m|metros|mts)\b", t, re.I)
    fases = 1 if re.search(r"monof[aá]sic|single.?phase|1\s*fase", t, re.I) else 3
    try:
        r = calcular(float(m_hp.group(1)) if m_hp else float(m_kw.group(1)), "hp" if m_hp else "kw", float(m_v.group(1)), fases,
                     float(m_l.group(1)) if m_l else 30)
    except (ValueError, KeyError):
        return ""
    filas = "\n".join(f"| {p['dato']} | **{p['resultado']}** | {p['como']} |" for p in r["pasos"])
    largo = "" if m_l else " Supuse 30 m de cable; dime la distancia real para recalcular la caída de tensión."
    return (f"\n\n---\n**Cálculo del circuito del motor** *(hecho por la app con tablas NEC)* — {_n(r['hp'])} HP · {_n(r['voltaje'], 0)} V · "
            f"{'trifásico' if fases == 3 else 'monofásico'}\n| Dato | Resultado | Cómo se obtiene |\n|---|---|---|\n{filas}\n\n"
            f"*Verifica con la placa del motor, el manual del variador y la norma local (NOM-001-SEDE / NEC).{largo}*")
