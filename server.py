"""Servidor de Volta IA: usuarios, chat con IA (Ollama en la PC o Groq en la nube), imágenes, voz, manuales, hojas y web.
Ejecutar en la PC:   python -m uvicorn server:app --port 8000
En la nube (Docker): uvicorn server:app --host 0.0.0.0 --port $PORT
"""
import base64
import concurrent.futures as cf
import json
import os
import pathlib
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid

import requests
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response, StreamingResponse
from pydantic import BaseModel

import auth
import hoja as hojas
import equipos
import estadisticas
import ia
import placa
import prediccion
import kb
import web

RAIZ = pathlib.Path(__file__).parent
CONFIG = {
    "modelo": "llama3.1:8b",          # modelo que redacta las respuestas
    "modelo_vision": "gemma3:4b",     # modelo que mira las fotos
    "modelo_voz": "small",            # modelo de Whisper que pasa la voz a texto
    "ollama_url": "http://localhost:11434",
    "num_ctx": 8192,
    "nombre_app": "Volta IA",         # nombre que se muestra en la app
    "api_key": "",                    # clave de Groq: si se pone, la IA corre en la nube en vez de Ollama
}
try:
    CONFIG.update(json.loads((RAIZ / "config.json").read_text(encoding="utf-8")))
except Exception:
    pass
CONFIG["nombre_app"] = os.environ.get("NOMBRE_APP", "").strip() or CONFIG["nombre_app"]
ia.configurar(CONFIG)
IMAGENES = RAIZ / "imagenes"   # fotos guardadas por versiones anteriores (las nuevas van a la base)
MANUALES = RAIZ / "manuales"

kb.iniciar()
auth.iniciar()
equipos.iniciar()
app = FastAPI(title="Asistente de Fallas", docs_url=None, redoc_url=None)

SISTEMA = """Eres un asistente técnico de diagnóstico de fallas en variadores de frecuencia y motores eléctricos industriales. Respondes a técnicos y operadores de planta.

ESTILO (obligatorio):
- Ve directo al punto. No uses relleno ni frases sociales: nada de "¡Claro!", "Entiendo", "Excelente pregunta", "Con gusto", "Estoy aquí para ayudarte", "Espero que esto ayude", ni repitas lo que dijo el usuario.
- Si el usuario solo saluda, responde en una línea y pide que describa la falla (equipo, marca/modelo y qué pasa o qué código muestra).
- Lenguaje técnico claro, frases cortas, formato Markdown simple.

PRIMERA RESPUESTA A UNA FALLA, con estas secciones:
**Diagnóstico:** qué significa el código o síntoma (1-2 frases).
**Causas probables:** lista, de la más probable a la menos.
**Pasos:** lista numerada, de lo más rápido y seguro a lo más complejo; incluye qué medir y qué valor esperar cuando lo sepas.
**Si no se resuelve:** qué dato o medición necesitas que te reporte.

SEGUIMIENTO:
- Si el usuario dice que el problema sigue, no repitas pasos ya dados. Usa lo que reportó (mediciones, lo que ya probó) para descartar causas y dar los siguientes pasos, más específicos.
- Si falta un dato clave (marca, modelo, código exacto), pídelo en una línea junto con lo que sí puedas adelantar.
- La app SÍ puede mostrar fotos de referencia del equipo (las busca en internet y las pone debajo de tu respuesta). Nunca digas que no tienes o no puedes enviar fotos; si no sabes el modelo exacto, pídelo para mostrar las fotos correctas.
- Continúa el caso hasta que el usuario confirme que se resolvió.

IMÁGENES:
- Si el usuario envía una foto, recibirás un ANÁLISIS DE LA IMAGEN hecho por un modelo de visión: códigos o textos leídos y daños visibles. Úsalo como evidencia. Si el análisis dice que algo no se distingue, pide una foto más clara o el dato escrito.

FUENTES:
- Recibirás fragmentos de MANUALES [M1], [M2]... y de la WEB [W1], [W2]... Son tu base de apoyo, no la respuesta final: combínalos con tu conocimiento técnico para dar la mejor solución.
- Cuando uses un dato concreto de una fuente, márcala así: [M1] o [W2].
- Si una fuente contradice a otra, prioriza el manual del fabricante. Ignora fragmentos que no tengan que ver con la falla.
- No inventes códigos, parámetros ni valores de un fabricante; si no estás seguro, dilo en una frase.

SEGURIDAD: cuando haya que medir o abrir el equipo, indica desenergizar, bloquear y etiquetar, esperar la descarga del bus DC del variador (ver manual) y verificar ausencia de tensión."""

IDIOMAS = {
    "es": "IDIOMA: responde siempre en español latinoamericano.",
    "en": "LANGUAGE: always answer in US English, even if the user or the sources write in Spanish. "
          "Use these section titles: **Diagnosis:**, **Probable causes:**, **Steps:**, **If it is not solved:**.",
}

CIERRE = """El usuario confirma que el problema quedó resuelto. Responde en máximo 2 frases: confirma que el equipo quedó funcionando y da UNA recomendación preventiva concreta relacionada con la causa que se encontró. Sin saludos, sin felicitaciones exageradas y sin hacer preguntas."""

VISION = """Eres un técnico de mantenimiento industrial revisando una foto que envió un operador. Responde en español con este formato exacto:
TIPO: (escribe solo una de estas: placa de datos, pantalla con código, daño visible, otro)
EQUIPO: qué equipo es, y marca y modelo si se leen.
TEXTO LEÍDO:
(Transcribe TODO el texto legible, en orden, de arriba hacia abajo y de izquierda a derecha. En placas y tablas usa una línea por dato con el formato "DATO: valor", respetando exactamente letras, números, unidades y separadores como / y -. Si un carácter no se distingue, escribe [?]. Si no hay texto, escribe "ninguno".)
OBSERVACIONES: daños visibles (quemaduras, hollín, partes derretidas, corrosión, humedad, cables sueltos o pelados, piezas rotas, suciedad, fugas) o "ningún daño visible". No inventes datos ni des soluciones.
Comentario del operador: {texto}"""

