"""Búsqueda en internet: varias consultas en DuckDuckGo, lectura de páginas y PDF de cualquier sitio, e imágenes del equipo.
Lo que se lee se guarda en la base para responder más rápido la próxima vez."""
import concurrent.futures as cf
import io
import os
import re
import time
import urllib.parse
import urllib.robotparser

import requests

import kb

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36 VoltaIA/2.0"
# Solo se saltan sitios cuyo contenido no se puede leer como texto (videos y redes sociales)
SIN_TEXTO = ("youtube.", "youtu.be", "tiktok.", "instagram.", "facebook.", "pinterest.", "twitter.com", "x.com/")
_robots, _cache, _cache_img = {}, {}, {}

MARCAS = r"(schneider|altivar|atv\s?\d+\w*|abb|acs\s?\d+\w*|allen[- ]bradley|powerflex\s?\d*\w*|rockwell|danfoss|vlt|fc\s?\d{3}|siemens|" \
         r"sinamics|g120\w*|v20|micromaster|yaskawa|ga500|ga700|a1000|v1000|weg|cfw\s?\d+\w*|baldor|reliance|simotics|delta|vfd\s?\w*|" \
         r"mitsubishi|fr-\w+|toshiba|fuji|omron|lenze|sew|nidec|hitachi|invertek|eaton|ls\s?electric|lsis|kollmorgen|teco|marathon|" \
         r"leeson|wegmotor|regal|nema|iec)"
PALABRAS_EQUIPO = r"(variador|vfd|drive|inversor|convertidor|motor|servomotor|arrancador)"

# Errores de dedo comunes al escribir rápido en planta
ERRATAS = [
    (r"\b(v|b)a?r[ei]a?dor(a|es)?\b", "variador"), (r"\bvariadora\b", "variador"),
    (r"\babbs\b", "ABB"), (r"\ba\.?b\.?b\.?\b", "ABB"),
    (r"\b(yas+ha+wa|yaskaua|yazkawa|yaskwa|yascawa)\b", "Yaskawa"), (r"\bsn[ae]i?der\b|\bschnaider\b|\bschneyder\b", "Schneider"),
    (r"\bsimens\b|\bsiemes\b", "Siemens"), (r"\bdanfos\b", "Danfoss"), (r"\bguek?\b|\bweng\b", "WEG"),
    (r"\balivar\b|\baltivard?\b", "Altivar"), (r"\bmoto(r?es)?\b(?!\s*(rola|cicleta))", "motor"), (r"\bmaraton\b", "Marathon"),
    (r"\bbaldoor\b|\bvaldor\b", "Baldor"),
]


def normalizar(texto):
    for patron, bueno in ERRATAS:
        texto = re.sub(patron, bueno, texto or "", flags=re.I)
    return texto


def _permitido(url):
    p = urllib.parse.urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=4)
            rp.parse(r.text.splitlines() if r.ok else [])
        except requests.RequestException:
            rp.parse([])
        _robots[base] = rp
    return _robots[base].can_fetch(UA, url)


def _texto_html(html):
    from bs4 import BeautifulSoup

    sopa = BeautifulSoup(html, "html.parser")
    for t in sopa(["script", "style", "nav", "header", "footer", "aside", "form", "noscript", "iframe", "svg"]):
        t.decompose()
    titulo = sopa.title.get_text(strip=True) if sopa.title else ""
    lineas, vistas = [], set()
    for linea in sopa.get_text("\n").splitlines():
        l = " ".join(linea.split())
        if len(l) >= 25 and l not in vistas:
            vistas.add(l)
            lineas.append(l)
    return titulo, "\n".join(lineas)


_LOCK_PDF = __import__("threading").Lock()


def _texto_pdf(datos, max_paginas=40):
    """Texto de un PDF de internet con pypdfium2 (mucho más liviano que pdfplumber: el servidor gratis tiene 512 MB).
    Se lee un PDF a la vez y página por página, liberando cada una."""
    import gc

    import pypdfium2 as pdfium

    partes = []
    with _LOCK_PDF:
        pdf = pdfium.PdfDocument(datos)
        try:
            for i in range(min(len(pdf), max_paginas)):
                pagina = pdf[i]
                try:
                    tp = pagina.get_textpage()
                    partes.append(tp.get_text_range() or "")
                    tp.close()
                except Exception:
                    pass
                finally:
                    pagina.close()
        finally:
            pdf.close()
        gc.collect()
    texto = "\n".join(partes)
    lineas = [" ".join(l.split()) for l in texto.splitlines()]
    return "\n".join(l for l in lineas if len(l) >= 15)


