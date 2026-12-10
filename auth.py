"""Usuarios, contraseñas y sesiones del Asistente (se guardan en la misma base SQLite)."""
import hashlib
import hmac
import re
import secrets
import threading
import time

import kb

ESQUEMA = """
create table if not exists usuarios (
  id ID_AUTO,
  usuario text not null unique collate nocase,
  nombre text not null,
  cargo text not null default '',
  rol text not null default 'tecnico',        -- admin | tecnico
  sal text not null,
  hash text not null,
  activo integer not null default 1,
  debe_cambiar integer not null default 0,     -- 1 = debe cambiar la clave temporal al entrar
  creado text not null,
  ultimo_acceso text
);
create table if not exists sesiones (
  token text primary key,                       -- se guarda el hash del token, nunca el token
  usuario_id integer not null references usuarios(id) on delete cascade,
  creada text not null,
  expira real not null,
  usada real not null,
  agente text
);
create index if not exists sesiones_usuario on sesiones(usuario_id);
create unique index if not exists usuarios_unico on usuarios(lower(usuario));
"""
ITERACIONES = 240_000
DURACION_CORTA = 12 * 3600          # sin "mantener sesión": 12 horas
DURACION_LARGA = 30 * 24 * 3600     # con "mantener sesión": 30 días
ROLES = ("admin", "tecnico")
_lock = threading.Lock()


CORREO = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[a-z]{2,}$", re.I)


def iniciar():
    with kb.conectar() as c:
        c.executescript(kb.esquema(ESQUEMA))
    # Migración: correo electrónico (para entrar y para crear cuenta uno mismo). En su propia transacción,
    # porque en PostgreSQL un error deja la transacción anulada.
    try:
        with kb.conectar() as c:
            c.execute("select correo from usuarios limit 1")
    except Exception:
        with kb.conectar() as c:
            c.execute("alter table usuarios add column correo text not null default ''")
    with kb.conectar() as c:
        c.execute("create unique index if not exists usuarios_correo on usuarios(lower(correo)) where correo <> ''")
        c.execute("create table if not exists ajustes_app (clave text primary key, valor text not null)")
        kb.proteger_tablas(c, ["usuarios", "sesiones", "ajustes_app"])
        c.execute("delete from sesiones where expira < ?", (time.time(),))


def _hash(clave, sal):
    return hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), bytes.fromhex(sal), ITERACIONES).hex()


def _token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def validar_clave(clave):
    if len(clave) < 8:
        return "La contraseña debe tener al menos 8 caracteres."
    if clave.isdigit() or clave.isalpha():
        return "Usa letras y números en la contraseña."
    return None


def validar_usuario(usuario):
    if not (3 <= len(usuario) <= 32) or not all(ch.isalnum() or ch in "._-" for ch in usuario):
        return "El usuario debe tener de 3 a 32 letras, números, punto, guion o guion bajo (sin espacios)."
    return None


def publico(fila):
    if not fila:
        return None
    d = dict(fila)
    return {k: d.get(k) for k in ("id", "usuario", "correo", "nombre", "cargo", "rol", "activo", "debe_cambiar", "creado", "ultimo_acceso")}


def hay_usuarios():
    with kb.conectar() as c:
        return c.execute("select count(*) from usuarios").fetchone()[0] > 0


def crear_usuario(usuario, nombre, clave, rol="tecnico", cargo="", debe_cambiar=False):
    usuario, nombre, cargo = usuario.strip(), " ".join(nombre.split())[:60], " ".join(cargo.split())[:60]
    if (e := validar_usuario(usuario)) or (e := validar_clave(clave)):
        raise ValueError(e)
    if not nombre:
        raise ValueError("Escribe el nombre de la persona.")
    if rol not in ROLES:
        raise ValueError("Rol no válido.")
    sal = secrets.token_hex(16)
    try:
        with kb.conectar() as c:
            return c.execute("insert into usuarios (usuario, nombre, cargo, rol, sal, hash, debe_cambiar, creado) "
                             "values (?,?,?,?,?,?,?,?) returning id",
                             (usuario, nombre, cargo, rol, sal, _hash(clave, sal), int(debe_cambiar), kb.ahora())).fetchone()[0]
    except kb.ERRORES_INTEGRIDAD:
        raise ValueError("Ese nombre de usuario ya existe.")