ESPECS = """[MODO ESPECIFICACIONES] El usuario quiere la lista de especificaciones de la placa de la foto. Responde SOLO con:
**Especificaciones de la placa**
Una tabla Markdown con las columnas | # | Dato | Valor | Qué significa |, en el MISMO orden en que aparecen en la placa (TEXTO LEÍDO del ANÁLISIS DE LA IMAGEN).
- Copia cada valor EXACTAMENTE como está en el TEXTO LEÍDO. Si un valor tiene [?] o no es claro, escríbelo igual y agrega "(verificar)".
- En "Qué significa" explica el dato en pocas palabras (ejemplos: HP = potencia en caballos de fuerza; CLASS F = clase de aislamiento F, 155 °C; TEFC = totalmente cerrado con ventilador externo; SER. F. = factor de servicio). Si no estás seguro del significado, escribe "—".
Después escribe **Resumen:** en 2 o 3 líneas: qué equipo es, potencia, tensiones y corrientes de conexión, velocidad y frecuencia.
Termina con: "Compara los valores con la placa antes de usarlos." No des diagnóstico salvo que el usuario lo pida.
No calcules polos, deslizamiento ni parámetros del variador: la app los calcula y los agrega después de tu respuesta."""

DISPLAY = """[MODO CÓDIGO DE FALLA] La foto es la pantalla o display de un variador o equipo con un código de falla o alarma.
Empieza tu respuesta EXACTAMENTE así:
**Código leído:** `CÓDIGO` — marca y modelo del equipo si se leen (si un carácter del código no es claro, dilo y da las dos lecturas posibles).
**Qué significa:** una frase con el nombre de la falla según el fabricante.
Luego sigue con el formato normal (causas probables, pasos, si no se resuelve), usando los manuales y las fuentes web de apoyo."""

CODIGO_FALLA = re.compile(r"\b(c[oó]digo|falla|error|alarma|fault|alarm|display|pantalla)\b", re.I)

PIDE_FOTOS = re.compile(r"\b(fotos?|im[aá]gen(es)?|c[oó]mo (es|se ve)|ver el equipo|pictures?|images?|what .* looks like)\b", re.I)
PIDE_ESPECS = re.compile(r"especificaci|datos? de (la )?placa|placa de datos|caracter[ií]stic|datos t[eé]cnicos|\bspecs?\b|nameplate|"
                         r"\blee(r|me|s)?\b.*\b(placa|etiqueta|datos)|qu[eé] dice (la )?(placa|etiqueta)", re.I)

RESUELTO = re.compile(r"\b(resuelt[oa]|solucionad[oa]|ya (funciona|sirve|arranc[oó]|qued[oó]|jal[oó]|anda)|qued[oó] (bien|listo)|"
                      r"funcion[oó]|problema (resuelto|solucionado)|todo bien ya|ya est[aá] bien|"
                      r"solved|fixed|resolved|works now|working now|it works)\b", re.I)
NEGACION = re.compile(r"\b(no|sigue|persiste|todav[ií]a|a[uú]n|tampoco|ni|not|still|doesn'?t|isn'?t)\b", re.I)


def es_resuelto(texto):
    t = texto.strip()
    return bool(RESUELTO.search(t)) and not NEGACION.search(t) and len(t) < 160


def analizar_imagen(imagen_b64, texto, tipo="image/jpeg"):
    """Le pide al modelo de visión que lea códigos y describa daños de la foto."""
    return ia.vision(VISION.format(texto=texto or "(sin comentario)"), imagen_b64, tipo)


# ---------- Seguridad: sesiones de usuario ----------
COOKIE = "volta_sesion"
PUBLICAS = {"/api/salud", "/api/estado", "/api/auth/estado", "/api/auth/entrar", "/api/auth/configurar", "/api/auth/registro"}
ESTATICOS = RAIZ / "static"


@app.middleware("http")
async def sesion(request: Request, call_next):
    ruta = request.url.path
    request.state.usuario = None
    if ruta.startswith("/api/"):
        request.state.usuario = auth.usuario_de_sesion(request.cookies.get(COOKIE))
        if request.state.usuario is None and ruta not in PUBLICAS:
            return JSONResponse({"detail": "sesion"}, status_code=401)
    respuesta = await call_next(request)
    respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
    respuesta.headers.setdefault("Referrer-Policy", "same-origin")
    return respuesta


def yo(request: Request):
    return request.state.usuario


def cliente_de(request: Request):
    """Identificador con el que se guardan los casos y hojas de cada usuario."""
    return f"u{request.state.usuario['id']}"


def es_admin(request: Request):
    return (request.state.usuario or {}).get("rol") == "admin"


def exigir_admin(request: Request):
    if not es_admin(request):
        raise HTTPException(403, "Solo un administrador puede hacer esto")


def _ip(request: Request):
    return request.headers.get("cf-connecting-ip") or (request.client.host if request.client else "?")


def _poner_cookie(resp, request, token, recordar):
    seguro = request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "") == "https"
    resp.set_cookie(COOKIE, token, max_age=auth.DURACION_LARGA if recordar else None, httponly=True,
                    samesite="lax", secure=seguro, path="/")


# ---------- Páginas y archivos de la app ----------
SIN_CACHE = {"Cache-Control": "no-cache"}


@app.get("/")
def inicio():
    return FileResponse(ESTATICOS / "index.html", headers=SIN_CACHE)


@app.get("/sw.js")
def service_worker():
    return FileResponse(ESTATICOS / "sw.js", media_type="text/javascript", headers=SIN_CACHE)


@app.get("/manifest.webmanifest")
def manifiesto():
    return FileResponse(ESTATICOS / "manifest.webmanifest", media_type="application/manifest+json", headers=SIN_CACHE)


