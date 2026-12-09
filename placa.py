"""Placa del motor -> datos nominales y parámetros sugeridos para el variador.

Los números se calculan aquí (no los inventa la IA): polos, velocidad síncrona, deslizamiento, par nominal,
potencia en kW/HP y los valores a cargar en el variador según la marca que el usuario mencione.
"""
import re

NUM = r"\d+(?:[.,]\d+)?"


def _n(x):
    try:
        return float(str(x).replace(",", "."))
    except (TypeError, ValueError):
        return None


def _lista(valor):
    """'230/460' o '220-240/380-415' -> [230, 460] o [220, 380] (se toma el primer número de cada grupo)."""
    grupos = re.split(r"\s*/\s*|\s+y\s+|\s*;\s*", valor)
    salida = []
    for g in grupos:
        m = re.search(NUM, g)
        if m and _n(m.group(0)) is not None:
            salida.append(_n(m.group(0)))
    return salida


# Claves comunes en placas (español, inglés y portugués, como las WEG trilingües)
CLAVES = {
    "voltaje": r"\b(V|VOLTS?|VOLTAJE|TENSI[OÓ]N|TENS[AÃ]O|VOLTAGE|U)\b",
    "corriente": r"\b(A|AMPS?|AMPERES?|AMPERIOS?|CORRIENTE|CORRENTE|CURRENT|FLA|I|IN)\b",
    "frecuencia": r"\b(HZ|FRECUENCIA|FREQ(U[EÊ]NCIA|UENCY)?)\b",
    "rpm": r"\b(RPM|R/MIN|MIN-1|1/MIN|VELOCIDAD|SPEED|ROTA[CÇ][AÃ]O)\b",
    "hp": r"\b(HP|CV)\b",
    "kw": r"\b(KW)\b",
    "fs": r"(S\.?\s?F\.?|SER\.?\s?F(ACT(OR)?)?\.?|F\.?\s?S\.?|SERVICE\s+FACTOR|FACTOR\s+DE\s+SERVICIO)",
    "fp": r"(P\.?\s?F\.?|COS\s*(Φ|φ|ϕ|PHI|FI)|FACTOR\s+DE\s+POTENCIA|POWER\s+FACTOR|F\.?\s?P\.?)",
    "eficiencia": r"\b(EFF?\.?|EFICIENCIA|EFFICIENCY|REND(IMIENTO)?\.?|NOM\.?\s*EFF)\b",
    "aislamiento": r"\b(INS(UL)?\.?\s*CL(ASS)?|CLASS|CLASE|ISOL)\b",
}


def leer(texto):
    """Saca los datos nominales del texto leído de la placa (líneas 'DATO: valor' o texto corrido)."""
    d = {}
    lineas = [l.strip() for l in (texto or "").splitlines() if l.strip()]
    for l in lineas:
        if ":" not in l:
            continue
        clave, valor = l.split(":", 1)
        clave_u = clave.upper()
        for k, patron in CLAVES.items():
            if k in d or not re.search(patron, clave_u):
                continue
            if k in ("voltaje", "corriente"):
                nums = _lista(valor)
                if nums:
                    d[k] = nums
            elif k == "aislamiento":
                m = re.search(r"\b([ABFHE])\b", valor.upper())
                if m:
                    d[k] = m.group(1)
            else:
                m = re.search(NUM, valor)
                if m:
                    d[k] = _n(m.group(0))
            break
    plano = " ".join(lineas)
    # Respaldo: valores con su unidad pegada en el texto corrido
    if "voltaje" not in d:
        m = re.search(rf"({NUM}(?:\s*[-/]\s*{NUM})*)\s*V\b", plano)
        if m:
            d["voltaje"] = _lista(m.group(1))
    if "corriente" not in d:
        m = re.search(rf"({NUM}(?:\s*/\s*{NUM})*)\s*A\b", plano)
        if m:
            d["corriente"] = _lista(m.group(1))
    respaldos = {"frecuencia": rf"({NUM})\s*Hz\b", "rpm": rf"({NUM})\s*(?:rpm|r/min|min-1|1/min|/min)\b",
                 "hp": rf"({NUM})\s*(?:HP|CV)\b", "kw": rf"({NUM})\s*kW\b"}
    for k, p in respaldos.items():
        if k not in d:
            m = re.search(p, plano, re.I)
            if m:
                d[k] = _n(m.group(1))
    # Filtros de cordura (evita tomar un número de serie como voltaje, etc.)
    if d.get("frecuencia") not in (50, 60):
        d.pop("frecuencia", None)
    if d.get("rpm") and not 300 <= d["rpm"] <= 3700:
        d.pop("rpm", None)
    if d.get("fs") and not 1.0 <= d["fs"] <= 1.5:
        d.pop("fs", None)
    if d.get("fp") and not 0.3 <= d["fp"] <= 1.0:
        d.pop("fp", None)
    if d.get("eficiencia") and d["eficiencia"] < 1:
        d["eficiencia"] *= 100
    d["voltaje"] = [v for v in d.get("voltaje", []) if 100 <= v <= 1000]
    d["corriente"] = [a for a in d.get("corriente", []) if 0.1 <= a <= 2000]
    return d


