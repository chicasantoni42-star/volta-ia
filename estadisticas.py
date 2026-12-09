"""Estadísticas de mantenimiento: qué falla más, qué equipos fallan más, cuánto se tarda en resolver
y alertas de fallas repetidas (base para mantenimiento predictivo)."""
import datetime
import json
import re
from collections import Counter

import kb
import web

# Tipos de falla, del más específico al más general (la primera que coincide gana)
TIPOS_FALLA = [
    ("Falla a tierra", r"tierra|ground|\bgf\b|\begf\b|fuga a tierra|aislamiento"),
    ("Sobrecorriente", r"sobre ?corriente|over ?current|\boc[fa]?\b|\boc\d\b|\bocf\b|\boca\b|cortocircuito|\bsc[f]?\b"),
    ("Sobretensión", r"sobre ?tensi[oó]n|sobre ?voltaje|over ?voltage|\bov\b|\bobf\b|\bou\d?\b|bus dc alto"),
    ("Baja tensión", r"baja tensi[oó]n|bajo voltaje|sub ?tensi[oó]n|under ?voltage|\buv\d?\b|\busf\b|ca[ií]da de tensi[oó]n"),
    ("Sobrecalentamiento", r"temperatura|calient|sobrecalent|overheat|\boh\d?\b|\bohf\b|t[eé]rmic|ventilador"),
    ("Sobrecarga", r"sobre ?carga|overload|\bol[f12]?\b|atasc|trabad"),
    ("Falta de fase", r"fase|phase|\bphf\b|\bopf\d?\b|\bipl\b|\bopl\b"),
    ("Comunicación", r"comunicaci[oó]n|modbus|profibus|ethernet|\bcnf\b|\bslf\d?\b|\bce\b|bus de campo"),
    ("Vibración / ruido", r"vibra|ruido|zumb|noise|rodamiento|baleros?|cojinete"),
    ("No arranca", r"no arranca|no enciende|no gira|no prende|no funciona|won'?t start|doesn'?t start"),
    ("Encoder / velocidad", r"encoder|velocidad|speed|sobrevelocidad|\bos\b|\bpg\w*\b"),
    ("Parámetros / configuración", r"par[aá]metro|configur|programa|autotun|autoajuste"),
]


def tipo_falla(texto):
    t = texto or ""
    for nombre, patron in TIPOS_FALLA:
        if re.search(patron, t, re.I):
            return nombre
    return "Otra"


def _fecha(s):
    try:
        return datetime.datetime.fromisoformat(str(s).replace("Z", "")[:19])
    except ValueError:
        return None