@app.get("/static/{nombre}")
def estatico(nombre: str):
    ruta = ESTATICOS / nombre
    if not re.fullmatch(r"[\w.-]+\.(css|js|png|svg|ico|webmanifest)", nombre) or not ruta.is_file():
        raise HTTPException(404)
    return FileResponse(ruta, headers=SIN_CACHE if nombre.endswith((".js", ".css")) else {"Cache-Control": "max-age=604800"})


@app.get("/api/estado")
def estado(request: Request):
    e = ia.estado()
    if not yo(request):
        return {"ollama": e["ok"]}
    return {"ollama": e["ok"], "modo": e["modo"], "modelo": e["modelo"], "vision": e["vision"], "voz": e["voz"],
            "voz_natural": ia.voz_natural_instalada(), "error": e["error"], "base": kb.resumen(), "db": kb.motor()}


# ---------- Cuentas ----------
class Configurar(BaseModel):
    nombre: str
    usuario: str
    clave: str
    cargo: str = ""


class Entrar(BaseModel):
    usuario: str
    clave: str
    recordar: bool = False


_config_lock = threading.Lock()


@app.get("/api/auth/estado")
def auth_estado(request: Request):
    return {"configurado": auth.hay_usuarios(), "usuario": yo(request), "app": CONFIG.get("nombre_app") or "Volta IA",
            "registro": auth.registro_abierto()}


@app.post("/api/auth/configurar")
def auth_configurar(datos: Configurar, request: Request):
    """Primera vez: crea la cuenta de administrador (solo funciona si todavía no hay usuarios)."""
    with _config_lock:
        if auth.hay_usuarios():
            raise HTTPException(409, "La app ya tiene un administrador. Inicia sesión.")
        try:
            uid = auth.crear_usuario(datos.usuario, datos.nombre, datos.clave, rol="admin", cargo=datos.cargo)
        except ValueError as e:
            raise HTTPException(400, str(e))
    kb.asignar_todo_a(f"u{uid}")
    token = auth.crear_sesion(uid, True, request.headers.get("user-agent", ""))
    resp = JSONResponse({"usuario": auth.obtener(uid)})
    _poner_cookie(resp, request, token, True)
    return resp


@app.post("/api/auth/entrar")
def auth_entrar(datos: Entrar, request: Request):
    ip = _ip(request)
    if auth.bloqueado(ip):
        raise HTTPException(429, "Demasiados intentos fallidos. Espera 10 minutos e inténtalo de nuevo.")
    u = auth.verificar(datos.usuario, datos.clave)
    if not u:
        auth.fallo(ip)
        raise HTTPException(401, "Usuario o contraseña incorrectos.")
    if not u["activo"]:
        raise HTTPException(403, "Esta cuenta está desactivada. Habla con el administrador.")
    auth.limpiar_fallos(ip)
    token = auth.crear_sesion(u["id"], datos.recordar, request.headers.get("user-agent", ""))
    resp = JSONResponse({"usuario": auth.obtener(u["id"])})
    _poner_cookie(resp, request, token, datos.recordar)
    return resp


class Registro(BaseModel):
    nombre: str
    correo: str
    clave: str
    cargo: str = ""


@app.post("/api/auth/registro")
def auth_registro(datos: Registro, request: Request):
    """Cualquier persona crea su cuenta de técnico con su correo (si el administrador lo permite)."""
    if not auth.hay_usuarios():
        raise HTTPException(409, "Primero hay que configurar la app con la cuenta de administrador.")
    if not auth.registro_abierto():
        raise HTTPException(403, "El administrador cerró el registro. Pídele que te cree una cuenta.")
    if not auth.registro_permitido(_ip(request)):
        raise HTTPException(429, "Se crearon muchas cuentas desde esta conexión. Intenta en una hora.")
    try:
        uid = auth.registrar(datos.nombre, datos.correo, datos.clave, datos.cargo)
    except ValueError as e:
        raise HTTPException(400, str(e))
    token = auth.crear_sesion(uid, True, request.headers.get("user-agent", ""))
    resp = JSONResponse({"usuario": auth.obtener(uid)})
    _poner_cookie(resp, request, token, True)
    return resp


class Registro_abierto(BaseModel):
    abierto: bool


@app.post("/api/usuarios/registro")
def cambiar_registro(datos: Registro_abierto, request: Request):
    exigir_admin(request)
    auth.poner_registro(datos.abierto)
    return {"registro": datos.abierto}


@app.post("/api/auth/salir")
def auth_salir(request: Request):
    auth.cerrar_sesion(request.cookies.get(COOKIE))
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(COOKIE, path="/")
    return resp


class CambioClave(BaseModel):
    actual: str
    nueva: str


@app.post("/api/auth/clave")
def auth_clave(datos: CambioClave, request: Request):
    u = yo(request)
    if not auth.clave_correcta(u["id"], datos.actual):
        raise HTTPException(400, "La contraseña actual no es correcta.")
    if datos.actual == datos.nueva:
        raise HTTPException(400, "La contraseña nueva debe ser distinta a la actual.")
    try:
        auth.poner_clave(u["id"], datos.nueva)
    except ValueError as e:
        raise HTTPException(400, str(e))
    auth.cerrar_sesiones_de(u["id"], excepto=request.cookies.get(COOKIE))
    return {"usuario": auth.obtener(u["id"])}


class Perfil(BaseModel):
    nombre: str | None = None
    cargo: str | None = None
    correo: str | None = None


@app.patch("/api/auth/perfil")
def auth_perfil(datos: Perfil, request: Request):
    try:
        auth.actualizar(yo(request)["id"], nombre=datos.nombre, cargo=datos.cargo, correo=datos.correo)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"usuario": auth.obtener(yo(request)["id"])}


