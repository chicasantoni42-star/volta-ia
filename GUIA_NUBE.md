# Subir Volta IA a la nube (gratis, sin tu PC encendida)

La app queda en internet con un enlace fijo, por ejemplo `https://tu-usuario-volta-ia.hf.space`.
Cualquiera entra desde el celular o la PC con su usuario y contraseña. Tu PC puede estar apagada.

| Pieza | Servicio gratis | Para qué |
| --- | --- | --- |
| La app | **Hugging Face Spaces** (CPU basic) | Donde corre el programa |
| La IA | **Groq** | Responde, lee fotos y pasa la voz a texto |
| Los datos | **Supabase** (PostgreSQL) | Usuarios, casos, hojas, manuales e imágenes |

Necesitas unos 20 minutos. Hazlo desde una PC.

---

## 1. Base de datos en Supabase
1. Entra a **supabase.com** con tu cuenta y crea un proyecto nuevo (**New project**). Ponle nombre `volta-ia`,
   escribe una **contraseña de base de datos** (anótala) y elige la región más cercana (por ejemplo, *East US*).
2. Cuando termine de crearse, toca el botón **Connect** (arriba).
3. En **Connection String**, elige **Session pooler** y copia el texto que empieza con `postgresql://postgres.`…
4. En ese texto cambia `[YOUR-PASSWORD]` por la contraseña que anotaste. Esa línea completa es tu **DATABASE_URL**.

> Usa el *Session pooler*: la conexión directa de Supabase no funciona desde Hugging Face.
> Si el proyecto de Supabase pasa una semana sin uso, Supabase lo pausa: entra a supabase.com y toca **Restore**.

## 2. Clave de la IA en Groq
1. Entra a **console.groq.com** e inicia sesión.
2. Ve a **API Keys** › **Create API Key**, ponle `volta-ia` y copia la clave (empieza con `gsk_`). Es tu **GROQ_API_KEY**.

## 3. Crear el Space en Hugging Face
1. Crea una cuenta en **huggingface.co** y entra a **New › Space** (o `huggingface.co/new-space`).
2. Llénalo así:
   - **Space name:** `volta-ia`
   - **Select the Space SDK:** **Docker** › plantilla **Blank**
   - **Space hardware:** **CPU basic · FREE**
   - **Visibility:** **Public** (si es privado, nadie más puede entrar). Tranquilo: la app tiene su propio inicio de sesión
     y las claves no se ven, porque van como *secrets*.
3. Toca **Create Space**.

## 4. Poner las claves (secrets)
En tu Space ve a **Settings › Variables and secrets** y agrega:

| Tipo | Nombre | Valor |
| --- | --- | --- |
| **New secret** | `GROQ_API_KEY` | la clave `gsk_…` de Groq |
| **New secret** | `DATABASE_URL` | el texto `postgresql://…` de Supabase |
| New variable (opcional) | `ZONA_HORARIA` | `America/Tegucigalpa` (ya viene así por defecto) |

## 5. Subir los archivos
1. Descomprime **volta_nube.zip** en tu PC.
2. En el Space ve a **Files › + Contribute › Upload files**.
3. Arrastra **todo el contenido** de la carpeta `volta_nube` (incluida la carpeta `static`) y toca **Commit changes to main**.
4. Hugging Face construye la app solo (3 a 6 minutos). Cuando arriba diga **Running**, ya está.

## 6. Abrir y configurar
1. Abre el enlace directo: `https://TU-USUARIO-volta-ia.hf.space` (también lo ves en **⋮ › Embed this Space › Direct URL**).
   No uses la vista dentro de huggingface.co: ahí el navegador bloquea el inicio de sesión (la app te muestra un botón para abrirla aparte).
2. Crea la cuenta de **administrador**.
3. En **Manuales** sube los PDF (Schneider, WEG, etc.). Quedan guardados en Supabase.
4. En **Usuarios** crea las cuentas de tu equipo y compárteles el enlace.
5. En el celular: abre el enlace › **Ajustes › Instalar** para tenerla como app.

---

## Bueno saber
- **Gratis con límites:** Groq tiene un límite de uso por minuto y por día en su plan gratis. Si varias personas preguntan
  a la vez, puede salir “la IA llegó a su límite gratis por minuto”: se espera unos segundos y listo.
- **Se duerme:** si nadie entra en 48 horas, Hugging Face apaga el Space. Al abrir el enlace se despierta solo (tarda ~1 minuto).
- **Actualizar:** sube otra vez los archivos que cambien (**Upload files**) y Hugging Face reconstruye la app. Tus datos no se pierden,
  porque viven en Supabase.
- **Modelos:** se pueden cambiar sin tocar código con estas variables del Space: `IA_MODELO` (por defecto `openai/gpt-oss-120b`),
  `IA_MODELO_VISION` (por defecto `qwen/qwen3.8-27b`) e `IA_MODELO_VOZ` (por defecto `whisper-large-v3-turbo`).
  Si Groq retira un modelo, cambia el nombre por uno de la lista de **console.groq.com/docs/models**.
- **Voz natural:** usa las voces neuronales del servicio de Microsoft Edge (Dalia, Jorge, Karla de Honduras…). Si ese servicio no
  responde, la app usa sola la voz del dispositivo.
- **La versión de tu PC** (con `iniciar.bat` y Ollama) sigue funcionando aparte, con su propia base `asistente.db`.
  Si quieres que tu PC use la IA de Groq en vez de Ollama, agrega `"api_key": "gsk_…"` en `config.json`.