def verificar(usuario, clave):
    """Entra con el nombre de usuario o con el correo."""
    with kb.conectar() as c:
        u = c.execute("select * from usuarios where lower(usuario) = lower(?) or (correo <> '' and lower(correo) = lower(?))",
                      (usuario.strip(), usuario.strip())).fetchone()
    if not u:
        _hash(clave, "00" * 16)  # mismo tiempo de respuesta exista o no el usuario
        return None
    if not hmac.compare_digest(_hash(clave, u["sal"]), u["hash"]):
        return None
    return u


def validar_correo(correo):
    return None if CORREO.match(correo or "") else "Escribe un correo válido, por ejemplo nombre@gmail.com."


def registro_abierto():
    with kb.conectar() as c:
        f = c.execute("select valor from ajustes_app where clave = 'registro'").fetchone()
    return (f[0] if f else "1") == "1"


def poner_registro(abierto):
    with kb.conectar() as c:
        c.execute("delete from ajustes_app where clave = 'registro'")
        c.execute("insert into ajustes_app (clave, valor) values ('registro', ?)", ("1" if abierto else "0",))


def registrar(nombre, correo, clave, cargo=""):
    """Cuenta nueva de técnico creada por la misma persona. El nombre de usuario sale del correo."""
    correo = (correo or "").strip().lower()
    if e := validar_correo(correo):
        raise ValueError(e)
    base = re.sub(r"[^a-z0-9._-]", "", correo.split("@")[0].lower())[:28] or "tecnico"
    base = base if len(base) >= 3 else base + "123"
    with kb.conectar() as c:
        if c.execute("select 1 from usuarios where lower(correo) = ?", (correo,)).fetchone():
            raise ValueError("Ya hay una cuenta con ese correo. Inicia sesión.")
        usados = {r[0].lower() for r in c.execute("select usuario from usuarios where lower(usuario) like ?", (base + "%",))}
    usuario, n = base, 2
    while usuario.lower() in usados:
        usuario, n = f"{base}{n}", n + 1
    uid = crear_usuario(usuario, nombre, clave, rol="tecnico", cargo=cargo)
    with kb.conectar() as c:
        c.execute("update usuarios set correo = ? where id = ?", (correo, uid))
    return uid


_registros = {}


def registro_permitido(ip):
    """Máximo 5 cuentas nuevas por hora desde la misma conexión (evita que llenen la base)."""
    ahora = time.time()
    lista = [t for t in _registros.get(ip, []) if ahora - t < 3600]
    _registros[ip] = lista
    if len(lista) >= 5:
        return False
    lista.append(ahora)
    return True


def crear_sesion(usuario_id, recordar, agente=""):
    token = secrets.token_urlsafe(32)
    ahora = time.time()
    with kb.conectar() as c:
        c.execute("insert into sesiones (token, usuario_id, creada, expira, usada, agente) values (?,?,?,?,?,?)",
                  (_token_hash(token), usuario_id, kb.ahora(), ahora + (DURACION_LARGA if recordar else DURACION_CORTA), ahora, agente[:200]))
        c.execute("update usuarios set ultimo_acceso = ? where id = ?", (kb.ahora(), usuario_id))
    return token


def usuario_de_sesion(token):
    if not token:
        return None
    th, ahora = _token_hash(token), time.time()
    with kb.conectar() as c:
        fila = c.execute("select u.*, s.usada, s.expira from sesiones s join usuarios u on u.id = s.usuario_id "
                         "where s.token = ? and s.expira > ? and u.activo = 1", (th, ahora)).fetchone()
        if fila and ahora - fila["usada"] > 60:
            c.execute("update sesiones set usada = ? where token = ?", (ahora, th))
            c.execute("update usuarios set ultimo_acceso = ? where id = ?", (kb.ahora(), fila["id"]))
    return publico(fila)


