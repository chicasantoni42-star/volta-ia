"""Hoja de mantenimiento: extrae los datos de la conversación con la IA y arma una hoja imprimible.

Las secciones que aparecen dependen de las normas que elige el usuario:
- ISO 9001  (calidad): control del formato, verificación, conformidad, acciones y firmas.
- ISO 55001 (gestión de activos): datos del activo, criticidad, costo y recomendación para el plan.
- ISO 14224 (datos de fallas): modo, mecanismo, causa, método de detección, efecto, actividad y tiempos.
- OSHA      (29 CFR 1910.147 bloqueo y etiquetado, 1910.132 EPP).
- ISO 45001 (seguridad y salud): peligros, evaluación de riesgo, controles e incidentes.
Es un formato basado en esas normas; no certifica cumplimiento.
"""
import datetime
import html
import re

NORMAS = ["ISO 9001", "ISO 55001", "ISO 14224", "OSHA", "ISO 45001"]
TIPOS = ["Correctivo", "Preventivo", "Predictivo"]
MODOS = ["No arranca", "No se detiene", "Paro inesperado o disparo", "Sobrecalentamiento", "Vibración", "Ruido anormal",
         "Salida baja o fuera de rango", "Falla eléctrica (aislamiento, cortocircuito, tensión)", "Lectura anormal de instrumento",
         "Fuga", "Daño físico", "Otro"]
MECANISMOS = ["Mecánico", "Material", "Instrumentación", "Eléctrico", "Influencia externa", "Otro"]
CAUSAS = ["Diseño", "Fabricación o instalación", "Operación o mantenimiento", "Gestión", "Otra o desconocida"]
DETECCIONES = ["Código o alarma del equipo", "Mantenimiento periódico", "Prueba funcional", "Inspección",
               "Monitoreo de condición", "Interferencia en producción", "Observación casual", "Otro"]
EFECTOS = ["Paro total", "Paro parcial o producción reducida", "Sin efecto en la operación"]
ACTIVIDADES = ["Reemplazo", "Reparación", "Ajuste", "Modificación", "Inspección", "Prueba",
               "Servicio (limpieza, lubricación)", "Revisión mayor", "Otra"]
EPP = ["Guantes dieléctricos", "Lentes de seguridad", "Casco", "Calzado dieléctrico", "Ropa resistente al arco eléctrico",
       "Careta facial", "Protección auditiva", "Guantes mecánicos"]
LOTO = ["Notificar al personal afectado", "Apagar el equipo con el procedimiento normal", "Aislar todas las fuentes de energía",
        "Colocar candado y etiqueta personal", "Liberar la energía almacenada (esperar la descarga del bus DC)",
        "Verificar energía cero con instrumento", "Al terminar: retirar herramientas, avisar y quitar candados"]

EXTRAER = """Eres un planificador de mantenimiento industrial. A partir de la CONVERSACIÓN entre un operador y el asistente, llena los datos de una hoja de mantenimiento.
Reglas:
- Usa SOLO información que aparezca en la conversación. Si un dato no aparece, déjalo como "" o [] (el técnico lo llenará a mano). No inventes mediciones, repuestos, números de serie ni tiempos.
- "actividades": lo que el operador dijo que hizo o confirmó. Si no lo dijo, usa los pasos del diagnóstico que llevaron a resolverlo y termina cada uno con "(según diagnóstico)".
- En los campos de clasificación copia EXACTAMENTE una de las opciones dadas.
- Escribe los textos en IDIOMA_HOJA.
Devuelve SOLO un objeto JSON con estas claves:
{
 "equipo": {"tipo": "Variador de frecuencia | Motor eléctrico | Otro", "marca": "", "modelo": "", "serie": "", "datos_placa": ["Dato: valor"]},
 "problema": "descripción breve de la falla reportada",
 "codigo_falla": "código que mostró el equipo, o vacío",
 "tipo_mantenimiento": "OPC_TIPOS",
 "modo_falla": "OPC_MODOS",
 "mecanismo": "OPC_MECANISMOS",
 "causa": "OPC_CAUSAS",
 "causa_detalle": "causa raíz encontrada, en una frase",
 "deteccion": "OPC_DETECCIONES",
 "efecto": "OPC_EFECTOS",
 "actividad_principal": "OPC_ACTIVIDADES",
 "actividades": ["acción realizada"],
 "mediciones": [{"parametro": "", "valor": "", "referencia": ""}],
 "repuestos": [{"descripcion": "", "cantidad": ""}],
 "peligros": ["peligro presente en el trabajo"],
 "epp": ["equipo de protección personal necesario"],
 "verificacion": "cómo se comprobó que el equipo quedó funcionando",
 "recomendaciones": ["acción preventiva para que no vuelva a pasar"],
 "criticidad": "Alta | Media | Baja | vacío"
}

CONVERSACIÓN:
TEXTO_CONVERSACION"""


