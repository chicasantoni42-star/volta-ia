"""Motor de IA del Asistente. Funciona de dos formas:

- LOCAL (en tu PC): Ollama para responder y leer fotos, y faster-whisper para la voz a texto.
- NUBE: cualquier API compatible con OpenAI (por defecto Groq, que es gratis) para responder, leer fotos
  y pasar la voz a texto. Se activa poniendo la clave en la variable GROQ_API_KEY (o IA_API_KEY),
  o en "api_key" dentro de config.json.
"""
import base64
import importlib.util
import io
import json
import os
import re
import threading
import time

import requests

CONFIG = {}
_tags = {"lista": [], "t": 0}
_nube = {"ok": None, "t": 0, "error": ""}
_whisper = {"modelo": None}
_whisper_lock = threading.Lock()

PISTAS_VOZ = {
    "es": "Variador de frecuencia, motor trifásico, código de falla USF, OCF, OHF, SCF, sobrecorriente, subtensión, "
          "sobretensión, Schneider, Altivar, Siemens, ABB, WEG, Danfoss, Yaskawa, rodamientos, bobinado, aislamiento.",
    "en": "Variable frequency drive, three-phase motor, fault code OCF, USF, overcurrent, undervoltage, overvoltage, "
          "Schneider, Altivar, Siemens, ABB, WEG, Danfoss, Yaskawa, bearings, winding, insulation.",
}


def configurar(config):
    CONFIG.clear()
    CONFIG.update(config)


def _env(*nombres, defecto=""):
    for n in nombres:
        v = os.environ.get(n, "").strip()
        if v:
            return v
    return defecto


def clave_api():
    return _env("IA_API_KEY", "GROQ_API_KEY") or str(CONFIG.get("api_key") or "").strip()


def en_nube():
    return bool(clave_api())


def base_url():
    return _env("IA_BASE_URL", defecto=str(CONFIG.get("api_url") or "https://api.groq.com/openai/v1")).rstrip("/")


def modelo_nube():
    return _env("IA_MODELO", defecto=str(CONFIG.get("modelo_nube") or "openai/gpt-oss-120b"))


def vision_nube():
    return _env("IA_MODELO_VISION", defecto=str(CONFIG.get("modelo_vision_nube") or "qwen/qwen3.8-27b"))


def voz_nube():
    return _env("IA_MODELO_VOZ", defecto=str(CONFIG.get("modelo_voz_nube") or "whisper-large-v3-turbo"))


def _cabeceras():
    return {"Authorization": f"Bearer {clave_api()}"}


def _error_nube(r):
    try:
        detalle = r.json().get("error", {}).get("message", "") or r.text[:200]
    except ValueError:
        detalle = r.text[:200]
    if r.status_code == 429:
        return RuntimeError("la IA en la nube llegó a su límite gratis por minuto. Espera unos segundos e intenta de nuevo.")
    if r.status_code in (401, 403):
        return RuntimeError("la clave de la IA en la nube no es válida (revisa GROQ_API_KEY).")
    return RuntimeError(f"la IA en la nube respondió {r.status_code}: {detalle}")


def _extras(modelo):
    """Opciones para que los modelos que 'piensan' respondan rápido."""
    return {"reasoning_effort": "low"} if modelo.startswith("openai/gpt-oss") else {}


class _SinPensamiento:
    """Quita los bloques <think>…</think> que algunos modelos escriben antes de la respuesta."""

    def __init__(self):
        self.buf, self.dentro = "", False

    def pasar(self, texto):
        self.buf += texto
        salida = ""
        while self.buf:
            if self.dentro:
                i = self.buf.find("</think>")
                if i < 0:
                    self.buf = self.buf[-8:]
                    return salida
                self.buf, self.dentro = self.buf[i + 8:].lstrip(), False
            else:
                i = self.buf.find("<think>")
                if i < 0:
                    # se guarda un trocito por si "<think>" viene partido entre dos pedazos
                    corte = max(0, len(self.buf) - 7) if "<" in self.buf[-7:] else len(self.buf)
                    salida, self.buf = salida + self.buf[:corte], self.buf[corte:]
                    return salida
                salida, self.buf, self.dentro = salida + self.buf[:i], self.buf[i + 7:], True
        return salida

    def final(self):
        resto = "" if self.dentro else self.buf
        self.buf = ""
        return resto