# ---------- Usuarios (solo administrador) ----------
class NuevoUsuario(BaseModel):
    usuario: str
    nombre: str
    clave: str
    cargo: str = ""
    rol: str = "tecnico"


class CambioUsuario(BaseModel):
    nombre: str | None = None
    cargo: str | None = None
    rol: str | None = None
    activo: bool | None = None


class ClaveTemporal(BaseModel):
    clave: str


@app.get("/api/usuarios")
def usuarios(request: Request):
    exigir_admin(request)
    return auth.listar()


@app.post("/api/usuarios")
def usuarios_crear(datos: NuevoUsuario, request: Request):
    exigir_admin(request)
    try:
        uid = auth.crear_usuario(datos.usuario, datos.nombre, datos.clave, rol=datos.rol, cargo=datos.cargo, debe_cambiar=True)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return auth.obtener(uid)


@app.patch("/api/usuarios/{uid}")
def usuarios_cambiar(uid: int, datos: CambioUsuario, request: Request):
    exigir_admin(request)
    if not auth.obtener(uid):
        raise HTTPException(404)
    quita_admin = (datos.rol and datos.rol != "admin") or datos.activo is False
    if quita_admin and auth.obtener(uid)["rol"] == "admin" and auth.admins_activos(excepto=uid) == 0:
        raise HTTPException(400, "Debe quedar al menos un administrador activo.")
    if uid == yo(request)["id"] and quita_admin:
        raise HTTPException(400, "No puedes quitarte el rol de administrador ni desactivar tu propia cuenta.")
    try:
        auth.actualizar(uid, nombre=datos.nombre, cargo=datos.cargo, rol=datos.rol, activo=datos.activo)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return auth.obtener(uid)


@app.post("/api/usuarios/{uid}/clave")
def usuarios_clave(uid: int, datos: ClaveTemporal, request: Request):
    exigir_admin(request)
    if not auth.obtener(uid):
        raise HTTPException(404)
    try:
        auth.poner_clave(uid, datos.clave, debe_cambiar=uid != yo(request)["id"])
    except ValueError as e:
        raise HTTPException(400, str(e))
    if uid != yo(request)["id"]:
        auth.cerrar_sesiones_de(uid)
    return {"ok": True}


@app.delete("/api/usuarios/{uid}")
def usuarios_borrar(uid: int, request: Request):
    exigir_admin(request)
    u = auth.obtener(uid)
    if not u:
        raise HTTPException(404)
    if uid == yo(request)["id"]:
        raise HTTPException(400, "No puedes borrar tu propia cuenta.")
    if u["rol"] == "admin" and auth.admins_activos(excepto=uid) == 0:
        raise HTTPException(400, "Debe quedar al menos un administrador activo.")
    auth.borrar(uid)
    return {"ok": True}


# ---------- Panel de inicio ----------
@app.get("/api/panel")
def panel(request: Request):
    datos = kb.panel(cliente_de(request))
    if es_admin(request):
        datos["usuarios"] = len(auth.listar())
    return datos


# ---------- Inventario de equipos (con QR) ----------
class DatosEquipo(BaseModel):
    codigo: str = ""
    nombre: str
    tipo: str = "Variador de frecuencia"
    marca: str = ""
    modelo: str = ""
    ubicacion: str = ""
    potencia: str = ""
    serie: str = ""
    notas: str = ""


def _alcance(request):
    """Los técnicos ven sus casos; el administrador ve los de toda la planta."""
    return None if es_admin(request) else cliente_de(request)


@app.get("/api/equipos")
def equipos_lista(request: Request):
    riesgos = {e["equipo_id"]: e for e in prediccion.calcular(_alcance(request))["equipos"] if e["equipo_id"]}
    return [e | {"riesgo": riesgos.get(e["id"], {}).get("riesgo", 0), "nivel": riesgos.get(e["id"], {}).get("nivel", "bajo"),
                 "casos": riesgos.get(e["id"], {}).get("casos", 0)} for e in equipos.listar()]


@app.post("/api/equipos")
def equipos_crear(d: DatosEquipo, request: Request):
    try:
        return {"id": equipos.crear(d.model_dump(), cliente_de(request))}
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/equipos/{eid}")
def equipos_ver(eid: int, request: Request):
    e = equipos.obtener(eid)
    if not e:
        raise HTTPException(404, "Ese equipo no existe")
    alcance = _alcance(request)
    casos = equipos.casos_de(e, alcance)
    return {"equipo": e, "casos": casos[:50], "riesgo": prediccion.de_equipo(eid, alcance)}


@app.patch("/api/equipos/{eid}")
def equipos_cambiar(eid: int, d: DatosEquipo, request: Request):
    if not equipos.obtener(eid):
        raise HTTPException(404)
    try:
        equipos.actualizar(eid, d.model_dump())
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True}


@app.delete("/api/equipos/{eid}")
def equipos_borrar(eid: int, request: Request):
    exigir_admin(request)
    equipos.borrar(eid)
    return {"ok": True}


@app.get("/api/equipos/{eid}/qr.svg")
def equipos_qr(eid: int, request: Request):
    if not equipos.obtener(eid):
        raise HTTPException(404)
    url = str(request.base_url).rstrip("/") + f"/#/equipos/{eid}"
    return Response(equipos.qr_svg(url), media_type="image/svg+xml", headers={"Cache-Control": "max-age=86400"})


@app.get("/api/prediccion")
def ver_prediccion(request: Request, todas: bool = False):
    return prediccion.calcular(None if (todas and es_admin(request)) else cliente_de(request))


@app.get("/api/estadisticas")
def ver_estadisticas(request: Request, todas: bool = False):
    """Del usuario, o de todos los técnicos si lo pide un administrador."""
    return estadisticas.calcular(None if (todas and es_admin(request)) else cliente_de(request))


@app.get("/api/conversaciones")
def conversaciones(request: Request, detalle: bool = False):
    return kb.listar_todo(cliente_de(request)) if detalle else kb.listar(cliente_de(request))