def prompt_extraccion(conversacion, idioma):
    reemplazos = {
        "IDIOMA_HOJA": "inglés (US)" if idioma == "en" else "español latinoamericano",
        "OPC_TIPOS": " | ".join(TIPOS), "OPC_MODOS": " | ".join(MODOS), "OPC_MECANISMOS": " | ".join(MECANISMOS),
        "OPC_CAUSAS": " | ".join(CAUSAS), "OPC_DETECCIONES": " | ".join(DETECCIONES), "OPC_EFECTOS": " | ".join(EFECTOS),
        "OPC_ACTIVIDADES": " | ".join(ACTIVIDADES), "TEXTO_CONVERSACION": conversacion,
    }
    texto = EXTRAER
    for k, v in reemplazos.items():
        texto = texto.replace(k, v)
    return texto


# ---------- Limpieza de lo que devuelve la IA ----------
def _txt(x, n=600):
    if x is None:
        return ""
    if isinstance(x, (list, dict)):
        x = ", ".join(str(v) for v in (x.values() if isinstance(x, dict) else x) if v)
    t = " ".join(str(x).split())
    return "" if t.lower() in ("vacío", "vacio", "n/a", "na", "none", "null", "desconocido", "-") else t[:n]


def _lista(x, n=12):
    if isinstance(x, str):
        x = [x] if x.strip() else []
    return [t for t in (_txt(v, 300) for v in (x or [])[:n]) if t]


def _elegir(valor, opciones):
    v = _txt(valor).lower()
    if not v:
        return ""
    for o in opciones:
        if v == o.lower() or v.startswith(o.lower()[:8]) or o.lower().startswith(v[:8]):
            return o
    return ""


def _filas(x, claves, n=12):
    salida = []
    for f in (x or [])[:n]:
        if isinstance(f, dict):
            fila = {k: _txt(f.get(k), 200) for k in claves}
        else:
            fila = {claves[0]: _txt(f, 200)} | {k: "" for k in claves[1:]}
        if any(fila.values()):
            salida.append(fila)
    return salida


def limpiar(d):
    d = d if isinstance(d, dict) else {}
    eq = d.get("equipo") if isinstance(d.get("equipo"), dict) else {}
    return {
        "equipo": {"tipo": _txt(eq.get("tipo"), 80), "marca": _txt(eq.get("marca"), 80), "modelo": _txt(eq.get("modelo"), 80),
                   "serie": _txt(eq.get("serie"), 80), "datos_placa": _lista(eq.get("datos_placa"), 30)},
        "problema": _txt(d.get("problema")), "codigo_falla": _txt(d.get("codigo_falla"), 40),
        "tipo_mantenimiento": _elegir(d.get("tipo_mantenimiento"), TIPOS) or "Correctivo",
        "modo_falla": _elegir(d.get("modo_falla"), MODOS), "mecanismo": _elegir(d.get("mecanismo"), MECANISMOS),
        "causa": _elegir(d.get("causa"), CAUSAS), "causa_detalle": _txt(d.get("causa_detalle")),
        "deteccion": _elegir(d.get("deteccion"), DETECCIONES), "efecto": _elegir(d.get("efecto"), EFECTOS),
        "actividad_principal": _elegir(d.get("actividad_principal"), ACTIVIDADES),
        "actividades": _lista(d.get("actividades")),
        "mediciones": _filas(d.get("mediciones"), ["parametro", "valor", "referencia"]),
        "repuestos": _filas(d.get("repuestos"), ["descripcion", "cantidad"]),
        "peligros": _lista(d.get("peligros")), "epp": _lista(d.get("epp")),
        "verificacion": _txt(d.get("verificacion")), "recomendaciones": _lista(d.get("recomendaciones")),
        "criticidad": _elegir(d.get("criticidad"), ["Alta", "Media", "Baja"]),
    }