def _lo_relevante(texto, consulta, n=1600):
    """Se queda con los párrafos que más se parecen a la consulta."""
    raices, codigos = kb.terminos(consulta)
    claves = raices + [c.lower() for c in codigos]
    parrafos = [p for p in texto.split("\n") if len(p) > 30]
    puntuados = sorted(parrafos, key=lambda p: -sum(kb.normalizar(p).count(c) for c in claves))
    elegidos, total = [], 0
    for p in puntuados[:14]:
        if total + len(p) > n:
            break
        elegidos.append(p)
        total += len(p)
    orden = {p: i for i, p in enumerate(parrafos)}
    return "\n".join(sorted(elegidos, key=lambda p: orden.get(p, 0)))


def _ddgs():
    try:
        from ddgs import DDGS
    except ImportError:
        from duckduckgo_search import DDGS
    return DDGS()


def tavily_clave():
    """Clave de Tavily (buscador hecho para IA, 1000 búsquedas gratis al mes). Sin clave se usa DuckDuckGo/Bing."""
    clave = (os.environ.get("TAVILY_API_KEY") or "").strip()
    if clave and not clave.isascii():
        # Pasa si se copió la clave "tapada" (con puntitos) del panel de Tavily en vez de la clave completa
        print("[web] TAVILY_API_KEY no es válida: copia la clave completa con el botón de copiar de app.tavily.com", flush=True)
        return ""
    return clave


def _tavily(consulta, n, imagenes=False):
    r = requests.post("https://api.tavily.com/search", timeout=15,
                      headers={"Authorization": f"Bearer {tavily_clave()}"},
                      json={"query": consulta[:380], "max_results": n, "search_depth": "basic",
                            "include_images": imagenes, "include_image_descriptions": imagenes})
    r.raise_for_status()
    return r.json()


def _resultados(consulta, n):
    if tavily_clave():
        try:
            d = _tavily(consulta, n)
            return [{"title": x.get("title", ""), "href": x.get("url", ""), "body": x.get("content", "")} for x in d.get("results", [])]
        except Exception as e:
            print(f"[web] Tavily falló ({consulta!r}): {e}", flush=True)
    try:
        with _ddgs() as d:
            return list(d.text(consulta, max_results=n) or [])
    except Exception as e:
        print(f"[web] búsqueda falló ({consulta!r}): {e}", flush=True)
        return []


def _leer(item, consulta):
    """Abre la página o el PDF y se queda con lo relevante. Devuelve el item actualizado o None."""
    url = item["url"]
    try:
        if not _permitido(url):
            return None
        r = requests.get(url, headers={"User-Agent": UA}, timeout=8, stream=True)
        if not r.ok:
            return None
        tipo = r.headers.get("Content-Type", "").lower()
        datos = r.raw.read(8_000_000, decode_content=True)   # tope de 8 MB por página o PDF (memoria del servidor)
        r.close()
        if "pdf" in tipo or url.lower().split("?")[0].endswith(".pdf") or datos[:5] == b"%PDF-":
            titulo, texto = "", _texto_pdf(datos)
        elif "html" in tipo or "text" in tipo:
            titulo, texto = _texto_html(datos.decode(r.encoding or "utf-8", errors="replace"))
        else:
            return None
        relevante = _lo_relevante(texto, consulta)
        if len(relevante) < 200:
            return None
        item = item | {"texto": relevante, "leida": True, "titulo": titulo or item["titulo"]}
        try:
            kb.guardar_web(item["titulo"], url, texto[:30000])
        except Exception:
            pass
        return item
    except Exception:
        return None