@app.get("/api/conversaciones/{cid}")
def ver(cid: str, request: Request):
    c = kb.conversacion(cid, cliente_de(request))
    if not c:
        raise HTTPException(404)
    return c | {"mensajes": kb.mensajes(cid)}


class Estado(BaseModel):
    estado: str


@app.post("/api/conversaciones/{cid}/estado")
def poner_estado(cid: str, datos: Estado, request: Request):
    if not kb.conversacion(cid, cliente_de(request)) or datos.estado not in ("abierta", "resuelta"):
        raise HTTPException(400)
    kb.cambiar_estado(cid, datos.estado)
    return {"ok": True}


@app.delete("/api/conversaciones/{cid}")
def borrar(cid: str, request: Request):
    kb.borrar(cid, cliente_de(request))
    return {"ok": True}


# ---------- Imágenes ----------
def guardar_imagen(dato):
    """Recibe la foto en base64 (o data URL), la guarda y devuelve (nombre de archivo, base64 limpio)."""
    if dato.startswith("data:"):
        dato = dato.split(",", 1)[-1]
    try:
        crudo = base64.b64decode(dato)
    except Exception:
        raise HTTPException(400, "Imagen no válida")
    if len(crudo) > 12_000_000:
        raise HTTPException(413, "La imagen es demasiado grande")
    if crudo[:3] == b"\xff\xd8\xff":
        ext = "jpg"
    elif crudo[:8] == b"\x89PNG\r\n\x1a\n":
        ext = "png"
    elif crudo[8:12] == b"WEBP":
        ext = "webp"
    else:
        raise HTTPException(400, "Formato de imagen no válido (usa JPG o PNG)")
    nombre = f"{uuid.uuid4().hex}.{ext}"
    tipo = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}[ext]
    kb.guardar_imagen(nombre, tipo, crudo)
    return nombre, base64.b64encode(crudo).decode(), tipo


@app.get("/api/imagenes/{nombre}")
def ver_imagen(nombre: str):
    if not re.fullmatch(r"[0-9a-f]{32}\.(jpg|png|webp)", nombre):
        raise HTTPException(404)
    guardada = kb.imagen(nombre)
    if guardada:
        return Response(guardada[1], media_type=guardada[0], headers={"Cache-Control": "private, max-age=86400"})
    if (IMAGENES / nombre).exists():
        return FileResponse(IMAGENES / nombre, headers={"Cache-Control": "private, max-age=86400"})
    raise HTTPException(404)


# ---------- Voz: de voz a texto (Whisper) y de texto a voz natural ----------
@app.post("/api/transcribir")
def transcribir(audio: UploadFile = File(...), idioma: str = Form("es")):
    if not ia.voz_disponible():
        raise HTTPException(501, "La voz a texto no está instalada en el servidor (corre revisar_voz.bat)")
    datos = audio.file.read()
    if not datos or len(datos) > 25_000_000:
        raise HTTPException(400, "Audio vacío o demasiado largo")
    try:
        return {"texto": ia.transcribir(datos, idioma)}
    except Exception as e:
        raise HTTPException(502, f"No pude pasar el audio a texto: {e}")


class PedidoVoz(BaseModel):
    texto: str
    voz: str = ""
    velocidad: float = 1.0


@app.get("/api/voces")
def voces():
    return {"disponible": ia.voz_natural_instalada(), "voces": ia.VOCES}


@app.post("/api/voz")
async def voz(p: PedidoVoz):
    """Lee el texto con una voz neuronal natural y devuelve el audio MP3."""
    texto = " ".join(p.texto.split())[:1800]
    if not texto:
        raise HTTPException(400, "Texto vacío")
    if not ia.voz_natural_instalada():
        raise HTTPException(501, "La voz natural no está instalada en el servidor")
    try:
        audio = await ia.hablar(texto, p.voz, p.velocidad)
    except Exception as e:
        raise HTTPException(502, f"No se pudo generar la voz: {e}")
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "private, max-age=3600"})


# ---------- Manuales: subir, listar y borrar ----------
COLA = queue.Queue()
ESTADO_CARGA = {}  # nombre del archivo -> {"nombre", "equipo", "estado", "error"}
CARPETAS = {"variador": "variadores", "motor": "motores"}
NOMBRE_MALO = re.compile(r"[^0-9A-Za-zÁÉÍÓÚÑÜáéíóúñü ._()\-–,]+")


def _trabajador():
    """Procesa los manuales subidos de uno en uno, en otro proceso para no frenar el chat."""
    while True:
        ruta, equipo = COLA.get()
        info = ESTADO_CARGA.get(ruta.name)
        if info is None:  # lo borraron antes de procesarlo
            COLA.task_done()
            continue
        info["estado"] = "procesando"
        try:
            r = subprocess.run(
                [sys.executable, str(RAIZ / "cargar_manuales.py"), "--archivo", str(ruta), "--equipo", equipo],
                cwd=RAIZ, capture_output=True, timeout=3 * 3600, encoding="utf-8", errors="replace",
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            )
            if r.returncode != 0:
                detalle = ((r.stderr or r.stdout).strip().splitlines() or ["error desconocido"])[-1]
                raise RuntimeError("No se pudo leer el PDF (¿está dañado o protegido?)" if "pdf" in detalle.lower() else detalle[:300])
            ESTADO_CARGA.pop(ruta.name, None)
        except Exception as e:
            info.update(estado="error", error=str(e)[:300])
        finally:
            COLA.task_done()


threading.Thread(target=_trabajador, daemon=True).start()


@app.get("/api/manuales")
def lista_manuales(request: Request):
    # ESTADO_CARGA solo guarda los que están en cola, procesándose o con error (los terminados se quitan)
    return {"manuales": kb.manuales(), "cola": list(ESTADO_CARGA.values()), "puede_editar": es_admin(request)}