def _limpiar_pensamiento(texto):
    return re.sub(r"<think>.*?</think>\s*", "", texto, flags=re.S).strip()


# ---------- Ollama (local) ----------
def _ollama():
    return str(CONFIG.get("ollama_url") or "http://localhost:11434").rstrip("/")


def modelos_instalados():
    """Modelos descargados en esta PC (sin los modelos en la nube de Ollama)."""
    if time.time() - _tags["t"] > 30:
        r = requests.get(f"{_ollama()}/api/tags", timeout=4)
        r.raise_for_status()
        nombres = [m["name"] for m in r.json().get("models", [])]
        _tags.update(lista=[n for n in nombres if "cloud" not in n], t=time.time())
    return _tags["lista"]


def _encontrar(nombre, lista):
    return next((n for n in lista if n == nombre or n == f"{nombre}:latest" or n.split(":")[0] == nombre), None)


def modelo_local():
    lista = modelos_instalados()
    return _encontrar(CONFIG.get("modelo", "llama3.1:8b"), lista) or next(
        (n for n in lista if any(k in n for k in ("llama", "qwen", "mistral", "gemma"))), lista[0] if lista else None)


def vision_local():
    lista = modelos_instalados()
    return _encontrar(CONFIG.get("modelo_vision", "gemma3:4b"), lista) or next(
        (n for n in lista if any(k in n for k in ("vision", "llava", "qwen2.5vl", "minicpm-v", "gemma3:4b", "gemma3:12b"))), None)


def voz_local_instalada():
    try:
        return importlib.util.find_spec("faster_whisper") is not None
    except (ImportError, ValueError):
        return False


# ---------- Estado ----------
def estado():
    """Para el panel: si la IA responde, qué modelos usa y si hay voz a texto."""
    if en_nube():
        if time.time() - _nube["t"] > 60:
            try:
                r = requests.get(f"{base_url()}/models", headers=_cabeceras(), timeout=6)
                _nube.update(ok=r.ok, error="" if r.ok else str(_error_nube(r)), t=time.time())
            except requests.RequestException as e:
                _nube.update(ok=False, error=f"sin conexión con la IA en la nube ({e.__class__.__name__})", t=time.time())
        return {"ok": bool(_nube["ok"]), "modo": "nube", "modelo": modelo_nube(), "vision": vision_nube(),
                "voz": bool(_nube["ok"]), "error": _nube["error"]}
    try:
        return {"ok": True, "modo": "local", "modelo": modelo_local(), "vision": vision_local(), "voz": voz_local_instalada(), "error": ""}
    except Exception:
        return {"ok": False, "modo": "local", "modelo": None, "vision": None, "voz": voz_local_instalada(),
                "error": "Ollama no responde en la PC servidor"}


# ---------- Respuestas ----------
def stream(mensajes, temperatura=0.3):
    """Devuelve la respuesta por pedazos, a medida que la IA la escribe."""
    if en_nube():
        modelo = modelo_nube()
        cuerpo = {"model": modelo, "messages": mensajes, "stream": True, "temperature": temperatura, "max_tokens": 2048, **_extras(modelo)}
        with requests.post(f"{base_url()}/chat/completions", json=cuerpo, headers=_cabeceras(), stream=True, timeout=(10, 300)) as r:
            if not r.ok:
                raise _error_nube(r)
            r.encoding = "utf-8"  # el stream SSE no trae charset y requests asumía latin-1
            filtro = _SinPensamiento()
            for linea in r.iter_lines(decode_unicode=True):
                if not linea or not linea.startswith("data:"):
                    continue
                dato = linea[5:].strip()
                if dato == "[DONE]":
                    break
                try:
                    d = json.loads(dato)
                except ValueError:
                    continue
                if d.get("error"):
                    raise RuntimeError(d["error"].get("message", "error de la IA"))
                pedazo = ((d.get("choices") or [{}])[0].get("delta") or {}).get("content") or ""
                pedazo = filtro.pasar(pedazo)
                if pedazo:
                    yield pedazo
            resto = filtro.final()
            if resto:
                yield resto
        return
    modelo = modelo_local()
    if not modelo:
        raise RuntimeError("Ollama no tiene modelos descargados. Corre: ollama pull " + CONFIG.get("modelo", "llama3.1:8b"))
    with requests.post(
        f"{_ollama()}/api/chat",
        json={"model": modelo, "messages": mensajes, "stream": True, "keep_alive": "30m",
              "options": {"temperature": temperatura, "num_ctx": int(CONFIG.get("num_ctx", 8192))}},
        stream=True, timeout=(5, 600),
    ) as r:
        r.raise_for_status()
        filtro = _SinPensamiento()
        for linea in r.iter_lines():
            if not linea:
                continue
            d = json.loads(linea)
            if d.get("error"):
                raise RuntimeError(d["error"])
            pedazo = filtro.pasar(d.get("message", {}).get("content", ""))
            if pedazo:
                yield pedazo
            if d.get("done"):
                break
        resto = filtro.final()
        if resto:
            yield resto