def consultas(texto, idioma="es"):
    """Arma varias búsquedas distintas para encontrar más tipos de sitios (fabricantes, foros, PDF, distribuidores)."""
    base = " ".join(texto.split())[:160]
    codigo = " ".join(re.findall(r"\b[A-Z]{2,5}\d{0,3}\b|\b[A-Z]?\d{3,5}\b", texto)[:3])
    marca = " ".join(m.group(0) for m in re.finditer(MARCAS, texto, re.I))[:60]
    lista = [f"{base} causa solución" if idioma == "es" else f"{base} cause solution",
             f"{marca} {codigo} fault code troubleshooting".strip() if (marca or codigo) else f"{base} troubleshooting",
             f"{marca} {codigo} manual pdf".strip() if marca else f"{base} manual pdf"]
    return list(dict.fromkeys(" ".join(q.split()) for q in lista if q.strip()))


def buscar(consulta, resultados=6, paginas=3, idioma="es"):
    """Devuelve [{titulo, url, texto}] de varios sitios de internet. Nunca lanza error: si falla, devuelve []."""
    clave = (consulta.lower().strip(), idioma)
    if clave in _cache and time.time() - _cache[clave][0] < 3600:
        return _cache[clave][1]
    qs = consultas(consulta, idioma)
    with cf.ThreadPoolExecutor(len(qs)) as ex:
        crudos = [r for lista in ex.map(lambda q: _resultados(q, 8), qs) for r in lista]
    vistos, candidatos, dominios = set(), [], {}
    for r in crudos:
        url = r.get("href") or r.get("url") or ""
        if not url.startswith("http") or any(b in url.lower() for b in SIN_TEXTO):
            continue
        limpia = url.split("#")[0]
        dominio = urllib.parse.urlparse(limpia).netloc.replace("www.", "")
        if limpia in vistos or dominios.get(dominio, 0) >= 2:  # variedad: máximo 2 resultados por sitio
            continue
        if re.search(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\u0400-\u04ff]", (r.get("title") or "") + (r.get("body") or "")[:200]):
            continue   # páginas en chino, japonés, coreano o ruso: el técnico no las puede leer
        vistos.add(limpia)
        dominios[dominio] = dominios.get(dominio, 0) + 1
        candidatos.append({"titulo": r.get("title", url), "url": limpia, "texto": r.get("body", ""), "sitio": dominio})
    # Se leen a fondo las primeras páginas (en paralelo); las demás quedan con el resumen del buscador
    a_leer = candidatos[:paginas + 2]
    with cf.ThreadPoolExecutor(max(1, len(a_leer))) as ex:
        leidas = list(ex.map(lambda it: _leer(it, consulta), a_leer))
    salida = [l for l in leidas if l][:paginas]
    for c in candidatos:
        if len(salida) >= resultados:
            break
        if c["texto"] and all(c["url"] != s["url"] for s in salida):
            salida.append(c)
    _cache[clave] = (time.time(), salida)
    return salida


# Palabras que una foto de verdad del equipo suele traer en el título o en la página
_RELEVANTE = re.compile(r"(variador|vfd|inverter|inversor|convertidor de frecuencia|frequency (drive|inverter)|ac drive|"
                        r"motor|servo|arrancador|soft starter|altivar|powerflex|sinamics|micromaster)", re.I)
_DESCARTAR = re.compile(r"(dvd|vhs|movie|película|pelicula|cartoon|toy|juguete|book|libro|poster|cover|game|anime|"
                        r"george|curious|disney|netflix|amazon prime|funko)", re.I)