def cerrar_sesion(token):
    if token:
        with kb.conectar() as c:
            c.execute("delete from sesiones where token = ?", (_token_hash(token),))


def cerrar_sesiones_de(usuario_id, excepto=None):
    with kb.conectar() as c:
        if excepto:
            c.execute("delete from sesiones where usuario_id = ? and token != ?", (usuario_id, _token_hash(excepto)))
        else:
            c.execute("delete from sesiones where usuario_id = ?", (usuario_id,))


def obtener(usuario_id):
    with kb.conectar() as c:
        return publico(c.execute("select * from usuarios where id = ?", (usuario_id,)).fetchone())


def listar():
    with kb.conectar() as c:
        filas = c.execute("select * from usuarios order by rol, nombre").fetchall()
        casos = {r[0]: r[1] for r in c.execute("select cliente, count(*) from conversaciones group by cliente").fetchall()}
    return [publico(f) | {"casos": casos.get(f"u{f['id']}", 0)} for f in filas]


def admins_activos(excepto=None):
    with kb.conectar() as c:
        return c.execute("select count(*) from usuarios where rol = 'admin' and activo = 1 and id != ?", (excepto or 0,)).fetchone()[0]


def actualizar(usuario_id, **campos):
    permitidos = {k: v for k, v in campos.items() if k in ("nombre", "cargo", "rol", "activo", "correo") and v is not None}
    if "correo" in permitidos:
        permitidos["correo"] = str(permitidos["correo"]).strip().lower()
        if permitidos["correo"] and (e := validar_correo(permitidos["correo"])):
            raise ValueError(e)
    if "nombre" in permitidos:
        permitidos["nombre"] = " ".join(str(permitidos["nombre"]).split())[:60]
        if not permitidos["nombre"]:
            raise ValueError("El nombre no puede quedar vacío.")
    if "cargo" in permitidos:
        permitidos["cargo"] = " ".join(str(permitidos["cargo"]).split())[:60]
    if "rol" in permitidos and permitidos["rol"] not in ROLES:
        raise ValueError("Rol no válido.")
    if "activo" in permitidos:
        permitidos["activo"] = 1 if permitidos["activo"] else 0
    if not permitidos:
        return
    try:
        with _lock, kb.conectar() as c:
            c.execute(f"update usuarios set {', '.join(k + ' = ?' for k in permitidos)} where id = ?", (*permitidos.values(), usuario_id))
    except kb.ERRORES_INTEGRIDAD:
        raise ValueError("Ese correo ya lo usa otra cuenta.")
    if permitidos.get("activo") == 0:
        cerrar_sesiones_de(usuario_id)


def poner_clave(usuario_id, clave, debe_cambiar=False):
    if e := validar_clave(clave):
        raise ValueError(e)
    sal = secrets.token_hex(16)
    with kb.conectar() as c:
        c.execute("update usuarios set sal = ?, hash = ?, debe_cambiar = ? where id = ?", (sal, _hash(clave, sal), int(debe_cambiar), usuario_id))


def borrar(usuario_id):
    with kb.conectar() as c:
        c.execute("delete from usuarios where id = ?", (usuario_id,))


def clave_correcta(usuario_id, clave):
    with kb.conectar() as c:
        u = c.execute("select sal, hash from usuarios where id = ?", (usuario_id,)).fetchone()
    return bool(u) and hmac.compare_digest(_hash(clave, u["sal"]), u["hash"])


# ---------- Freno a los intentos de adivinar contraseñas ----------
_fallos = {}


def bloqueado(ip):
    ahora = time.time()
    lista = [t for t in _fallos.get(ip, []) if ahora - t < 600]
    _fallos[ip] = lista
    return len(lista) >= 6


def fallo(ip):
    _fallos.setdefault(ip, []).append(time.time())


def limpiar_fallos(ip):
    _fallos.pop(ip, None)
