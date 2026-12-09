"""Base de datos del Asistente: manuales en fragmentos, páginas web, conversaciones, imágenes y hojas.

- En la PC (modo local) usa SQLite: el archivo asistente.db.
- En la nube usa PostgreSQL si existe la variable DATABASE_URL (por ejemplo, la de Supabase o Neon).
"""
import datetime
import hashlib
import io
import json
import math
import os
import pathlib
import re
import sqlite3
import threading
import time
import unicodedata
import uuid

DB_PATH = pathlib.Path(__file__).with_name("asistente.db")
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
PG = DATABASE_URL.startswith(("postgres://", "postgresql://"))
ZONA = os.environ.get("ZONA_HORARIA", "").strip()

ESQUEMA = """
create table if not exists documentos (
  id ID_AUTO,
  titulo text not null,
  fuente text not null unique,
  tipo text not null default 'manual',      -- manual | web
  equipo text,                              -- variador | motor | general
  hash text,
  creado text not null default current_timestamp
);
create table if not exists fragmentos (
  id ID_AUTO,
  documento_id integer not null references documentos(id) on delete cascade,
  pagina integer,
  codigo text,
  contenido text not null
);
create index if not exists fragmentos_doc on fragmentos(documento_id);
create table if not exists conversaciones (
  id text primary key,
  cliente text not null,
  titulo text not null,
  estado text not null default 'abierta',   -- abierta | resuelta
  creada text not null default current_timestamp,
  actualizada text not null default current_timestamp
);
create index if not exists conv_cliente on conversaciones(cliente, actualizada);
create table if not exists mensajes (
  id ID_AUTO,
  conversacion_id text not null references conversaciones(id) on delete cascade,
  rol text not null,                        -- user | assistant
  contenido text not null,
  fuentes text,
  imagen text,
  contexto text,
  creado text not null default current_timestamp
);
create index if not exists mensajes_conv on mensajes(conversacion_id, id);
create table if not exists hojas (
  id text primary key,
  numero text not null,
  conversacion_id text not null,
  cliente text not null,
  normas text not null,
  datos text not null,
  creado text not null
);
create table if not exists imagenes (
  nombre text primary key,
  tipo text not null,
  datos BINARIO not null,
  creado text not null
);
"""

_lock = threading.Lock()


# ---------- Conexión (SQLite o PostgreSQL) ----------
class Fila(dict):
    """Fila que se puede leer por nombre (fila["id"]) o por posición (fila[0]), igual en SQLite y PostgreSQL."""
    __slots__ = ("_v",)

    def __init__(self, nombres, valores):
        super().__init__(zip(nombres, valores))
        self._v = tuple(valores)

    def __getitem__(self, k):
        return self._v[k] if isinstance(k, int) else super().__getitem__(k)


def _fabrica_filas(cursor):
    nombres = [d.name for d in cursor.description] if cursor.description else []
    return lambda valores: Fila(nombres, valores)


class _Cursor:
    def __init__(self, cur):
        self._c = cur

    def fetchone(self):
        return self._c.fetchone()

    def fetchall(self):
        return self._c.fetchall()

    def __iter__(self):
        return iter(self._c.fetchall() if self._c.description else [])


class _ConexionPG:
    """Envuelve una conexión de psycopg para usar la misma sintaxis que SQLite (parámetros con ?)."""

    def __init__(self, pool):
        self._pool, self._c = pool, None

    def __enter__(self):
        self._c = self._pool.getconn()
        self._c.row_factory = _fabrica_filas
        return self

    def __exit__(self, tipo, valor, tb):
        try:
            if tipo is None:
                self._c.commit()
            else:
                self._c.rollback()
        finally:
            self._pool.putconn(self._c)
        return False

    @staticmethod
    def _sql(sql):
        return sql.replace("%", "%%").replace("?", "%s")

    def execute(self, sql, params=()):
        cur = self._c.cursor()
        if params:
            cur.execute(self._sql(sql), tuple(params))
        else:
            cur.execute(sql)
        return _Cursor(cur)

    def executemany(self, sql, filas):
        with self._c.cursor() as cur:
            cur.executemany(self._sql(sql), [tuple(f) for f in filas])

    def executescript(self, script):
        with self._c.cursor() as cur:
            for orden in script.split(";"):
                if orden.strip():
                    cur.execute(orden)