def calcular(cliente=None):
    """Estadísticas de un usuario, o de toda la planta si cliente es None (administrador)."""
    filtro = "where c.cliente = ? " if cliente else ""
    args = (cliente,) if cliente else ()
    with kb.conectar() as c:
        casos = [dict(r) for r in c.execute(
            "select c.id, c.titulo, c.estado, c.creada, c.actualizada, "
            "(select m.contenido from mensajes m where m.conversacion_id = c.id and m.rol = 'user' order by m.id limit 1) as primera, "
            "(select m.contexto from mensajes m where m.conversacion_id = c.id and m.rol = 'user' and m.contexto is not null "
            " order by m.id limit 1) as vision "
            f"from conversaciones c {filtro}order by c.creada desc limit 2000", args)]
        hojas = [dict(r) for r in c.execute(
            "select h.conversacion_id, h.datos from hojas h " + ("where h.cliente = ? " if cliente else ""), args)]

    por_caso = {}
    for h in hojas:
        try:
            d = json.loads(h["datos"] or "{}")
        except ValueError:
            continue
        por_caso[h["conversacion_id"]] = d

    tipos, equipos, marcas = Counter(), Counter(), Counter()
    equipo_tipos = {}
    horas = []
    for k in casos:
        texto = " ".join(x for x in (k["titulo"], k["primera"], k["vision"]) if x and not x.upper().startswith("TIPO: PLACA"))
        hoja = por_caso.get(k["id"], {})
        ia = hoja.get("ia", {}) if isinstance(hoja, dict) else {}
        eq_h = ia.get("equipo", {}) if isinstance(ia.get("equipo"), dict) else {}
        tipo = tipo_falla(" ".join([texto, ia.get("codigo_falla", "") or "", ia.get("causa_detalle", "") or ""]))
        solo_placa = tipo == "Otra" and (k["vision"] or "").upper().startswith("TIPO: PLACA")
        if solo_placa:
            tipo = "Lectura de placa"   # no es una falla: no cuenta para equipos que fallan
        k["tipo"] = tipo
        tipos[tipo] += 1
        equipo = " ".join(x for x in (eq_h.get("marca"), eq_h.get("modelo")) if x).strip() or web.marca_modelo(texto)
        if equipo and not solo_placa:
            equipo = web.marca_modelo(equipo) or equipo   # misma forma de escribirlo venga de la hoja o del chat
            equipos[equipo] += 1
            marcas[equipo.split()[0]] += 1
            equipo_tipos.setdefault(equipo, Counter())[tipo] += 1
        if k["estado"] == "resuelta":
            a, b = _fecha(k["creada"]), _fecha(k["actualizada"])
            if a and b and b >= a:
                horas.append((b - a).total_seconds() / 3600)

    # Casos por semana (últimas 8 semanas)
    hoy = kb._ahora_dt().date()
    lunes = hoy - datetime.timedelta(days=hoy.weekday())
    semanas = []
    for i in range(7, -1, -1):
        ini = lunes - datetime.timedelta(weeks=i)
        fin = ini + datetime.timedelta(days=7)
        n = sum(1 for k in casos if (f := _fecha(k["creada"])) and ini <= f.date() < fin)
        r = sum(1 for k in casos if k["estado"] == "resuelta" and (f := _fecha(k["creada"])) and ini <= f.date() < fin)
        semanas.append({"semana": ini.isoformat(), "casos": n, "resueltos": r})

    total = len(casos)
    resueltos = sum(1 for k in casos if k["estado"] == "resuelta")
    horas.sort()
    mediana = horas[len(horas) // 2] if horas else None

    # Alertas: el mismo equipo con 2 o más casos = falla repetida → revisar la causa raíz o programar preventivo
    alertas = []
    for eq, n in equipos.most_common():
        if n < 2:
            break
        tipo, veces = equipo_tipos[eq].most_common(1)[0]
        alertas.append({"equipo": eq, "casos": n, "tipo": tipo, "veces": veces})

    hallazgos = []
    fallas = [(a, b) for a, b in tipos.most_common() if a != "Lectura de placa"]
    if fallas:
        top, n = fallas[0]
        hallazgos.append(f"La falla más común es **{top.lower()}**: {n} de {total} casos ({round(n / total * 100)} %).")
    if equipos:
        eq, n = equipos.most_common(1)[0]
        if n > 1:
            hallazgos.append(f"El equipo con más casos es **{eq}** ({n}). Conviene revisar su causa raíz.")
    if horas:
        hallazgos.append(f"La mitad de los casos se resuelve en menos de **{_duracion(mediana)}**.")
    if total and resueltos / total < 0.5 and total >= 4:
        hallazgos.append("Menos de la mitad de los casos está resuelta: revisa los que siguen en seguimiento.")

    return {
        "total": total, "resueltos": resueltos, "abiertos": total - resueltos,
        "tasa": round(resueltos / total * 100) if total else 0,
        "mediana_horas": round(mediana, 2) if mediana is not None else None,
        "promedio_horas": round(sum(horas) / len(horas), 2) if horas else None,
        "tipos": [{"nombre": a, "n": b} for a, b in tipos.most_common()],
        "equipos": [{"nombre": a, "n": b} for a, b in equipos.most_common(8)],
        "marcas": [{"nombre": a, "n": b} for a, b in marcas.most_common(6)],
        "semanas": semanas, "alertas": alertas[:6], "hallazgos": hallazgos,
        "hojas": len(hojas),
    }


def _duracion(h):
    if h is None:
        return "—"
    if h < 1:
        return f"{max(1, round(h * 60))} min"
    if h < 48:
        return f"{h:.1f} h".replace(".0 h", " h")
    return f"{h / 24:.1f} días".replace(".0 días", " días")