def calcular(d):
    """Valores derivados a partir de la placa. Devuelve dict con lo que se pudo calcular."""
    c = {}
    f = d.get("frecuencia")
    if not f and d.get("rpm"):
        # Sin frecuencia en la placa: se deduce de la velocidad (1750 → 60 Hz, 1450 → 50 Hz)
        f = 60 if any(abs(d["rpm"] - s) / s < 0.08 for s in (3600, 1800, 1200, 900)) else 50
        c["frecuencia_supuesta"] = True
    c["f"] = f
    if f and d.get("rpm"):
        polos = max(2, 2 * round(60 * f / d["rpm"]))
        ns = 120 * f / polos
        c.update(polos=polos, ns=ns, desliz=round((ns - d["rpm"]) / ns * 100, 1))
    kw = d.get("kw") or (round(d["hp"] * 0.746, 2) if d.get("hp") else None)
    hp = d.get("hp") or (round(d["kw"] / 0.746, 1) if d.get("kw") else None)
    c.update(kw=kw, hp=hp)
    if kw and d.get("rpm"):
        c["par"] = round(9550 * kw / d["rpm"], 1)
    v, a = d.get("voltaje", []), d.get("corriente", [])
    if v and a and len(v) == len(a):
        c["pares"] = list(zip(v, a))
    elif v and a:
        c["pares"] = [(v[0], a[0])]
    if kw:
        c["rampa"] = 5 if kw <= 7.5 else 10 if kw <= 37 else 20
    return c


def _f(x, dec=1):
    if x is None:
        return "—"
    if not isinstance(x, float):
        return str(x)
    s = f"{x:.{dec}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


# Códigos de parámetro de los datos del motor en los variadores más comunes
MARCAS = [
    ("Schneider Altivar (ATV320/ATV600)", r"altivar|atv\s?\d+|schneider", {
        "f": "bFr / FrS", "v": "UnS", "a": "nCr", "rpm": "nSP", "kw": "nPr", "fp": "COS", "termica": "ItH",
        "fmax": "tFr / HSP", "acc": "ACC", "dec": "dEC"}),
    ("Yaskawa (GA500/GA700/A1000/V1000)", r"yaskawa|ga500|ga700|a1000|v1000|j1000", {
        "f": "E1-04 / E1-06", "v": "E1-05", "a": "E2-01", "desliz": "E2-02", "kw": "E2-11", "polos": "E2-04",
        "termica": "L1-01 = 1 (protección del motor)", "fmax": "E1-04", "acc": "C1-01", "dec": "C1-02"}),
    ("Siemens (SINAMICS G120/V20)", r"siemens|sinamics|g120|\bv20\b|micromaster", {
        "f": "p0310", "v": "p0304", "a": "p0305", "rpm": "p0311", "kw": "p0307", "fp": "p0308",
        "fmax": "p1082 (velocidad máx.)", "acc": "p1120", "dec": "p1121"}),
    ("ABB (ACS580/ACS355)", r"\babb\b|acs\s?\d+", {
        "f": "99.08", "v": "99.07", "a": "99.06", "rpm": "99.09", "kw": "99.10", "fp": "99.11",
        "fmax": "30.14 (frecuencia máx.)", "acc": "23.12", "dec": "23.13"}),
    ("Danfoss VLT (FC102/FC302)", r"danfoss|\bvlt\b|fc\s?\d{3}", {
        "f": "1-23", "v": "1-22", "a": "1-24", "rpm": "1-25", "kw": "1-20", "polos": "1-39",
        "fmax": "4-14 (límite alto Hz)", "acc": "3-41", "dec": "3-42"}),
    ("WEG (CFW500/CFW11)", r"cfw\s?\d+", {
        "f": "P0403", "v": "P0400", "a": "P0401", "rpm": "P0402", "kw": "P0404", "fp": "P0407",
        "fmax": "P0134 (velocidad máx.)", "acc": "P0100", "dec": "P0101"}),
]


def marca_variador(texto):
    for nombre, patron, cods in MARCAS:
        if re.search(patron, texto or "", re.I):
            return nombre, cods
    return None, {}