def equipo_para_imagenes(*textos):
    """Arma la búsqueda de fotos del equipo: marca/modelo + tipo de equipo. Devuelve '' si no hay de qué buscar."""
    texto = normalizar(" ".join(t for t in textos if t))
    marcas = [m.group(0).strip() for m in re.finditer(rf"\b{MARCAS}\b", texto, re.I)
              if m.group(0).strip().lower() not in ("nema", "iec", "delta")]
    mm = marca_modelo(texto)   # deduce la marca por el modelo (ACS800 → ABB, ATV320 → Schneider…)
    if mm and len(mm.split()) > 1:
        tipo = re.search(PALABRAS_EQUIPO, texto, re.I)
        es_motor = (bool(tipo) and tipo.group(0).lower() in ("motor", "servomotor")) or es_serie_motor(mm)
        return f"{mm} {'motor eléctrico' if es_motor else 'variador de frecuencia'}"[:80]
    # Modelos: letras+números como ATV320, GA500, FC302, ACS580 (no códigos de falla cortos como OC o OCF)
    modelos = [m for m in re.findall(r"\b(?=[A-Z0-9-]*\d)(?=[A-Z0-9-]*[A-Z])[A-Z0-9][A-Z0-9-]{2,18}\b", texto)
               if not re.fullmatch(r"\d+(V|HP|KW|A|HZ|RPM)?", m, re.I)]
    tipo = re.search(PALABRAS_EQUIPO, texto, re.I)
    es_motor = bool(tipo) and tipo.group(0).lower() in ("motor", "servomotor")
    nombre_tipo = {"motor": "motor eléctrico", "servomotor": "servomotor", "arrancador": "arrancador suave"}.get(
        tipo.group(0).lower() if tipo else "", "variador de frecuencia")
    partes = [mm] if mm else list(dict.fromkeys(marcas[:1] + modelos[:1]))
    if not partes:
        if not tipo:
            return ""
        return "motor eléctrico trifásico industrial" if es_motor else f"{nombre_tipo} industrial"
    return " ".join(partes + [nombre_tipo])[:80]


def es_serie_motor(texto):
    """W22, 1LE1, M3BP, EM3615T, SIMOTICS… son motores, no variadores."""
    return bool(re.search(r"\b(W2[12]|W50|W40|1L[AEG]\d|SIMOTICS|M[23]B[AP]X?|M3AA|EM\d{3,4}T?|CEM\d{3,4}T?|VEM\d{3,4}T?)", (texto or "").upper())) \
        or bool(re.search(r"\b(baldor|marathon|leeson|nidec|us motors|toshiba motor|regal|reliance)\b", texto or "", re.I))


def marca_modelo(texto):
    """'Yaskawa GA500', 'Schneider ATV320', 'WEG' o '' (para estadísticas)."""
    texto = normalizar(texto)
    marcas = [m.group(0).strip() for m in re.finditer(rf"\b{MARCAS}\b", texto, re.I)
              if m.group(0).strip().lower() not in ("nema", "iec", "delta", "vfd", "vlt")]
    modelos = [m for m in re.findall(r"\b(?=[A-Z0-9-]*\d)(?=[A-Z0-9-]*[A-Z])[A-Z0-9][A-Z0-9-]{2,18}\b", texto.upper())
               if not re.fullmatch(r"\d+(V|HP|KW|A|HZ|RPM|VAC|VDC)?", m, re.I)]
    marca = marcas[0] if marcas else ""
    modelo = modelos[0] if modelos else ""
    if marca and modelo and modelo.lower() in marca.lower():
        modelo = ""
    serie_motor = re.search(r"\b(W2[12]|W50|W40|1L[AEG]\d|SIMOTICS|M[23]B[AP]X?|M3AA|EM\d{3,4}T?|CEM\d{3,4}T?|VEM\d{3,4}T?)", texto.upper())
    if serie_motor and not modelo:
        modelo = serie_motor.group(0)
    if serie_motor and (not marca or marca.lower() == serie_motor.group(0).lower()):
        s = serie_motor.group(0)
        marca = "WEG" if s.startswith("W") else "Siemens" if s.startswith(("1L", "SIMOTICS")) else "ABB" if s.startswith("M") else "Baldor"
    sueltos = {"atv": "Schneider", "altivar": "Schneider", "acs": "ABB", "powerflex": "Allen-Bradley", "fc": "Danfoss",
               "sinamics": "Siemens", "g120": "Siemens", "v20": "Siemens", "micromaster": "Siemens", "cfw": "WEG",
               "ga500": "Yaskawa", "ga700": "Yaskawa", "a1000": "Yaskawa", "v1000": "Yaskawa", "fr-": "Mitsubishi"}
    for pref, fab in sueltos.items():
        if marca.lower().startswith(pref):   # el "marca" encontrado era en realidad un modelo (ATV320, ACS580…)
            marca, modelo = fab, modelo or marcas[0]
            break
    if marca.lower() in ("abb", "weg", "sew", "teco", "lsis"):
        marca = marca.upper()
    elif marca.islower():
        marca = marca.capitalize()
    return " ".join(x for x in (marca, modelo) if x)[:40]