def _a_json(texto):
    texto = _limpiar_pensamiento(texto)
    try:
        return json.loads(texto)
    except ValueError:
        m = re.search(r"\{.*\}", texto, re.S)
        return json.loads(m.group(0)) if m else {}


def json_ia(prompt):
    """Pide una respuesta en formato JSON (para llenar la hoja de mantenimiento)."""
    mensajes = [{"role": "user", "content": prompt}]
    if en_nube():
        modelo = modelo_nube()
        cuerpo = {"model": modelo, "messages": mensajes, "temperature": 0.1, "max_tokens": 4096,
                  "response_format": {"type": "json_object"}, **_extras(modelo)}
        r = requests.post(f"{base_url()}/chat/completions", json=cuerpo, headers=_cabeceras(), timeout=(10, 300))
        if r.status_code == 400:  # algunos modelos no aceptan el modo JSON: se pide sin él
            cuerpo.pop("response_format")
            r = requests.post(f"{base_url()}/chat/completions", json=cuerpo, headers=_cabeceras(), timeout=(10, 300))
        if not r.ok:
            raise _error_nube(r)
        return _a_json(r.json()["choices"][0]["message"].get("content") or "")
    modelo = modelo_local()
    if not modelo:
        raise RuntimeError("Ollama no tiene modelos descargados")
    r = requests.post(
        f"{_ollama()}/api/chat",
        json={"model": modelo, "stream": False, "format": "json", "keep_alive": "30m",
              "options": {"temperature": 0.1, "num_ctx": max(8192, int(CONFIG.get("num_ctx", 8192)))}, "messages": mensajes},
        timeout=(5, 600),
    )
    r.raise_for_status()
    return _a_json(r.json().get("message", {}).get("content", ""))


def vision(prompt, imagen_b64, tipo="image/jpeg"):
    """Le pide al modelo de visión que lea la foto."""
    if en_nube():
        cuerpo = {"model": vision_nube(), "temperature": 0.1, "max_tokens": 1500,
                  "messages": [{"role": "user", "content": [
                      {"type": "text", "text": prompt},
                      {"type": "image_url", "image_url": {"url": f"data:{tipo};base64,{imagen_b64}"}}]}]}
        r = requests.post(f"{base_url()}/chat/completions", json=cuerpo, headers=_cabeceras(), timeout=(10, 180))
        if not r.ok:
            raise _error_nube(r)
        return _limpiar_pensamiento(r.json()["choices"][0]["message"].get("content") or "") or "(El modelo de visión no devolvió texto.)"
    modelo = vision_local()
    if not modelo:
        raise RuntimeError(f"no hay modelo de visión instalado. En la PC servidor corre: ollama pull {CONFIG.get('modelo_vision', 'gemma3:4b')}")
    r = requests.post(
        f"{_ollama()}/api/chat",
        json={"model": modelo, "stream": False, "keep_alive": "10m", "options": {"temperature": 0.1, "num_predict": 1024},
              "messages": [{"role": "user", "content": prompt, "images": [imagen_b64]}]},
        timeout=(5, 300),
    )
    r.raise_for_status()
    return _limpiar_pensamiento(r.json().get("message", {}).get("content", "")) or "(El modelo de visión no devolvió texto.)"


