"""Inventario de equipos de la planta (variadores, motores…) con código QR para pegar en cada equipo."""
import io
import re

import kb
import web

ESQUEMA = """
create table if not exists equipos (
  id ID_AUTO,
  codigo text not null,
  nombre text not null,
  tipo text not null default 'Variador de frecuencia',
  marca text not null default '',
  modelo text not null default '',
  ubicacion text not null default '',
  potencia text not null default '',
  serie text not null default '',
  notas text not null default '',
  creado text not null,
  creado_por text not null default ''
);
create unique index if not exists equipos_codigo on equipos(lower(codigo));
"""
TIPOS = ["Variador de frecuencia", "Motor eléctrico", "Arrancador suave", "Servomotor", "Otro"]
CAMPOS = ["codigo", "nombre", "tipo", "marca", "modelo", "ubicacion", "potencia", "serie", "notas"]


def iniciar():
    with kb.conectar() as c:
        c.executescript(kb.esquema(ESQUEMA))
        kb.proteger_tablas(c, ["equipos"])


def limpiar(datos):
    d = {k: " ".join(str(datos.get(k) or "").split())[:200 if k == "notas" else 80] for k in CAMPOS}
    d["codigo"] = re.sub(r"\s+", "-", d["codigo"].upper())
    if d["codigo"] and not re.fullmatch(r"[A-Z0-9][A-Z0-9._-]{0,23}", d["codigo"]):
        raise ValueError("El código solo puede llevar letras, números y guiones, por ejemplo M-04 o VFD-12.")
    if not d["nombre"]:
        raise ValueError("Ponle un nombre al equipo, por ejemplo «Motor de la banda 2».")
    if d["tipo"] not in TIPOS:
        d["tipo"] = "Otro"
    return d


def listar():
    with kb.conectar() as c:
        return [dict(r) for r in c.execute("select * from equipos order by codigo")]


def obtener(eid):
    with kb.conectar() as c:
        r = c.execute("select * from equipos where id = ?", (eid,)).fetchone()
    return dict(r) if r else None


PREFIJOS = {"Variador de frecuencia": "VFD", "Motor eléctrico": "MOT", "Arrancador suave": "ARR", "Servomotor": "SRV", "Otro": "EQ"}


def codigo_libre(tipo):
    """Siguiente código libre para el tipo: VFD-01, VFD-02… (el técnico no tiene que inventarlo)."""
    pref = PREFIJOS.get(tipo, "EQ")
    usados = {e["codigo"].upper() for e in listar()}
    n = 1
    while f"{pref}-{n:02d}" in usados:
        n += 1
    return f"{pref}-{n:02d}"


def crear(datos, autor):
    d = limpiar(datos)
    if not d["codigo"]:
        d["codigo"] = codigo_libre(d["tipo"])
    with kb.conectar() as c:
        try:
            r = c.execute("insert into equipos (codigo, nombre, tipo, marca, modelo, ubicacion, potencia, serie, notas, creado, creado_por) "
                          "values (?,?,?,?,?,?,?,?,?,?,?) returning id",
                          (*[d[k] for k in CAMPOS], kb.ahora(), autor)).fetchone()
        except kb.ERRORES_INTEGRIDAD:
            raise ValueError(f"Ya existe un equipo con el código {d['codigo']}.")
    return r[0]


def actualizar(eid, datos):
    d = limpiar(datos)
    if not d["codigo"]:
        d["codigo"] = (obtener(eid) or {}).get("codigo") or codigo_libre(d["tipo"])
    with kb.conectar() as c:
        try:
            c.execute("update equipos set " + ", ".join(f"{k} = ?" for k in CAMPOS) + " where id = ?", (*[d[k] for k in CAMPOS], eid))
        except kb.ERRORES_INTEGRIDAD:
            raise ValueError(f"Ya existe un equipo con el código {d['codigo']}.")


def borrar(eid):
    with kb.conectar() as c:
        c.execute("delete from equipos where id = ?", (eid,))


def clave(equipo):
    """Cómo se reconoce este equipo en los casos: su marca y modelo normalizados (igual que en las estadísticas)."""
    return web.marca_modelo(f"{equipo.get('marca', '')} {equipo.get('modelo', '')}")


def es_del_equipo(equipo, texto):
    """¿El caso habla de este equipo? Por su código (M-04) o por su marca y modelo."""
    t = texto or ""
    if re.search(rf"(?<![A-Z0-9-]){re.escape(equipo['codigo'])}(?![A-Z0-9])", t, re.I):
        return True
    k = clave(equipo)
    return bool(k) and len(k.split()) > 1 and web.marca_modelo(t).lower() == k.lower()


def casos_de(equipo, cliente=None):
    """Casos (de todos o de un usuario) que mencionan el equipo, del más nuevo al más viejo."""
    filtro, args = ("where c.cliente = ? ", (cliente,)) if cliente else ("", ())
    with kb.conectar() as c:
        filas = [dict(r) for r in c.execute(
            "select c.id, c.titulo, c.estado, c.creada, c.actualizada, "
            "(select m.contenido from mensajes m where m.conversacion_id = c.id and m.rol = 'user' order by m.id limit 1) as primera "
            f"from conversaciones c {filtro}order by c.creada desc limit 2000", args)]
    return [f for f in filas if es_del_equipo(equipo, f"{f['titulo']} {f['primera'] or ''}")]


def qr_svg(texto):
    import segno
    buf = io.BytesIO()
    segno.make(texto, error="m").save(buf, kind="svg", scale=8, border=2, dark="#000", light="#fff", xmldecl=False, svgns=True)
    return buf.getvalue()
