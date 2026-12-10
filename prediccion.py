"""Predicción de fallas: probabilidad de que cada equipo tenga una falla en los próximos 30 días.

Cómo funciona (machine learning supervisado):
1. Con el historial de casos se arman ejemplos: para cada equipo y cada semana del pasado se miden sus
   características en ese momento (fallas en los últimos 30 y 90 días, días desde la última falla y si la
   misma falla se repite) y la respuesta real: ¿falló en los 30 días siguientes? (sí/no).
2. Con esos ejemplos se entrena una regresión logística (numpy, descenso de gradiente con regularización L2 y pesos
   no negativos: tener más fallas nunca puede bajar el riesgo).
3. El modelo entrenado calcula el riesgo de hoy para cada equipo.
Mientras no haya historial suficiente para entrenar (pocas semanas o pocos casos), se usa un modelo inicial con
pesos fijados a mano, y la app lo dice.
"""
import datetime
from collections import Counter

import numpy as np

import equipos as inv
import estadisticas
import kb
import web

DIAS_FUTURO = 30
NOMBRES = ["Fallas últimos 30 días", "Fallas últimos 90 días", "Falla reciente (< 14 días)", "Misma falla repetida"]
# Modelo inicial (antes de tener datos): sesgo y pesos de cada característica
PESOS_INICIALES = np.array([0.9, 0.35, 1.2, 0.6])
SESGO_INICIAL = -2.4


def _fecha(s):
    try:
        return datetime.datetime.fromisoformat(str(s).replace("Z", "")[:19])
    except ValueError:
        return None


def _caracteristicas(eventos, t):
    """eventos: lista de (fecha, tipo) ordenada. t: momento en que se mide."""
    antes = [(f, k) for f, k in eventos if f < t]
    n30 = sum(1 for f, _ in antes if (t - f).days < 30)
    n90 = [(f, k) for f, k in antes if (t - f).days < 90]
    reciente = 1.0 if antes and (t - antes[-1][0]).days < 14 else 0.0
    repetida = 1.0 if n90 and Counter(k for _, k in n90).most_common(1)[0][1] >= 2 else 0.0
    return [float(n30), float(len(n90)), reciente, repetida]


def _sigmoide(z):
    return 1 / (1 + np.exp(-np.clip(z, -30, 30)))


def _entrenar(X, y, l2=0.01, pasos=3000, tasa=0.2):
    media, desv = X.mean(axis=0), X.std(axis=0)
    desv[desv == 0] = 1
    Xn = (X - media) / desv
    w, b = np.zeros(X.shape[1]), 0.0
    for _ in range(pasos):
        p = _sigmoide(Xn @ w + b)
        error = p - y
        w -= tasa * (Xn.T @ error / len(y) + l2 * w)
        w = np.maximum(w, 0)   # restricción de monotonía: más fallas nunca pueden bajar el riesgo
        b -= tasa * error.mean()
    p = _sigmoide(Xn @ w + b)
    exactitud = float(((p >= 0.5) == (y == 1)).mean())
    # Pesos en la escala original (para explicar qué pesa más)
    return {"w": w / desv, "b": b - float((w * media / desv).sum()), "exactitud": exactitud}