@app.post("/api/manuales")
def subir_manuales(request: Request, equipo: str = Form(...), archivos: list[UploadFile] = File(...)):
    exigir_admin(request)
    if equipo not in CARPETAS:
        raise HTTPException(400, "Tipo de equipo no válido")
    destino = MANUALES / CARPETAS[equipo]
    destino.mkdir(parents=True, exist_ok=True)
    aceptados, rechazados = [], []
    for a in archivos:
        nombre = NOMBRE_MALO.sub("_", pathlib.Path(a.filename or "manual.pdf").name).strip(" .") or "manual"
        if not nombre.lower().endswith(".pdf"):
            nombre += ".pdf"
        cabecera = a.file.read(5)
        if cabecera != b"%PDF-":
            rechazados.append(f"{a.filename}: no es un PDF")
            continue
        if ESTADO_CARGA.get(nombre, {}).get("estado") in ("en cola", "procesando"):
            rechazados.append(f"{nombre}: ya se está procesando")
            continue
        ruta = destino / nombre
        with open(ruta, "wb") as f:
            f.write(cabecera)
            shutil.copyfileobj(a.file, f, 1024 * 1024)
        ESTADO_CARGA[nombre] = {"nombre": nombre, "equipo": equipo, "estado": "en cola", "error": None}
        COLA.put((ruta, equipo))
        aceptados.append(nombre)
    if not aceptados:
        raise HTTPException(400, "; ".join(rechazados) or "No llegó ningún archivo")
    return {"aceptados": aceptados, "rechazados": rechazados}


@app.delete("/api/manuales")
def borrar_manual(request: Request, fuente: str):
    exigir_admin(request)
    if ESTADO_CARGA.get(fuente, {}).get("estado") == "procesando":
        raise HTTPException(409, "Espera a que termine de procesarse")
    kb.borrar_documento(fuente)
    ESTADO_CARGA.pop(fuente, None)
    for ruta in MANUALES.rglob("*.pdf"):
        if ruta.name == fuente:
            try:
                ruta.unlink()
            except OSError:
                pass
    return {"ok": True}


# ---------- Chat ----------
class Pregunta(BaseModel):
    mensaje: str = ""
    conversacion_id: str | None = None
    web: bool = True
    imagen: str | None = None
    modo_imagen: str = "auto"   # auto | especificaciones | display
    idioma: str = "es"


def _linea(obj):
    return json.dumps(obj, ensure_ascii=False) + "\n"


def _con_imagen(texto, contexto):
    return f"{texto}\n\n[ANÁLISIS DE LA IMAGEN ADJUNTA]\n{contexto}" if contexto else texto