# ---------- Hoja en HTML ----------
def _e(x):
    return html.escape(str(x or ""))


def _campo(valor, ancho=""):
    """Valor de la IA, o un espacio en blanco editable para llenar en pantalla o a mano."""
    if valor:
        return f'<span contenteditable="true">{_e(valor)}</span>'
    return f'<span class="llenar" contenteditable="true" style="{ancho}"></span>'


def _caja(marcada=False):
    return f'<input type="checkbox"{" checked" if marcada else ""}>'


def _opciones(elegida, opciones):
    return " ".join(f'<label class="op">{_caja(o == elegida)} {_e(o)}</label>' for o in opciones)


def _items(lista, vacias=3):
    filas = "".join(f'<li contenteditable="true">{_e(x)}</li>' for x in lista)
    filas += "".join('<li class="llenar" contenteditable="true"></li>' for _ in range(max(0, vacias - len(lista))))
    return f"<ol>{filas}</ol>"


def _horas(inicio, fin):
    try:
        a = datetime.datetime.fromisoformat(inicio)
        b = datetime.datetime.fromisoformat(fin)
        h = (b - a).total_seconds() / 3600
        return f"{h:.2f} h" if h >= 0 else ""
    except (TypeError, ValueError):
        return ""


def _fecha(iso):
    try:
        return datetime.datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return iso or ""


CSS = """
*{box-sizing:border-box} body{margin:0;background:#e9edf2;font:12.5px/1.4 "Segoe UI",Roboto,Arial,sans-serif;color:#111}
.barra{position:sticky;top:0;background:#0f4c81;color:#fff;padding:.6rem 1rem;display:flex;gap:.6rem;align-items:center;flex-wrap:wrap;z-index:2}
.barra button{border:0;border-radius:8px;padding:.45rem .9rem;font:inherit;font-weight:700;cursor:pointer;background:#fff;color:#0f4c81}
.barra span{flex:1;min-width:12rem;font-size:.9em;opacity:.9}
.hoja{width:210mm;max-width:100%;margin:1rem auto;background:#fff;padding:12mm 12mm 10mm;box-shadow:0 2px 12px rgba(0,0,0,.15)}
.cab{display:grid;grid-template-columns:1fr 2.2fr 1.3fr;border:1.5px solid #111}
.cab>div{padding:6px 8px;border-right:1px solid #111} .cab>div:last-child{border-right:0}
.cab .t{text-align:center;font-weight:800;font-size:15px;display:flex;flex-direction:column;justify-content:center}
.cab .t small{font-weight:600;font-size:10.5px;color:#333}
.cab .d div{display:flex;justify-content:space-between;gap:6px;border-bottom:1px dotted #999;padding:2px 0}
.cab .d div:last-child{border-bottom:0}
h2{font-size:12.5px;margin:12px 0 0;padding:4px 8px;background:#0f4c81;color:#fff;-webkit-print-color-adjust:exact;print-color-adjust:exact}
h2 em{font-style:normal;font-weight:600;font-size:10px;opacity:.85;float:right}
table{width:100%;border-collapse:collapse} td,th{border:1px solid #777;padding:4px 6px;vertical-align:top;text-align:left}
th{background:#eef2f7;font-weight:700;width:24%;-webkit-print-color-adjust:exact;print-color-adjust:exact}
table.l th{width:auto}
.llenar{display:inline-block;min-width:8rem;min-height:1.1em;border-bottom:1px solid #999}
li.llenar{display:list-item;border-bottom:1px solid #bbb;min-height:1.3em}
ol{margin:4px 0 4px 18px;padding:0} li{margin:2px 0}
.op{display:inline-flex;align-items:center;gap:3px;margin:1px 10px 1px 0;white-space:nowrap}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:0}
.firmas{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:22px;text-align:center}
.firmas div{border-top:1px solid #111;padding-top:4px;font-size:11px}
.pie{margin-top:12px;font-size:9.5px;color:#444;border-top:1px solid #bbb;padding-top:5px}
[contenteditable]:focus{outline:2px solid #ffb74d;outline-offset:1px}
@media print{body{background:#fff}.barra{display:none}.hoja{margin:0;box-shadow:none;width:auto;padding:0}
 @page{size:A4;margin:10mm} h2{break-after:avoid} table,ol{break-inside:avoid}}
@media (max-width:800px){.hoja{padding:5mm}.cab{grid-template-columns:1fr}.cab>div{border-right:0;border-bottom:1px solid #111}.cols{grid-template-columns:1fr}}
"""