# ---------- Voz a texto ----------
def _wav_a_numpy(datos):
    """La página manda WAV mono de 16 kHz: se lee sin ffmpeg ni librerías extra."""
    import wave

    import numpy as np

    with wave.open(io.BytesIO(datos)) as w:
        if w.getsampwidth() != 2:
            raise ValueError("WAV no soportado")
        crudo = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        canales, tasa = w.getnchannels(), w.getframerate()
    if canales > 1:
        crudo = crudo.reshape(-1, canales).mean(axis=1)
    if tasa != 16000:
        n = int(len(crudo) * 16000 / tasa)
        crudo = np.interp(np.linspace(0, len(crudo) - 1, n), np.arange(len(crudo)), crudo).astype(np.float32)
    return crudo


def voz_disponible():
    return en_nube() or voz_local_instalada()


def transcribir(datos, idioma):
    idioma = "en" if idioma == "en" else "es"
    if en_nube():
        r = requests.post(f"{base_url()}/audio/transcriptions", headers=_cabeceras(), timeout=(10, 120),
                          files={"file": ("voz.wav", datos, "audio/wav")},
                          data={"model": voz_nube(), "language": idioma, "prompt": PISTAS_VOZ[idioma],
                                "response_format": "json", "temperature": "0"})
        if not r.ok:
            raise _error_nube(r)
        return (r.json().get("text") or "").strip()
    if not voz_local_instalada():
        raise RuntimeError("La voz a texto no está instalada en el servidor (corre revisar_voz.bat)")
    es_wav = datos[:4] == b"RIFF" and datos[8:12] == b"WAVE"
    with _whisper_lock:
        if _whisper["modelo"] is None:
            from faster_whisper import WhisperModel

            _whisper["modelo"] = WhisperModel(CONFIG.get("modelo_voz", "small"), device="cpu", compute_type="int8")
        entrada = _wav_a_numpy(datos) if es_wav else None
        texto = ""
        for vad in (True, False):  # si el filtro de silencios lo borra todo (voz muy baja), se intenta sin filtro
            segmentos, _ = _whisper["modelo"].transcribe(
                entrada if entrada is not None else io.BytesIO(datos), language=idioma, beam_size=1,
                vad_filter=vad, initial_prompt=PISTAS_VOZ[idioma])
            texto = " ".join(s.text.strip() for s in segmentos).strip()
            if texto:
                break
    return texto


# ---------- Voz natural (texto a voz) ----------
VOCES = {
    "es": [("es-MX-DaliaNeural", "Dalia · México (mujer)"), ("es-MX-JorgeNeural", "Jorge · México (hombre)"),
           ("es-HN-KarlaNeural", "Karla · Honduras (mujer)"), ("es-HN-CarlosNeural", "Carlos · Honduras (hombre)"),
           ("es-US-PalomaNeural", "Paloma · Latinoamérica (mujer)"), ("es-US-AlonsoNeural", "Alonso · Latinoamérica (hombre)")],
    "en": [("en-US-AvaNeural", "Ava · US (woman)"), ("en-US-AndrewNeural", "Andrew · US (man)"),
           ("en-US-JennyNeural", "Jenny · US (woman)"), ("en-US-GuyNeural", "Guy · US (man)")],
}
_cache_voz = {}


def voz_natural_instalada():
    try:
        return importlib.util.find_spec("edge_tts") is not None
    except (ImportError, ValueError):
        return False


async def hablar(texto, voz, velocidad=1.0):
    """Convierte el texto en audio MP3 con una voz neuronal natural (servicio de voz de Microsoft Edge)."""
    import edge_tts

    validas = {v for lista in VOCES.values() for v, _ in lista}
    if voz not in validas:
        voz = VOCES["es"][0][0]
    tasa = f"{int(round((max(0.6, min(1.6, velocidad)) - 1) * 100)):+d}%"
    clave = (texto, voz, tasa)
    if clave in _cache_voz:
        return _cache_voz[clave]
    respaldo = VOCES["en" if voz.startswith("en") else "es"][0][0]
    for intento in dict.fromkeys((voz, respaldo)):
        audio = io.BytesIO()
        try:
            async for trozo in edge_tts.Communicate(texto, intento, rate=tasa).stream():
                if trozo["type"] == "audio":
                    audio.write(trozo["data"])
        except Exception:
            continue
        if audio.tell():
            datos = audio.getvalue()
            if len(_cache_voz) > 80:
                _cache_voz.pop(next(iter(_cache_voz)))
            _cache_voz[clave] = datos
            return datos
    raise RuntimeError("el servicio de voz natural no respondió")