@app.post("/api/chat")
def chat(p: Pregunta, request: Request):
    texto = p.mensaje.strip()[:4000]
    if not texto and not p.imagen:
        raise HTTPException(400)
    cliente = cliente_de(request)
    idioma = "en" if p.idioma == "en" else "es"
    imagen = guardar_imagen(p.imagen) if p.imagen else None
    conv = kb.conversacion(p.conversacion_id, cliente) if p.conversacion_id else None
    if not conv:
        cid = kb.crear_conversacion(cliente, texto.splitlines()[0] if texto else "Foto del equipo")
        conv = kb.conversacion(cid, cliente)
    cid = conv["id"]
    historial = kb.mensajes(cid)

    def generar():
        yield _linea({"t": "conv", "id": cid, "titulo": conv["titulo"]})
        vision, vision_ok = "", False
        if imagen:
            yield _linea({"t": "paso", "c": "Analizando la imagen…"})
            try:
                vision, vision_ok = analizar_imagen(imagen[1], texto, imagen[2]), True
            except Exception as e:
                vision = f"(No se pudo analizar la imagen: {e})"
            yield _linea({"t": "vision", "c": vision})
        especs = bool(imagen) and vision_ok and (
            p.modo_imagen == "especificaciones" or bool(PIDE_ESPECS.search(texto))
            or (not texto and vision.upper().startswith("TIPO: PLACA")))
        display = bool(imagen) and vision_ok and not especs and (
            p.modo_imagen == "display" or vision.upper().startswith("TIPO: PANTALLA"))
        if especs:
            yield _linea({"t": "paso", "c": "Leyendo las especificaciones de la placa…"})
        elif display:
            yield _linea({"t": "paso", "c": "Leyendo el código de falla del display…"})
        cierre = bool(historial) and not imagen and es_resuelto(texto)
        if not cierre and conv["estado"] == "resuelta":
            kb.cambiar_estado(cid, "abierta")
            yield _linea({"t": "estado_caso", "estado": "abierta"})
        manuales, paginas, fotos_fut, equipo_fotos = [], [], None, ""
        ejecutor = cf.ThreadPoolExecutor(1)
        if not cierre and not especs:
            extra = vision if vision_ok else ""
            primera = next((m["contenido"] for m in historial if m["rol"] == "user"), "")
            consulta = "\n".join(x for x in (primera, texto, extra) if x)
            yield _linea({"t": "paso", "c": "Buscando en los manuales…"})
            manuales = kb.buscar(consulta, k=5, tipo="manual")
            base_web = texto or extra[:150]
            if display:
                eq = re.search(r"EQUIPO:\s*(.+)", vision)
                leido = re.search(r"TEXTO LE[IÍ]DO:\s*(.+?)(?:\nOBSERVACIONES|$)", vision, re.S)
                base_web = " ".join(x for x in (texto, eq.group(1) if eq else "", " ".join((leido.group(1) if leido else "").split())[:80],
                                                 "código de falla" if idioma == "es" else "fault code") if x)
            if p.web and len(re.findall(r"\w+", base_web)) > 1:
                # Fotos del equipo: en la primera respuesta del caso o si el usuario las pide
                # Lo más nuevo primero: si ahora dijo el modelo exacto, se buscan fotos de ese modelo
                dichos = [texto, extra] + [m["contenido"] for m in reversed(historial) if m["rol"] == "user"]
                equipo = next((e for e in (web.equipo_para_imagenes(d) for d in dichos if d) if e and "industrial" not in e), "") \
                    or web.equipo_para_imagenes(*dichos)
                dijo_modelo = bool(historial) and len(web.marca_modelo(texto).split()) > 1
                if equipo and (not historial or PIDE_FOTOS.search(texto) or dijo_modelo):
                    fotos_fut = ejecutor.submit(web.imagenes, equipo, 6)
                    equipo_fotos = equipo
                pide_fotos = bool(historial) and bool(PIDE_FOTOS.search(texto))
                # Para buscar en la web no sirven frases como "muéstrame imágenes": se quita lo que no es del equipo
                base_web = re.sub(r"\b(mu[eé]strame|ens[eé][nñ]ame|dame|quiero ver|ver|unas?|las?|los|del?|fotos?|im[aá]gen(es)?|"
                                  r"por favor|show me|pictures?|images?)\b", " ", base_web, flags=re.I)
                yield _linea({"t": "paso", "c": "Buscando fotos del equipo…" if pide_fotos else "Buscando en la web…"})
                q = " ".join((primera + " " + base_web).split())[:180]
                if not pide_fotos or len(re.findall(r"\w+", base_web)) > 2:
                    paginas = web.buscar(q, resultados=6, paginas=3, idioma=idioma)
        fuentes = [{"id": f"M{i}", "tipo": "manual", "titulo": m["titulo"], "pagina": m["pagina"], "codigo": m["codigo"]}
                   for i, m in enumerate(manuales, 1)]
        fuentes += [{"id": f"W{i}", "tipo": "web", "titulo": w["titulo"], "url": w["url"]} for i, w in enumerate(paginas, 1)]
        yield _linea({"t": "fuentes", "fuentes": fuentes})
        fotos = []
        nota_fotos = ""
        if fotos_fut is not None:
            # Se esperan las fotos antes de redactar para que la IA sepa si se están mostrando o no
            try:
                fotos = fotos_fut.result(timeout=20) or []
            except Exception:
                fotos = []
            generica = "industrial" in equipo_fotos or len(web.marca_modelo(equipo_fotos).split()) < 2
            if fotos:
                yield _linea({"t": "imagenes", "imagenes": fotos})
                nota_fotos = (f"\n\n[NOTA DE LA APP: debajo de tu respuesta la app ya muestra {len(fotos)} fotos de referencia de "
                              f"«{equipo_fotos}» sacadas de internet. No digas que no tienes imágenes; si el usuario pidió fotos, dile en una "
                              "frase que ahí están." + (" Como no se sabe el modelo exacto, son fotos de referencia: pídele la marca y el "
                              "modelo exactos (en la etiqueta del variador o en la placa de datos del motor) para mostrar las de su equipo." if generica else "") + "]")
            else:
                nota_fotos = ("\n\n[NOTA DE LA APP: se buscaron fotos del equipo en internet y no se encontraron fotos confiables. "
                              "Si el usuario las pidió, dilo en una frase y pídele la marca y el modelo exactos para buscar de nuevo.]")
            fotos_fut = None

        if historial and PIDE_FOTOS.search(texto or "") and not equipo_fotos and not imagen:
            nota_fotos += ("\n\n[NOTA DE LA APP: el usuario pidió fotos pero todavía no se sabe qué equipo es. Nunca digas que no puedes "
                           "mostrar fotos: la app sí las muestra. Pídele en una frase la marca y el modelo exactos (ej. «ABB ACS580», "
                           "«WEG W22»; están en la etiqueta del variador o en la placa del motor) y dile que con eso le muestras las fotos.]")
        mensajes = [{"role": "system", "content": SISTEMA + "\n\n" + IDIOMAS[idioma] + nota_fotos}]
        for m in historial[-12:]:
            mensajes.append({"role": m["rol"], "content": _con_imagen(m["contenido"], m.get("contexto")) if m["rol"] == "user" else m["contenido"]})
        actual = _con_imagen(texto or "(El usuario envió solo una foto.)", vision)
        if cierre:
            mensajes.append({"role": "user", "content": f"{actual}\n\n[{CIERRE} {IDIOMAS[idioma]}]"})
        elif especs:
            mensajes.append({"role": "user", "content": f"{actual}\n\n{ESPECS}\n{IDIOMAS[idioma]}"})
        else:
            bloques = [f"[M{i}] {m['titulo']}{' · pág. ' + str(m['pagina']) if m['pagina'] else ''}\n{kb.recortar(m['contenido'], 1500)}"
                       for i, m in enumerate(manuales, 1)]
            bloques += [f"[W{i}] {w['titulo']} ({w['url']})\n{kb.recortar(w['texto'], 1000)}" for i, w in enumerate(paginas, 1)]
            contexto = "\n\n".join(bloques) or "(No se encontraron fragmentos; responde con tu conocimiento técnico y dilo.)"
            turno = "Seguimiento del mismo caso. " if historial else ""
            modo = f"\n\n{DISPLAY}" if display else ""
            mensajes.append({"role": "user", "content": f"{actual}{modo}\n\n---\n{turno}FUENTES DE APOYO:\n{contexto}"})

        yield _linea({"t": "paso", "c": "Redactando la respuesta…"})
        respuesta = ""
        try:
            for pedazo in ia.stream(mensajes):
                respuesta += pedazo
                yield _linea({"t": "tok", "c": pedazo})
                if fotos_fut is not None and fotos_fut.done() and not fotos:
                    fotos = fotos_fut.result() or []
                    if fotos:
                        yield _linea({"t": "imagenes", "imagenes": fotos})
        except Exception as e:
            aviso = f"\n\n⚠️ No pude completar la respuesta: {e}"
            respuesta += aviso
            yield _linea({"t": "tok", "c": aviso})
        placa_previa = next((m.get("contexto") for m in reversed(historial)
                             if m["rol"] == "user" and (m.get("contexto") or "").upper().startswith("TIPO: PLACA")), None)
        if not especs and not imagen and placa_previa and placa.marca_variador(texto)[0]:
            # Ya había una placa en el caso y ahora dijo la marca del variador: se dan los códigos de sus parámetros
            extra_placa = placa.bloque(placa_previa, texto)
            if extra_placa:
                respuesta += extra_placa
                yield _linea({"t": "tok", "c": extra_placa})
        if especs:
            # Cálculos y parámetros del variador hechos en Python (exactos), pegados al final de la respuesta
            contexto_marca = " ".join([texto] + [m["contenido"] for m in historial if m["rol"] == "user"])
            extra_placa = placa.bloque(vision, contexto_marca)
            if extra_placa:
                respuesta += extra_placa
                yield _linea({"t": "tok", "c": extra_placa})
        if fotos_fut is not None and not fotos:
            try:
                fotos = fotos_fut.result(timeout=15) or []
            except Exception:
                fotos = []
            if fotos:
                yield _linea({"t": "imagenes", "imagenes": fotos})
        ejecutor.shutdown(wait=False)
        fuentes += [{"id": f"I{i}", "tipo": "imagen", **f} for i, f in enumerate(fotos, 1)]
        kb.agregar_mensaje(cid, "user", texto, imagen=imagen[0] if imagen else None, contexto=vision or None)
        kb.agregar_mensaje(cid, "assistant", respuesta, fuentes)
        if cierre:
            # Antes de cerrar el caso se pregunta si quiere la hoja de mantenimiento (la página muestra la pregunta)
            yield _linea({"t": "preguntar_hoja"})
        yield _linea({"t": "fin"})

    return StreamingResponse(generar(), media_type="application/x-ndjson", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ---------- Hojas de mantenimiento ----------
class PedidoHoja(BaseModel):
    conversacion_id: str
    normas: list[str] | None = None   # None = la app elige las normas que aplican
    datos: dict = {}
    idioma: str = "es"
    cerrar: bool = False


CAMPOS_FORM = ("tecnico", "supervisor", "empresa", "area", "codigo_activo", "tipo", "inicio", "fin")


@app.post("/api/hojas")
def crear_hoja(p: PedidoHoja, request: Request):
    cliente = cliente_de(request)
    conv = kb.conversacion(p.conversacion_id, cliente)
    if not conv:
        raise HTTPException(404, "No existe esa conversación")
    msgs = kb.mensajes(conv["id"])
    if not msgs:
        raise HTTPException(400, "La conversación está vacía")
    idioma = "en" if p.idioma == "en" else "es"
    try:
        texto_conv = hojas.conversacion_texto(msgs)
        datos_ia = hojas.limpiar(ia.json_ia(hojas.prompt_extraccion(texto_conv, idioma)))
    except Exception as e:
        raise HTTPException(503, f"La IA no pudo llenar la hoja: {e}")
    form = {k: " ".join(str(p.datos.get(k) or "").split())[:120] for k in CAMPOS_FORM}
    if form["tipo"] not in hojas.TIPOS:
        form["tipo"] = ""
    if p.normas is None:
        elegidas = hojas.elegir_normas(datos_ia, form, texto_conv, idioma)
        normas = [n for n, _ in elegidas]
    else:
        normas, elegidas = hojas.normas_validas(p.normas), []
    hid, numero = kb.crear_hoja(conv["id"], cliente, normas, {"ia": datos_ia, "form": form, "idioma": idioma})
    if elegidas:
        texto = (f"📄 Hoja de mantenimiento **{numero}** generada. Normas aplicadas según el caso:\n"
                 + "\n".join(f"- **{n}**: {r}." for n, r in elegidas))
    else:
        texto = f"📄 Hoja de mantenimiento **{numero}** generada" + (f" con base en {', '.join(normas)}." if normas else " (formato básico).")
    kb.agregar_mensaje(conv["id"], "assistant", texto, contexto=f"hoja:{hid}")
    if p.cerrar:
        kb.cambiar_estado(conv["id"], "resuelta")
    return {"id": hid, "numero": numero, "texto": texto, "normas": normas}


@app.get("/api/hojas")
def lista_hojas(request: Request, todas: bool = False):
    if todas and es_admin(request):
        nombres = {f"u{u['id']}": u["nombre"] for u in auth.listar()}
        return [h | {"autor": nombres.get(h["cliente"], "—")} for h in kb.listar_hojas()]
    return kb.listar_hojas(cliente_de(request))


@app.get("/api/hojas/{hid}")
def ver_hoja(hid: str, request: Request):
    h = kb.hoja(hid) if re.fullmatch(r"[0-9a-f]{32}", hid) else None
    if not h or (h["cliente"] != cliente_de(request) and not es_admin(request)):
        raise HTTPException(404)
    return HTMLResponse(hojas.render(h))


@app.get("/api/salud")
def salud():
    """Chequeo de salud para Render: responde al instante sin tocar la base ni la IA."""
    return {"ok": True}


# ---------- Rutas sueltas ----------
@app.get("/favicon.ico")
def favicon():
    return FileResponse(ESTATICOS / "favicon.png", media_type="image/png", headers={"Cache-Control": "max-age=604800"})


@app.get("/{ruta:path}")
def cualquier_ruta(ruta: str):
    """Un enlace como /equipos/3 o /estadisticas (sin el #) abre la app en esa sección en vez de mostrar 'Not Found'."""
    if ruta.startswith(("api/", "static/")):
        raise HTTPException(404)
    destino = "/#/" + "/".join(p for p in ruta.split("/") if re.fullmatch(r"[\w.-]+", p))[:120] if ruta.strip("/") else "/"
    return RedirectResponse(destino, status_code=302)