def render(h):
    """Arma la hoja completa en HTML a partir de lo guardado en la base."""
    d, normas, numero = h["datos"], h["normas"], h["numero"]
    ia, form = d.get("ia", {}), d.get("form", {})
    eq = ia.get("equipo", {})
    tiene = lambda n: n in normas  # noqa: E731
    fecha = _fecha(h["creado"].replace(" ", "T"))
    tipo_mant = form.get("tipo") or ia.get("tipo_mantenimiento") or "Correctivo"
    s = []

    # Encabezado (control del documento: ISO 9001)
    s.append(f"""<div class="cab">
 <div><b>{_campo(form.get("empresa"))}</b><br><small>Empresa / planta</small></div>
 <div class="t">HOJA DE MANTENIMIENTO<small>{_e(tipo_mant)} · {_e(ia.get("equipo", {}).get("tipo") or "Equipo")}</small></div>
 <div class="d">
  <div><span>N.º</span><b>{_e(numero)}</b></div>
  <div><span>Fecha</span><span>{_e(fecha)}</span></div>
  {'<div><span>Código</span><span>FM-MTO-01</span></div><div><span>Revisión</span><span>01</span></div>' if tiene("ISO 9001") else ''}
 </div></div>""")

    # 1. Datos del equipo / activo
    activo = tiene("ISO 55001")
    s.append(f"""<h2>1. {'Datos del activo' if activo else 'Datos del equipo'}{'<em>ISO 55001</em>' if activo else ''}</h2>
<table><tr><th>Equipo</th><td>{_campo(eq.get("tipo"))}</td><th>Marca</th><td>{_campo(eq.get("marca"))}</td></tr>
<tr><th>Modelo</th><td>{_campo(eq.get("modelo"))}</td><th>N.º de serie</th><td>{_campo(eq.get("serie"))}</td></tr>
<tr><th>Ubicación / área</th><td>{_campo(form.get("area"))}</td><th>{'Código del activo' if activo else 'Técnico'}</th><td>{_campo(form.get("codigo_activo") if activo else form.get("tecnico"))}</td></tr>
{f'<tr><th>Criticidad</th><td colspan="3">{_opciones(ia.get("criticidad"), ["Alta", "Media", "Baja"])}</td></tr>' if activo else ''}
<tr><th>Tipo de mantenimiento</th><td colspan="3">{_opciones(tipo_mant, TIPOS)}</td></tr></table>""")
    if eq.get("datos_placa"):
        mitad = (len(eq["datos_placa"]) + 1) // 2
        col = lambda xs: "".join(f'<tr><td contenteditable="true">{_e(x)}</td></tr>' for x in xs)  # noqa: E731
        s.append(f"""<table class="l" style="margin-top:4px"><tr><th colspan="2">Datos de placa</th></tr><tr>
<td style="padding:0;border:0"><table>{col(eq["datos_placa"][:mitad])}</table></td>
<td style="padding:0;border:0"><table>{col(eq["datos_placa"][mitad:])}</table></td></tr></table>""")

    # 2. Descripción de la falla
    s.append(f"""<h2>2. Descripción del problema</h2>
<table><tr><th>Falla reportada</th><td colspan="3">{_campo(ia.get("problema"))}</td></tr>
<tr><th>Código de falla del equipo</th><td>{_campo(ia.get("codigo_falla"))}</td><th>Causa raíz encontrada</th><td>{_campo(ia.get("causa_detalle"))}</td></tr></table>""")

    # 3. Clasificación de la falla (ISO 14224)
    if tiene("ISO 14224"):
        s.append(f"""<h2>3. Clasificación de la falla<em>ISO 14224</em></h2>
<table><tr><th>Modo de falla</th><td>{_opciones(ia.get("modo_falla"), MODOS)}</td></tr>
<tr><th>Mecanismo de falla</th><td>{_opciones(ia.get("mecanismo"), MECANISMOS)}</td></tr>
<tr><th>Causa de la falla</th><td>{_opciones(ia.get("causa"), CAUSAS)}</td></tr>
<tr><th>Método de detección</th><td>{_opciones(ia.get("deteccion"), DETECCIONES)}</td></tr>
<tr><th>Efecto en la operación</th><td>{_opciones(ia.get("efecto"), EFECTOS)}</td></tr>
<tr><th>Actividad de mantenimiento</th><td>{_opciones(ia.get("actividad_principal"), ACTIVIDADES)}</td></tr></table>""")

    # 4. Seguridad (OSHA / ISO 45001)
    if tiene("OSHA") or tiene("ISO 45001"):
        etiqueta = " · ".join(n for n in ("OSHA 29 CFR 1910.147 / 1910.132", "ISO 45001") if (n.startswith("OSHA") and tiene("OSHA")) or (n == "ISO 45001" and tiene("ISO 45001")))
        clave = lambda t: " ".join(t.lower().split()[:2])  # noqa: E731  (ej. "guantes dieléctricos")
        epp_ia = [clave(x) for x in ia.get("epp", [])]
        epp = "".join(f'<label class="op">{_caja(clave(p) in epp_ia)} {_e(p)}</label>' for p in EPP)
        extra_epp = [x for x in ia.get("epp", []) if clave(x) not in [clave(p) for p in EPP]]
        filas = f"""<tr><th>Peligros identificados</th><td>{_items(ia.get("peligros") or ["Riesgo eléctrico (contacto y arco eléctrico)", "Energía almacenada en capacitores", "Partes en movimiento"], 0)}</td></tr>
<tr><th>Equipo de protección personal</th><td>{epp}{''.join(f'<label class="op">{_caja(True)} {_e(x)}</label>' for x in extra_epp)}</td></tr>"""
        if tiene("OSHA"):
            filas += f"""<tr><th>Bloqueo y etiquetado (LOTO)</th><td>{''.join(f'<label class="op" style="white-space:normal;display:flex">{_caja()} {_e(x)}</label>' for x in LOTO)}
<div style="margin-top:4px">N.º de candado / etiqueta: {_campo("")} &nbsp; Permiso de trabajo N.º: {_campo("")}</div></td></tr>"""
        if tiene("ISO 45001"):
            filas += f"""<tr><th>Evaluación del riesgo</th><td>Probabilidad: {_opciones("", ["Baja", "Media", "Alta"])}<br>Severidad: {_opciones("", ["Leve", "Moderada", "Grave"])}<br>Nivel de riesgo: {_opciones("", ["Aceptable", "Tolerable", "No aceptable"])}</td></tr>
<tr><th>Controles aplicados</th><td>{''.join(f'<label class="op">{_caja()} {x}</label>' for x in ("Eliminación", "Sustitución", "Controles de ingeniería", "Controles administrativos", "EPP"))}</td></tr>
<tr><th>¿Hubo incidente o casi accidente?</th><td>{_opciones("No", ["Sí", "No"])} &nbsp; Descripción: {_campo("")}</td></tr>"""
        s.append(f'<h2>{"4" if tiene("ISO 14224") else "3"}. Seguridad y salud en el trabajo<em>{_e(etiqueta)}</em></h2><table>{filas}</table>')

    n = 3 + tiene("ISO 14224") + (tiene("OSHA") or tiene("ISO 45001"))

    # Trabajo realizado
    med = "".join(f'<tr><td contenteditable="true">{_e(m["parametro"])}</td><td contenteditable="true">{_e(m["valor"])}</td><td contenteditable="true">{_e(m["referencia"])}</td></tr>' for m in ia.get("mediciones", []))
    med += '<tr><td contenteditable="true">&nbsp;</td><td contenteditable="true"></td><td contenteditable="true"></td></tr>' * max(1, 3 - len(ia.get("mediciones", [])))
    rep = "".join(f'<tr><td contenteditable="true">{_e(r["descripcion"])}</td><td contenteditable="true">{_e(r["cantidad"])}</td></tr>' for r in ia.get("repuestos", []))
    rep += '<tr><td contenteditable="true">&nbsp;</td><td contenteditable="true"></td></tr>' * max(1, 3 - len(ia.get("repuestos", [])))
    s.append(f"""<h2>{n}. Trabajo realizado</h2>
<table><tr><th>Actividades</th><td>{_items(ia.get("actividades", []))}</td></tr></table>
<div class="cols"><table class="l"><tr><th>Medición</th><th>Valor</th><th>Referencia</th></tr>{med}</table>
<table class="l"><tr><th>Repuestos y materiales</th><th style="width:22%">Cantidad</th></tr>{rep}</table></div>""")
    n += 1

    # Tiempos (ISO 14224) y costo (ISO 55001)
    if tiene("ISO 14224") or activo:
        horas = _horas(form.get("inicio"), form.get("fin"))
        s.append(f"""<h2>{n}. Tiempos{' y costos' if activo else ''}<em>{' · '.join(x for x in ('ISO 14224', 'ISO 55001') if tiene(x))}</em></h2>
<table><tr><th>Inicio del trabajo</th><td>{_campo(_fecha(form.get("inicio")))}</td><th>Fin del trabajo</th><td>{_campo(_fecha(form.get("fin")))}</td></tr>
<tr><th>Tiempo de reparación</th><td>{_campo(horas)}</td><th>Tiempo de paro del equipo</th><td>{_campo("")}</td></tr>
{f'<tr><th>Horas-hombre</th><td>{_campo("")}</td><th>Costo estimado (mano de obra + repuestos)</th><td>{_campo("")}</td></tr>' if activo else ''}</table>""")
        n += 1

    # Verificación y cierre (ISO 9001) + recomendaciones (ISO 55001)
    s.append(f"""<h2>{n}. Verificación y cierre{'<em>ISO 9001</em>' if tiene("ISO 9001") else ''}</h2>
<table><tr><th>Prueba de funcionamiento</th><td>{_campo(ia.get("verificacion"))}</td></tr>
{f'<tr><th>Resultado</th><td>{_opciones("Conforme", ["Conforme", "No conforme"])}</td></tr>' if tiene("ISO 9001") else ''}
<tr><th>{'Recomendaciones para el plan de mantenimiento' if activo else 'Recomendaciones'}</th><td>{_items(ia.get("recomendaciones", []), 2)}</td></tr>
{f'<tr><th>Acción correctiva / preventiva requerida</th><td>{_opciones("", ["Sí", "No"])} &nbsp; ¿Cuál?: {_campo("")}</td></tr>' if tiene("ISO 9001") else ''}
<tr><th>Observaciones</th><td>{_campo("", "min-width:100%")}</td></tr></table>""")

    s.append(f"""<div class="firmas"><div>{_e(form.get("tecnico"))}<br>Ejecutó (técnico)</div><div>{_e(form.get("supervisor"))}<br>Revisó (supervisor)</div>
<div><br>{'Aprobó (jefe de mantenimiento)' if tiene("ISO 9001") else 'Recibió (operación)'}</div></div>""")

    base = ", ".join(normas) if normas else "ninguna norma seleccionada (hoja básica)"
    s.append(f"""<div class="pie">Generada por el Asistente de Fallas a partir de la conversación con el operador (registro {_e(h["conversacion_id"][:8])}). Formato estructurado con base en: {_e(base)}.
Este formato no certifica cumplimiento; la organización debe revisarlo y aprobarlo dentro de su sistema de gestión. Los datos llenados por la IA deben verificarse.</div>""")

    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(numero)} · Hoja de mantenimiento</title><style>{CSS}</style></head><body>