def bloque(texto_placa, texto_usuario=""):
    """Markdown con los cálculos y los parámetros sugeridos. '' si la placa no trae lo mínimo (corriente o velocidad)."""
    d = leer(texto_placa)
    if not d.get("corriente") and not d.get("rpm"):
        return ""
    c = calcular(d)
    marca, cods = marca_variador(texto_usuario)
    cod = lambda k: f"`{cods[k]}`" if k in cods else "—"
    filas_calc = []
    if c.get("polos"):
        filas_calc.append(f"| Número de polos | **{c['polos']}** | 120 × {_f(c['f'])} Hz ÷ {_f(d['rpm'])} rpm ≈ {120 * c['f'] / d['rpm']:.2f} → se redondea al par más cercano |")
        filas_calc.append(f"| Velocidad síncrona | **{_f(c['ns'], 0)} rpm** | 120 × {_f(c['f'])} Hz ÷ {c['polos']} polos |")
        filas_calc.append(f"| Deslizamiento nominal | **{_f(c['desliz'])} %** | ({_f(c['ns'], 0)} − {_f(d['rpm'])}) ÷ {_f(c['ns'], 0)} × 100 |")
    if c.get("kw"):
        filas_calc.append(f"| Potencia | **{_f(c['kw'], 2)} kW = {_f(c['hp'])} HP** | 1 HP = 0.746 kW |")
    if c.get("par"):
        filas_calc.append(f"| Par nominal | **{_f(c['par'])} N·m** | 9550 × {_f(c['kw'], 2)} kW ÷ {_f(d['rpm'])} rpm |")
    if not filas_calc:
        return ""
    out = ["\n\n---\n**Cálculos a partir de la placa** *(hechos por la app, no por la IA)*",
           "| Dato | Resultado | Cómo se obtiene |", "|---|---|---|", *filas_calc]
    if c.get("frecuencia_supuesta"):
        out.append(f"\n*La placa no muestra la frecuencia; se supuso {_f(c['f'])} Hz por la velocidad. Verifícalo.*")

    # Parámetros del variador
    pares = c.get("pares") or []
    if len(pares) > 1:
        conexiones = " · ".join(f"{_f(v, 0)} V → {_f(a)} A" for v, a in pares)
        v_txt, a_txt = f"La tensión de tu red ({conexiones})", "La corriente que va con esa tensión"
    elif pares:
        v_txt, a_txt = f"{_f(pares[0][0], 0)} V", f"{_f(pares[0][1])} A"
    else:
        v_txt = f"{_f(d['voltaje'][0], 0)} V" if d.get("voltaje") else "Según la placa"
        a_txt = f"{_f(d['corriente'][0])} A" if d.get("corriente") else "Según la placa"
    a_nom = (pares[0][1] if len(pares) == 1 else None) or (d["corriente"][0] if len(d.get("corriente", [])) == 1 else None)
    termica = f"{_f(a_nom)} A (= corriente nominal)" if a_nom else "La corriente nominal de tu conexión"
    if d.get("fs") and d["fs"] > 1:
        termica += f"; nunca más de In × FS {_f(d['fs'], 2)}"
    filas = [
        ("Frecuencia nominal del motor", f"{_f(c['f'])} Hz" if c.get("f") else "Según la placa", cod("f")),
        ("Tensión nominal del motor", v_txt, cod("v")),
        ("Corriente nominal del motor", a_txt, cod("a")),
        ("Velocidad nominal", f"{_f(d['rpm'])} rpm" if d.get("rpm") else "Según la placa", cod("rpm")),
        ("Potencia nominal", f"{_f(c['kw'], 2)} kW" if c.get("kw") else "Según la placa", cod("kw")),
    ]
    if "desliz" in cods and c.get("polos"):
        filas.append(("Deslizamiento nominal", f"{_f(c['f'] * c['desliz'] / 100, 2)} Hz ({_f(c['desliz'])} % de {_f(c['f'])} Hz)", cod("desliz")))
    if "polos" in cods and c.get("polos"):
        filas.append(("Número de polos", str(c["polos"]), cod("polos")))
    if d.get("fp") and "fp" in cods:
        filas.append(("Factor de potencia (cos φ)", _f(d["fp"], 2), cod("fp")))
    filas += [
        ("Protección térmica del motor", termica, cod("termica") if "termica" in cods else "—"),
        ("Frecuencia máxima", f"{_f(c['f'])} Hz (súbela solo si el motor y la carga lo permiten)" if c.get("f") else "La nominal", cod("fmax")),
        ("Rampa de aceleración", f"{c['rampa']} s (punto de partida; súbela si dispara por sobrecorriente)" if c.get("rampa") else "5–10 s", cod("acc")),
        ("Rampa de desaceleración", f"{c['rampa']} s (súbela si dispara por sobretensión del bus)" if c.get("rampa") else "5–10 s", cod("dec")),
    ]
    titulo = f"**Parámetros sugeridos para el variador {marca}**" if marca else "**Parámetros sugeridos para el variador**"
    out += ["", titulo, "| Parámetro | Valor a cargar | Código |", "|---|---|---|"]
    out += [f"| {a} | {b} | {k} |" for a, b, k in filas]
    if not marca:
        out.append("\n*Dime la marca y modelo del variador (por ejemplo ATV320, GA500, G120, ACS580, FC302 o CFW500) y te doy el código de cada parámetro.*")
    out.append("\n*Después de cargar los datos del motor, haz el **autoajuste** (autotuning) del variador con el motor frío. "
               "Compara siempre estos valores con la placa y con el manual del variador.*")
    return "\n".join(out)