def calcular(cliente=None):
    """Riesgo de falla en los próximos 30 días por equipo, del más alto al más bajo."""
    filtro, args = ("where c.cliente = ? ", (cliente,)) if cliente else ("", ())
    with kb.conectar() as c:
        casos = [dict(r) for r in c.execute(
            "select c.id, c.titulo, c.estado, c.creada, "
            "(select m.contenido from mensajes m where m.conversacion_id = c.id and m.rol = 'user' order by m.id limit 1) as primera "
            f"from conversaciones c {filtro}order by c.creada", args)]
    inventario = inv.listar()

    # Agrupar casos por equipo: primero por el inventario (código o marca+modelo), si no, por marca+modelo del texto
    grupos = {}
    for k in casos:
        texto = f"{k['titulo']} {k['primera'] or ''}"
        f = _fecha(k["creada"])
        if not f:
            continue
        tipo = estadisticas.tipo_falla(texto)
        dueno = next((e for e in inventario if inv.es_del_equipo(e, texto)), None)
        if dueno:
            llave = ("inv", dueno["id"])
            nombre, codigo = f"{dueno['nombre']}", dueno["codigo"]
            detalle = " ".join(x for x in (dueno["marca"], dueno["modelo"]) if x)
        else:
            mm = web.marca_modelo(texto)
            if not mm or len(mm.split()) < 2:
                continue
            llave, nombre, codigo, detalle = ("mm", mm.lower()), mm, "", ""
        g = grupos.setdefault(llave, {"nombre": nombre, "codigo": codigo, "detalle": detalle, "eventos": [], "abiertos": 0,
                                      "equipo_id": dueno["id"] if dueno else None})
        g["eventos"].append((f, tipo))
        g["abiertos"] += k["estado"] != "resuelta"
    # Equipos del inventario sin casos también aparecen (riesgo bajo)
    for e in inventario:
        grupos.setdefault(("inv", e["id"]), {"nombre": e["nombre"], "codigo": e["codigo"], "detalle": " ".join(x for x in (e["marca"], e["modelo"]) if x),
                                             "eventos": [], "abiertos": 0, "equipo_id": e["id"]})

    ahora = kb._ahora_dt().replace(tzinfo=None)
    # Ejemplos de entrenamiento: cortes semanales del pasado con 30 días de futuro conocido
    X, y = [], []
    for g in grupos.values():
        ev = sorted(g["eventos"])
        if not ev:
            continue
        t = ev[0][0] + datetime.timedelta(days=7)
        while t <= ahora - datetime.timedelta(days=DIAS_FUTURO):
            X.append(_caracteristicas(ev, t))
            y.append(1.0 if any(t <= f < t + datetime.timedelta(days=DIAS_FUTURO) for f, _ in ev) else 0.0)
            t += datetime.timedelta(days=7)
    X, y = np.array(X), np.array(y)
    positivos = int(y.sum()) if len(y) else 0
    if len(y) >= 30 and positivos >= 5 and len(y) - positivos >= 5:
        m = _entrenar(X, y)
        w, b = m["w"], m["b"]
        modelo = {"tipo": "entrenado", "ejemplos": len(y), "positivos": positivos, "exactitud": round(m["exactitud"] * 100),
                  "descripcion": f"Regresión logística entrenada con {len(y)} ejemplos del historial ({positivos} con falla). "
                                 f"Acierta el {round(m['exactitud'] * 100)} % de los ejemplos de entrenamiento."}
    else:
        w, b = PESOS_INICIALES, SESGO_INICIAL
        modelo = {"tipo": "inicial", "ejemplos": len(y), "positivos": positivos, "exactitud": None,
                  "descripcion": "Modelo inicial con pesos fijos: todavía no hay suficiente historial (se necesitan unas semanas de "
                                 "casos). Cuando lo haya, la app entrena sola una regresión logística con tus datos."}
    modelo["pesos"] = [{"nombre": n, "peso": round(float(p), 2)} for n, p in zip(NOMBRES, w)]

    salida = []
    for g in grupos.values():
        ev = sorted(g["eventos"])
        x = np.array(_caracteristicas(ev, ahora + datetime.timedelta(seconds=1)))
        p = float(_sigmoide(x @ w + b))
        if x[1] == 0:
            p = min(p, 0.08)   # sin fallas en 90 días: el equipo está bien, sea cual sea el sesgo del modelo
        contrib = x * w
        factores = []
        if x[0]:
            factores.append(f"{int(x[0])} falla{'s' if x[0] != 1 else ''} en los últimos 30 días")
        if x[1] > x[0]:
            factores.append(f"{int(x[1])} en los últimos 90 días")
        if x[2]:
            factores.append("falló hace menos de 2 semanas")
        if x[3]:
            tipo = Counter(k for f, k in ev if (ahora - f).days < 90).most_common(1)[0][0]
            factores.append("se repite la misma falla" + (f" ({tipo.lower()})" if tipo != "Otra" else ""))
        if g["abiertos"]:
            factores.append(f"{g['abiertos']} caso{'s' if g['abiertos'] != 1 else ''} sin resolver")
        nivel = "alto" if p >= 0.6 else "medio" if p >= 0.3 else "bajo"
        rec = {"alto": "Programa una inspección esta semana y revisa la causa raíz de las fallas repetidas.",
               "medio": "Inclúyelo en la próxima ronda de mantenimiento preventivo.",
               "bajo": "Sigue con el mantenimiento normal."}[nivel]
        salida.append({"nombre": g["nombre"], "codigo": g["codigo"], "detalle": g["detalle"], "equipo_id": g["equipo_id"],
                       "riesgo": round(p * 100), "nivel": nivel, "factores": factores or ["sin fallas recientes"],
                       "principal": NOMBRES[int(np.argmax(contrib))] if contrib.max() > 0 else "", "recomendacion": rec,
                       "casos": len(ev)})
    salida.sort(key=lambda s: (-s["riesgo"], s["nombre"]))
    return {"modelo": modelo, "equipos": salida}


def de_equipo(eid, cliente=None):
    return next((e for e in calcular(cliente)["equipos"] if e["equipo_id"] == eid), None)