<div class="barra"><button onclick="window.print()">🖨️ Imprimir o guardar PDF</button><span>Puedes completar o corregir cualquier campo tocándolo antes de imprimir. Los cambios en pantalla no se guardan.</span></div>
<div class="hoja">{''.join(s)}</div></body></html>"""


def conversacion_texto(mensajes, limite=12000):
    """La conversación en texto plano para que la IA llene la hoja."""
    partes = []
    for m in mensajes:
        if m.get("contexto", "") and str(m["contexto"]).startswith("hoja:"):
            continue
        quien = "OPERADOR" if m["rol"] == "user" else "ASISTENTE"
        t = m["contenido"] or "(envió una foto)"
        if m["rol"] == "user" and m.get("contexto"):
            t += f"\n[Análisis de la foto]\n{m['contexto']}"
        partes.append(f"{quien}: {t}")
    texto = "\n\n".join(partes)
    return texto[-limite:]


def normas_validas(lista):
    return [n for n in NORMAS if n in (lista or [])]


PIDE_HOJA = re.compile(r"(hoja|orden|reporte|informe|formato|registro)s? de (mantenimiento|trabajo)|\bOT\b|maintenance (sheet|report|record)|work order", re.I)


# ---------- Elección automática de normas ----------
_ELECTRICO = re.compile(r"tensi[oó]n|voltaje|volt|energ|bus ?dc|bornes?|cable|breaker|interruptor|contactor|fase|"
                        r"aislamiento|megger|mult[ií]metro|medir|medi|abrir|tablero|variador|motor|voltage|wiring|insulation", re.I)
_ACTIVO = re.compile(r"otra vez|de nuevo|vuelve a|repet|recurrent|frecuente|cada (semana|mes|d[ií]a)|costo|reemplaz|cambiar el (motor|variador)|"
                     r"vida [uú]til|cr[ií]tic|plan de mantenimiento|preventiv|predictiv|inventario|repuesto|again|recurring|replace", re.I)
_RIESGO_EXTRA = re.compile(r"altura|escalera|caliente|quemad|arco|rotaci|giratori|atrapamiento|ruido|polvo|humedad|agua|"
                           r"espacio confinado|qu[ií]mic|aceite|cuchilla|banda|engrane|cadena", re.I)

RAZONES = {
    "es": {
        "ISO 9001": "toda orden de trabajo queda como registro controlado, con verificación y firmas",
        "ISO 14224": "hubo una falla: se registran el modo, la causa, cómo se detectó y los tiempos de parada",
        "OSHA": "se trabajó con un equipo eléctrico: hay que bloquear y etiquetar (LOTO) y usar EPP",
        "ISO 45001": "el trabajo tiene riesgos para el técnico: se evalúan y se definen los controles",
        "ISO 55001": "afecta la gestión del activo (falla repetida, criticidad, reemplazo o plan): se registra para el plan de mantenimiento",
    },
    "en": {
        "ISO 9001": "every work order is kept as a controlled record, with verification and signatures",
        "ISO 14224": "there was a failure: failure mode, cause, detection method and downtime are recorded",
        "OSHA": "work on electrical equipment: lockout/tagout (LOTO) and PPE are required",
        "ISO 45001": "the job has risks for the technician: they are assessed and controls are defined",
        "ISO 55001": "it affects asset management (repeat failure, criticality, replacement or plan): recorded for the maintenance plan",
    },
}


def elegir_normas(ia, form, conversacion, idioma="es"):
    """Decide qué normas aplican según lo que pasó en el caso. Devuelve [(norma, razón)] en el orden de NORMAS."""
    eq = (ia.get("equipo") or {}).get("tipo", "")
    tipo = form.get("tipo") or ia.get("tipo_mantenimiento", "")
    elegidas = {"ISO 9001"}
    if tipo == "Correctivo" or ia.get("codigo_falla") or ia.get("modo_falla") or ia.get("problema"):
        elegidas.add("ISO 14224")
    electrico = bool(re.search(r"variador|motor|drive", eq, re.I)) or bool(_ELECTRICO.search(conversacion))
    if electrico:
        elegidas.add("OSHA")
    if electrico or ia.get("peligros") or _RIESGO_EXTRA.search(conversacion):
        elegidas.add("ISO 45001")
    if form.get("codigo_activo") or ia.get("criticidad") or tipo in ("Preventivo", "Predictivo") or _ACTIVO.search(conversacion):
        elegidas.add("ISO 55001")
    razones = RAZONES["en" if idioma == "en" else "es"]
    return [(n, razones[n]) for n in NORMAS if n in elegidas]