def _es_foto_del_equipo(r, consulta):
    texto = " ".join(str(r.get(k) or "") for k in ("title", "url", "image", "description")).lower()
    if _DESCARTAR.search(texto):
        return False
    # Si se conoce marca o modelo, la foto tiene que nombrarlos; si no, tiene que ser claramente un equipo
    claves = [w for w in re.findall(r"[\w-]{3,}", consulta.lower())
              if w not in ("industrial", "variador", "frecuencia", "motor", "eléctrico", "trifásico", "servomotor", "arrancador", "suave")]
    if claves:
        return any(w in texto for w in claves)
    return bool(_RELEVANTE.search(texto))


def imagenes(consulta, n=6):
    """Fotos de referencia del equipo (DuckDuckGo Imágenes). Nunca lanza error: si falla, devuelve []."""
    clave = consulta.lower().strip()
    if not clave:
        return []
    if clave in _cache_img and time.time() - _cache_img[clave][0] < 6 * 3600:
        return _cache_img[clave][1]
    # Varias búsquedas (español, inglés y solo marca/modelo) y dos buscadores (Bing y DuckDuckGo):
    # desde servidores en la nube un solo buscador a veces devuelve muy poco.
    ingles = consulta.replace("variador de frecuencia", "VFD AC drive").replace("motor eléctrico trifásico", "three phase electric motor") \
                     .replace("motor eléctrico", "electric motor").replace("arrancador suave", "soft starter").replace("industrial", "")
    solo_equipo = re.sub(r"\b(variador de frecuencia|motor eléctrico|servomotor|arrancador suave|industrial)\b", "", consulta).strip()
    intentos = list(dict.fromkeys(q.strip() for q in (ingles, consulta, solo_equipo) if len(q.strip()) > 2))
    crudos = []
    if tavily_clave():
        try:
            d = _tavily(ingles, 5, imagenes=True)
            for im in d.get("images", []):
                u = im.get("url") if isinstance(im, dict) else im
                if u and u.startswith("https://"):
                    crudos.append({"title": (im.get("description") if isinstance(im, dict) else "") or consulta,
                                   "description": im.get("description", "") if isinstance(im, dict) else "",
                                   "image": u, "thumbnail": u, "url": u})
            print(f"[web] imágenes tavily {ingles!r}: {len(crudos)}", flush=True)
        except Exception as e:
            print(f"[web] imágenes tavily falló: {e}", flush=True)
    for q in intentos:
        if sum(1 for r in crudos if _es_foto_del_equipo(r, consulta)) >= n:
            break
        for motor in ("bing", "duckduckgo"):
            try:
                with _ddgs() as d:
                    lote = list(d.images(q, max_results=n * 3, safesearch="moderate", backend=motor) or [])
            except Exception as e:
                print(f"[web] imágenes {motor} falló ({q!r}): {e}", flush=True)
                lote = []
            print(f"[web] imágenes {motor} {q!r}: {len(lote)}", flush=True)
            crudos += lote
            if sum(1 for r in crudos if _es_foto_del_equipo(r, consulta)) >= n:
                break
        if sum(1 for r in crudos if _es_foto_del_equipo(r, consulta)) >= n:
            break
    salida, vistas = [], set()
    for r in crudos:
        mini, grande, fuente = r.get("thumbnail") or "", r.get("image") or "", r.get("url") or ""
        if not mini.startswith("https://") or not grande.startswith("http") or grande in vistas:
            continue
        if not _es_foto_del_equipo(r, consulta):
            continue
        vistas.add(grande)
        salida.append({"titulo": (r.get("title") or "")[:120], "miniatura": mini, "imagen": grande, "url": fuente,
                       "sitio": urllib.parse.urlparse(fuente).netloc.replace("www.", "")})
        if len(salida) >= n:
            break
    if not salida:
        print(f"[web] sin fotos útiles para {consulta!r}", flush=True)
    if salida:   # lo vacío no se guarda: se vuelve a intentar la próxima vez
        _cache_img[clave] = (time.time(), salida)
    return salida