_pool = None
if PG:
    import psycopg
    from psycopg_pool import ConnectionPool

    ERRORES_INTEGRIDAD = (sqlite3.IntegrityError, psycopg.errors.IntegrityError)
else:
    ERRORES_INTEGRIDAD = (sqlite3.IntegrityError,)


def _pool_pg():
    global _pool
    if _pool is None:
        url = DATABASE_URL.replace("postgres://", "postgresql://", 1)
        _pool = ConnectionPool(url, min_size=1, max_size=6, timeout=30, open=True,
                               kwargs={"prepare_threshold": None, "connect_timeout": 15})
        import atexit
        atexit.register(_pool.close)
    return _pool


def conectar():
    if PG:
        return _ConexionPG(_pool_pg())
    c = sqlite3.connect(DB_PATH, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("pragma foreign_keys = on")
    return c


def esquema(texto):
    """Ajusta el SQL de creación de tablas al motor de base de datos."""
    if PG:
        return (texto.replace("ID_AUTO", "serial primary key").replace("BINARIO", "bytea")
                .replace(" real ", " double precision ").replace(" collate nocase", ""))
    return texto.replace("ID_AUTO", "integer primary key").replace("BINARIO", "blob")


def iniciar():
    with conectar() as c:
        if not PG:
            c.execute("pragma journal_mode = wal")
        c.executescript(esquema(ESQUEMA))
        proteger_tablas(c, ["documentos", "fragmentos", "conversaciones", "mensajes", "hojas", "imagenes"])
        if not PG:
            # Columnas nuevas (imagen adjunta y análisis de la imagen) para bases creadas con versiones anteriores
            columnas = {r[1] for r in c.execute("pragma table_info(mensajes)")}
            for col in ("imagen", "contexto"):
                if col not in columnas:
                    c.execute(f"alter table mensajes add column {col} text")


def proteger_tablas(c, tablas):
    """En Supabase las tablas de 'public' se pueden leer por su API pública: se activa RLS sin políticas para cerrarla.
    La app entra como dueña de las tablas, así que a ella no le afecta."""
    if not PG:
        return
    for t in tablas:
        try:
            c.execute(f"alter table {t} enable row level security")
        except Exception:
            pass
    try:
        c.execute("select 1 from pg_roles where rolname = 'anon'")
        c.execute(f"revoke all on {', '.join(tablas)} from anon, authenticated")
    except Exception:
        pass


def motor():
    return "PostgreSQL" if PG else "SQLite"


# ---------- Texto ----------
def normalizar(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(ch for ch in t if unicodedata.category(ch) != "Mn")


def recortar(txt, n):
    """Corta en un espacio o salto de línea para no dejar palabras a medias."""
    if len(txt) <= n:
        return txt
    corte = txt[:n]
    i = max(corte.rfind("\n"), corte.rfind(" "))
    return (corte[:i] if i > n * 0.6 else corte).rstrip() + " …"


VACIAS = set(normalizar(
    "de la el en y con que los las por una del falla error no se es al un lo su si para como pero mas muy ya "
    "me mi mis le les nos este esta esto estos estas ese esa eso tiene tengo hay sale salio cuando donde porque "
    "hace hago tambien sin sobre entre desde hasta cual cuales algo nada todo todos otra otro problema ayuda "
    "favor buenas buenos hola dias tardes noches gracias tiene equipo mucho mucha poco bien mal"
).split())

SINONIMOS = {
    "sobrecal": ["calent", "calient"], "calient": ["calent"], "calent": ["calient"],
    "vibra": ["vibrac"], "ruid": ["ruido"], "arranc": ["arranque"], "subtens": ["baja tension"],
    "sobretens": ["alta tension"], "sobrecorr": ["sobreintensidad"],
}


def terminos(texto):
    """Raíces de búsqueda (sin acentos) y posibles códigos de falla del texto del usuario."""
    raices, codigos = [], []
    for w in re.findall(r"[0-9A-Za-zÁÉÍÓÚÑÜáéíóúñü]{2,}", texto):
        n = normalizar(w)
        if n in VACIAS:
            continue
        if 2 <= len(w) <= 6 and (w.isupper() or any(ch.isdigit() for ch in w)):
            codigos.append(w.upper())
        if len(n) >= 3:
            raiz = n if len(n) <= 5 else n[:max(5, len(n) - 3)]
            raices.append(raiz)
            for ini, extra in SINONIMOS.items():
                if n.startswith(ini):
                    raices += extra
    if len(re.findall(r"[A-Za-z]{2,6}\b", texto)) and not codigos:
        # códigos escritos en minúscula (ej. "usf"): se prueban las palabras cortas
        codigos = [w.upper() for w in re.findall(r"\b[A-Za-z]{2,4}\d{0,2}\b", texto) if normalizar(w) not in VACIAS]
    return list(dict.fromkeys(raices))[:16], list(dict.fromkeys(codigos))[:12]


# ---------- Carga de manuales ----------
TITULO_FALLA = re.compile(r"(?m)^\[[^\]\n]+\][ \t]*(\S+)[ \t]*$")  # "[Nombre] CODIGO"


def colapsar(codigo):
    """Algunos PDF dibujan letras dobles (UUSSFF): se vuelven a juntar (USF)."""
    if len(codigo) >= 4 and len(codigo) % 2 == 0 and codigo[0::2] == codigo[1::2]:
        return codigo[0::2]
    return codigo


def trocear(texto, n=1200):
    piezas, actual = [], ""
    for linea in texto.splitlines():
        if len(actual) + len(linea) + 1 > n and actual:
            piezas.append(actual.strip())
            actual = ""
        actual += linea + "\n"
    if actual.strip():
        piezas.append(actual.strip())
    return [p for p in piezas if len(p) > 40]


def extraer_pdf(datos: bytes):
    import pdfplumber

    import gc

    paginas = []
    with pdfplumber.open(io.BytesIO(datos)) as pdf:
        for i, p in enumerate(pdf.pages):
            try:
                txt = p.dedupe_chars(tolerance=1).extract_text(x_tolerance=1.5) or ""
            except Exception:
                txt = p.extract_text() or ""
            finally:
                p.close()   # libera la memoria de la página (manuales de cientos de páginas en un servidor de 512 MB)
            paginas.append((i + 1, txt.replace("\x00", "").strip()))
            if i % 25 == 24:
                gc.collect()
    gc.collect()
    return paginas


def fragmentar(paginas):
    """Cada falla '[Nombre] CODIGO' queda como fragmento propio con su código; el resto va en trozos."""
    filas = []
    for idx, (n, txt) in enumerate(paginas):
        marcas = list(TITULO_FALLA.finditer(txt))
        inicio = marcas[0].start() if marcas else len(txt)
        for trozo in trocear(txt[:inicio]):
            filas.append((n, None, trozo))
        for k, m in enumerate(marcas):
            fin = marcas[k + 1].start() if k + 1 < len(marcas) else len(txt)
            entrada = txt[m.start():fin]
            if k + 1 == len(marcas) and idx + 1 < len(paginas):  # la entrada sigue en la página siguiente
                sig = paginas[idx + 1][1]
                m2 = TITULO_FALLA.search(sig)
                entrada += "\n" + (sig[:m2.start()] if m2 else sig[:1500])
            codigo = colapsar(m.group(1))
            for trozo in (trocear(entrada, 2400) or [entrada.strip()]):
                filas.append((n, codigo, trozo))
    return filas


def guardar_documento(titulo, fuente, tipo, equipo, contenido_hash, filas):
    """Guarda (o reemplaza) un documento con sus fragmentos. Devuelve cuántos fragmentos guardó (0 si no cambió)."""
    with _lock, conectar() as c:
        fila = c.execute("select id, hash from documentos where fuente = ?", (fuente,)).fetchone()
        if fila and fila["hash"] == contenido_hash:
            return 0
        if fila:
            c.execute("delete from documentos where id = ?", (fila["id"],))
        doc = c.execute(
            "insert into documentos (titulo, fuente, tipo, equipo, hash, creado) values (?,?,?,?,?,?) returning id",
            (titulo, fuente, tipo, equipo, contenido_hash, ahora()),
        ).fetchone()[0]
        c.executemany(
            "insert into fragmentos (documento_id, pagina, codigo, contenido) values (?,?,?,?)",
            [(doc, p, cod, t) for p, cod, t in filas],
        )
    _cache["firma"] = None
    return len(filas)


def cargar_pdf(ruta, equipo=None, titulo=None):
    datos = pathlib.Path(ruta).read_bytes()
    h = hashlib.sha256(datos).hexdigest()
    nombre = pathlib.Path(ruta).name
    with conectar() as c:
        previo = c.execute("select hash from documentos where fuente = ?", (nombre,)).fetchone()
    if previo and previo["hash"] == h:
        return 0
    return guardar_documento(titulo or pathlib.Path(ruta).stem, nombre, "manual", equipo, h, fragmentar(extraer_pdf(datos)))


def guardar_web(titulo, url, texto):
    h = hashlib.sha256(texto.encode("utf-8")).hexdigest()
    return guardar_documento(titulo or url, url, "web", "general", h, [(None, None, t) for t in trocear(texto)])


# ---------- Búsqueda ----------
_cache = {"firma": None, "frags": []}


def _fragmentos():
    with conectar() as c:
        r = c.execute("select count(*), coalesce(max(id), 0) from fragmentos").fetchone()
        firma = (r[0], r[1])
        if firma != _cache["firma"]:
            filas = c.execute(
                "select f.id, f.pagina, f.codigo, f.contenido, d.titulo, d.fuente, d.tipo, d.equipo "
                "from fragmentos f join documentos d on d.id = f.documento_id"
            ).fetchall()
            _cache["frags"] = [dict(r) | {"norm": normalizar(r["contenido"])} for r in filas]
            _cache["firma"] = firma
    return _cache["frags"]


def buscar(texto, k=5, tipo=None):
    """Fragmentos más útiles para el texto. Primero las entradas exactas de códigos de falla."""
    raices, codigos = terminos(texto)
    if not raices and not codigos:
        return []
    frags = [f for f in _fragmentos() if not tipo or f["tipo"] == tipo]
    if not frags:
        return []
    total = len(frags)
    df = {r: sum(1 for f in frags if r in f["norm"]) for r in raices}
    resultados = []
    for f in frags:
        puntos = 0.0
        if f["codigo"] and f["codigo"].upper() in codigos:
            puntos += 100
        for r in raices:
            n = f["norm"].count(r)
            if n:
                puntos += min(n, 3) * math.log(1 + total / (1 + df[r]))
        for cod in codigos:
            if re.search(rf"(?<![a-z0-9]){re.escape(cod.lower())}(?![a-z0-9])", f["norm"]):
                puntos += 2
        if puntos > 0:
            resultados.append((puntos, f))
    resultados.sort(key=lambda x: x[0], reverse=True)
    salida, vistos = [], set()
    for puntos, f in resultados:
        clave = (f["fuente"], f["pagina"], f["codigo"])
        if clave in vistos:
            continue
        vistos.add(clave)
        salida.append({k2: v for k2, v in f.items() if k2 != "norm"} | {"puntaje": round(puntos, 2)})
        if len(salida) >= k:
            break
    return salida


def manuales():
    """Manuales cargados, con su tipo de equipo y cuántos fragmentos tienen."""
    with conectar() as c:
        return [dict(r) for r in c.execute(
            "select d.fuente, d.titulo, d.equipo, d.creado, count(f.id) as fragmentos "
            "from documentos d left join fragmentos f on f.documento_id = d.id "
            "where d.tipo = 'manual' group by d.id, d.fuente, d.titulo, d.equipo, d.creado order by d.equipo, d.titulo")]


def borrar_documento(fuente):
    with _lock, conectar() as c:
        c.execute("delete from documentos where fuente = ?", (fuente,))
    _cache["firma"] = None


def resumen():
    with conectar() as c:
        docs = c.execute("select tipo, count(*) n from documentos group by tipo").fetchall()
        frags = c.execute("select count(*) n from fragmentos").fetchone()["n"]
    return {"documentos": {d["tipo"]: d["n"] for d in docs}, "fragmentos": frags}


# ---------- Conversaciones ----------
def _ahora_dt():
    if ZONA:
        try:
            from zoneinfo import ZoneInfo
            return datetime.datetime.now(ZoneInfo(ZONA))
        except Exception:
            pass
    return datetime.datetime.now()


def ahora():
    """Fecha y hora local (en la nube se usa la zona de ZONA_HORARIA, por ejemplo America/Tegucigalpa)."""
    return _ahora_dt().strftime("%Y-%m-%d %H:%M:%S")


def crear_conversacion(cliente, titulo):
    cid = uuid.uuid4().hex
    with conectar() as c:
        c.execute("insert into conversaciones (id, cliente, titulo, creada, actualizada) values (?,?,?,?,?)",
                  (cid, cliente, titulo[:80], ahora(), ahora()))
    return cid


def conversacion(cid, cliente):
    with conectar() as c:
        r = c.execute("select * from conversaciones where id = ? and cliente = ?", (cid, cliente)).fetchone()
    return dict(r) if r else None


def listar(cliente):
    with conectar() as c:
        return [dict(r) for r in c.execute(
            "select id, titulo, estado, actualizada from conversaciones where cliente = ? order by actualizada desc limit 100",
            (cliente,))]


def mensajes(cid):
    with conectar() as c:
        filas = c.execute("select rol, contenido, fuentes, imagen, contexto, creado from mensajes "
                          "where conversacion_id = ? order by id", (cid,))
        return [dict(r) | {"fuentes": json.loads(r["fuentes"]) if r["fuentes"] else []} for r in filas]


def agregar_mensaje(cid, rol, contenido, fuentes=None, imagen=None, contexto=None):
    with conectar() as c:
        c.execute("insert into mensajes (conversacion_id, rol, contenido, fuentes, imagen, contexto, creado) values (?,?,?,?,?,?,?)",
                  (cid, rol, contenido, json.dumps(fuentes, ensure_ascii=False) if fuentes else None, imagen, contexto, ahora()))
        c.execute("update conversaciones set actualizada = ? where id = ?", (ahora(), cid))


def cambiar_estado(cid, estado):
    with conectar() as c:
        c.execute("update conversaciones set estado = ?, actualizada = ? where id = ?", (estado, ahora(), cid))


def borrar(cid, cliente):
    with conectar() as c:
        c.execute("delete from conversaciones where id = ? and cliente = ?", (cid, cliente))


# ---------- Hojas de mantenimiento ----------
def crear_hoja(cid, cliente, normas, datos):
    """Guarda la hoja y le asigna un número correlativo por año: OT-2026-0001."""
    anio = ahora()[:4]
    with _lock, conectar() as c:
        n = c.execute("select count(*) from hojas where numero like ?", (f"OT-{anio}-%",)).fetchone()[0] + 1
        hid, numero = uuid.uuid4().hex, f"OT-{anio}-{n:04d}"
        c.execute("insert into hojas (id, numero, conversacion_id, cliente, normas, datos, creado) values (?,?,?,?,?,?,?)",
                  (hid, numero, cid, cliente, json.dumps(normas), json.dumps(datos, ensure_ascii=False), ahora()))
    return hid, numero


def hoja(hid):
    with conectar() as c:
        r = c.execute("select * from hojas where id = ?", (hid,)).fetchone()
    if not r:
        return None
    return dict(r) | {"normas": json.loads(r["normas"]), "datos": json.loads(r["datos"])}


def listar_hojas(cliente=None):
    """Hojas generadas (de un usuario, o todas si cliente es None), con el título del caso."""
    sql = ("select h.id, h.numero, h.normas, h.creado, h.cliente, h.datos, c.titulo, c.id as conversacion_id "
           "from hojas h left join conversaciones c on c.id = h.conversacion_id ")
    with conectar() as c:
        filas = c.execute(sql + ("where h.cliente = ? " if cliente else "") + "order by h.creado desc limit 300",
                          (cliente,) if cliente else ()).fetchall()
    salida = []
    for r in filas:
        datos = json.loads(r["datos"] or "{}")
        ia, form = datos.get("ia", {}), datos.get("form", {})
        salida.append({"id": r["id"], "numero": r["numero"], "normas": json.loads(r["normas"]), "creado": r["creado"],
                       "cliente": r["cliente"], "titulo": r["titulo"] or "(caso borrado)", "conversacion_id": r["conversacion_id"],
                       "equipo": " ".join(x for x in ((ia.get("equipo") or {}).get("marca", ""), (ia.get("equipo") or {}).get("modelo", "")) if x).strip()
                                 or (ia.get("equipo") or {}).get("tipo", ""),
                       "tipo": form.get("tipo") or ia.get("tipo_mantenimiento", ""), "tecnico": form.get("tecnico", "")})
    return salida


def panel(cliente):
    """Números para el panel de inicio de un usuario."""
    with conectar() as c:
        est = {r[0]: r[1] for r in c.execute("select estado, count(*) from conversaciones where cliente = ? group by estado", (cliente,)).fetchall()}
        n_hojas = c.execute("select count(*) from hojas where cliente = ?", (cliente,)).fetchone()[0]
        recientes = [dict(r) for r in c.execute(
            "select id, titulo, estado, actualizada from conversaciones where cliente = ? order by actualizada desc limit 6", (cliente,))]
        hoy = _ahora_dt().date()
        desde = (hoy - datetime.timedelta(days=13)).isoformat()
        dias = {r[0]: r[1] for r in c.execute(
            "select substr(creada, 1, 10) as d, count(*) from conversaciones where cliente = ? and creada >= ? group by substr(creada, 1, 10)",
            (cliente, desde)).fetchall()}
        manuales_n = c.execute("select count(*) from documentos where tipo = 'manual'").fetchone()[0]
        web_n = c.execute("select count(*) from documentos where tipo = 'web'").fetchone()[0]
    serie = []
    for i in range(13, -1, -1):
        d = (hoy - datetime.timedelta(days=i)).isoformat()
        serie.append({"dia": d, "casos": dias.get(d, 0)})
    return {"abiertos": est.get("abierta", 0), "resueltos": est.get("resuelta", 0), "hojas": n_hojas,
            "manuales": manuales_n, "paginas_web": web_n, "recientes": recientes, "actividad": serie}


def asignar_todo_a(cliente):
    """Al crear el primer administrador, los casos y hojas de la versión sin usuarios pasan a ser suyos."""
    with conectar() as c:
        c.execute("update conversaciones set cliente = ? where cliente not like 'u%'", (cliente,))
        c.execute("update hojas set cliente = ? where cliente not like 'u%'", (cliente,))


def listar_todo(cliente):
    with conectar() as c:
        return [dict(r) for r in c.execute(
            "select c.id, c.titulo, c.estado, c.creada, c.actualizada, "
            "(select count(*) from mensajes m where m.conversacion_id = c.id) as mensajes, "
            "(select count(*) from hojas h where h.conversacion_id = c.id) as hojas "
            "from conversaciones c where c.cliente = ? order by c.actualizada desc limit 500", (cliente,))]


# ---------- Imágenes (se guardan en la base para que sobrevivan en la nube) ----------
def guardar_imagen(nombre, tipo, datos):
    with conectar() as c:
        c.execute("insert into imagenes (nombre, tipo, datos, creado) values (?,?,?,?)", (nombre, tipo, datos, ahora()))


def imagen(nombre):
    with conectar() as c:
        r = c.execute("select tipo, datos from imagenes where nombre = ?", (nombre,)).fetchone()
    return (r["tipo"], bytes(r["datos"])) if r else None
