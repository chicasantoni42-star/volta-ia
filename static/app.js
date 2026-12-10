/* ============================================================
   Volta IA · Asistente de Variadores y Motores
   App: acceso, navegación, panel, diagnóstico (chat), casos,
   hojas, manuales, usuarios y ajustes.
   ============================================================ */
"use strict";
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const guardar = (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} };
const leer = (k, d) => { try { return localStorage.getItem(k) ?? d; } catch (e) { return d; } };
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const espera = ms => new Promise(r => setTimeout(r, ms));

/* ---------- Íconos (trazos estilo Lucide) ---------- */
const ICONOS = {
  inicio: '<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>',
  chat: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/><path d="M8 9h8M8 13h5"/>',
  casos: '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11h4M12 16h4M8 11h.01M8 16h.01"/>',
  hoja: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M16 13H8M16 17H8M10 9H8"/>',
  libro: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V2H6.5A2.5 2.5 0 0 0 4 4.5v15z"/><path d="M6.5 17A2.5 2.5 0 0 0 4 19.5 2.5 2.5 0 0 0 6.5 22H20v-5"/>',
  usuarios: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
  usuario: '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
  ajustes: '<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>',
  salir: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',
  mas: '<path d="M12 5v14M5 12h14"/>',
  buscar: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  clip: '<path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/>',
  mic: '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M19 10v1a7 7 0 0 1-14 0v-1M12 18v4M8 22h8"/>',
  parar: '<rect x="6" y="6" width="12" height="12" rx="2"/>',
  enviar: '<path d="M12 19V5M5 12l7-7 7 7"/>',
  globo: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
  volumen: '<path d="M11 5 6 9H2v6h4l5 4z"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07M19.07 4.93a10 10 0 0 1 0 14.14"/>',
  copiar: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  x: '<path d="M18 6 6 18M6 6l12 12"/>',
  basura: '<path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M10 11v6M14 11v6"/>',
  sol: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>',
  luna: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
  monitor: '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  abajo: '<path d="m6 9 6 6 6-6"/>',
  derecha: '<path d="m9 18 6-6-6-6"/>',
  escudo: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
  rayo: '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
  cpu: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/>',
  engrane: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1"/>',
  imagen: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.09-3.09a2 2 0 0 0-2.82 0L6 21"/>',
  camara: '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3z"/><circle cx="12" cy="13" r="3"/>',
  subir: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
  descargar: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
  ojo: '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
  ojoNo: '<path d="M9.88 9.88a3 3 0 1 0 4.24 4.24M10.73 5.08A10.43 10.43 0 0 1 12 5c7 0 10 7 10 7a13.16 13.16 0 0 1-1.67 2.68M6.61 6.61A13.53 13.53 0 0 0 2 12s3 7 10 7a9.74 9.74 0 0 0 5.39-1.61M2 2l20 20"/>',
  candado: '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
  llave: '<circle cx="7.5" cy="15.5" r="5.5"/><path d="m21 2-9.6 9.6M15.5 7.5l3 3L22 7l-3-3"/>',
  alerta: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4M12 17h.01"/>',
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
  imprimir: '<path d="M6 9V2h12v7M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/>',
  externo: '<path d="M15 3h6v6M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
  recargar: '<path d="M21 12a9 9 0 1 1-3-6.7L21 8M21 3v5h-5"/>',
  reloj: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  actividad: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
  resuelto: '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
  lapiz: '<path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/>',
  bloquear: '<circle cx="12" cy="12" r="10"/><path d="m4.9 4.9 14.2 14.2"/>',
  base: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5M3 12c0 1.66 4 3 9 3s9-1.34 9-3"/>',
  auriculares: '<path d="M3 14v-2a9 9 0 0 1 18 0v2"/><path d="M21 15a2 2 0 0 1-2 2h-1a1 1 0 0 1-1-1v-4a1 1 0 0 1 1-1h3zM3 15a2 2 0 0 0 2 2h1a1 1 0 0 0 1-1v-4a1 1 0 0 0-1-1H3z"/>',
  brujula: '<circle cx="12" cy="12" r="10"/><path d="m16.2 7.8-2.1 6.3-6.3 2.1 2.1-6.3z"/>',
    correo: '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>',
  calculadora: '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M8 6h8M8 10h.01M12 10h.01M16 10h.01M8 14h.01M12 14h.01M16 14h.01M8 18h.01M12 18h4"/>',
  qr: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM20 14v.01M14 20h.01M17 20h4v-3"/>',
  motor: '<rect x="3" y="7" width="13" height="10" rx="2"/><path d="M16 10h3v4h-3M19 12h2M6 7V5h7v2M6 10v4M9 10v4M12 10v4"/>',
    ondas: '<path d="M2 10v3M6 6v11M10 3v18M14 8v7M18 5v13M22 10v3"/>',
};
function ico(n, extra = "") { return `<svg class="i ${extra}" viewBox="0 0 24 24" aria-hidden="true">${ICONOS[n] || ""}</svg>`; }
function pintarIconos(raiz = document) {
  for (const el of $$("[data-i]", raiz)) {
    if (el.dataset.ok) continue;
    el.dataset.ok = "1";
    if (el.tagName === "SPAN" && !el.childNodes.length) el.outerHTML = ico(el.dataset.i);
    else el.insertAdjacentHTML("afterbegin", ico(el.dataset.i));
  }
}

/* ---------- Avisos y ventanas ---------- */
function avisar(texto, tipo = "info", ms = 4000) {
  const iconos = { info: "info", ok: "resuelto", error: "alerta", "aviso-a": "alerta" };
  const a = document.createElement("div"); a.className = "aviso " + tipo;
  a.innerHTML = ico(iconos[tipo] || "info") + `<div>${esc(texto)}</div>`;
  $("#avisos").appendChild(a);
  setTimeout(() => { a.classList.add("sale"); setTimeout(() => a.remove(), 300); }, ms);
}

/** Ventana genérica. botones: [{txt, clase, valor, icono}]. alEnviar(datos) puede lanzar Error para mostrarlo sin cerrar. */
let dialogoAbierto = null;
function dialogo({ icono = "info", tono = "", titulo = "", html = "", botones = [{ txt: "Entendido", clase: "primario", valor: true }], fijo = false, alEnviar = null, ancho = "" }) {
  return new Promise(resolver => {
    const m = $("#modal"), v = $(".ventana", m);
    v.style.width = ancho || "";
    $("[data-ic]", m).className = "ic-v " + tono; $("[data-ic]", m).innerHTML = ico(icono);
    $("[data-titulo]", m).textContent = titulo;
    $("[data-cuerpo]", m).innerHTML = html;
    const pie = $("[data-pie]", m); pie.innerHTML = ""; pie.hidden = !botones.length;
    const cerrar = valor => { m.classList.remove("abierto"); dialogoAbierto = null; resolver(valor); };
    const form = $("form", m);
    const datosForm = () => form ? Object.fromEntries(new FormData(form)) : {};
    const enviar = async (valor, btn) => {
      if (!alEnviar || valor === false || valor === null) return cerrar(valor === null ? false : valor);
      if (form && !form.reportValidity()) return;
      const err = $(".error-txt", m); if (err) err.textContent = "";
      const original = btn?.innerHTML; if (btn) { btn.disabled = true; btn.innerHTML = '<span class="girar"></span>'; }
      try { const r = await alEnviar(datosForm(), valor); cerrar(r ?? valor); }
      catch (e) { if (e.message) { if (err) err.textContent = e.message; else avisar(e.message, "error"); } if (btn) { btn.disabled = false; btn.innerHTML = original; } }
    };
    for (const b of botones) {
      const el = document.createElement("button"); el.className = "btn " + (b.clase || "");
      el.innerHTML = (b.icono ? ico(b.icono) : "") + esc(b.txt);
      el.onclick = e => { e.preventDefault(); enviar(b.valor, el); };
      pie.appendChild(el);
    }
    if (form) form.onsubmit = e => { e.preventDefault(); const p = botones.find(b => b.clase?.includes("primario")); enviar(p ? p.valor : true, $(".btn.primario", pie)); };
    m.onclick = e => { if (e.target === m && !fijo) cerrar(false); };
    dialogoAbierto = { cerrar, fijo };
    pintarIconos(m);
    m.classList.add("abierto");
    setTimeout(() => ($("input:not([type=hidden]):not([readonly]), select, textarea", m) || $(".btn.primario", pie))?.focus(), 60);
  });
}
const confirmar = (titulo, texto, txtSi = "Sí, continuar", peligro = false) => dialogo({
  icono: peligro ? "alerta" : "info", tono: peligro ? "peligro" : "", titulo, html: `<p>${texto}</p>`,
  botones: [{ txt: "Cancelar", valor: false }, { txt: txtSi, clase: peligro ? "peligro-lleno" : "primario", valor: true }],
});

/* ---------- Red ---------- */
let cargas = 0;
function corriente(delta) {
  cargas = Math.max(0, cargas + delta);
  document.body.classList.toggle("cargando-datos", cargas > 0);
}
async function api(ruta, op = {}) {
  corriente(1);
  let r;
  try { r = await fetch(ruta, { credentials: "same-origin", ...op }); } finally { corriente(-1); }
  if (r.status === 401) {
    let d = ""; try { d = (await r.clone().json()).detail; } catch (e) {}
    if (d === "sesion") { sesionTerminada(); throw new Error("sesion"); }
  }
  if (!r.ok) { let d = ""; try { d = (await r.json()).detail; } catch (e) {} const err = new Error(typeof d === "string" && d ? d : "Error " + r.status); err.status = r.status; throw err; }
  return r;
}
const json = (ruta, metodo = "POST", datos = {}) => api(ruta, { method: metodo, headers: { "Content-Type": "application/json" }, body: JSON.stringify(datos) }).then(r => r.json());

/* ---------- Tiempo ---------- */
function fecha(s) { return s ? new Date(s.replace(" ", "T")) : null; }
function hace(s) {
  const d = fecha(s); if (!d) return "—";
  const seg = (Date.now() - d) / 1000;
  if (seg < 60) return "hace un momento";
  if (seg < 3600) return `hace ${Math.floor(seg / 60)} min`;
  if (seg < 86400) return `hace ${Math.floor(seg / 3600)} h`;
  if (seg < 172800) return "ayer";
  if (seg < 604800) return `hace ${Math.floor(seg / 86400)} días`;
  return d.toLocaleDateString("es", { day: "numeric", month: "short", year: d.getFullYear() !== new Date().getFullYear() ? "numeric" : undefined });
}
function fechaCorta(s) { const d = fecha(s); return d ? d.toLocaleDateString("es", { day: "2-digit", month: "short", year: "numeric" }) + " · " + d.toLocaleTimeString("es", { hour: "2-digit", minute: "2-digit" }) : "—"; }
function iniciales(n) { return (n || "?").split(/\s+/).filter(Boolean).slice(0, 2).map(p => p[0]).join("").toUpperCase(); }

/* ============================================================
   Ajustes locales: tema, letra, idioma
   ============================================================ */
const mq = matchMedia("(prefers-color-scheme: dark)");
const idioma = () => leer("idioma", "es");
function marcar(sel, valor) { $$(sel + " button").forEach(b => b.classList.toggle("on", b.dataset.v === String(valor))); }
function aplicarTema() {
  const t = leer("tema", "sistema"), real = t === "sistema" ? (mq.matches ? "oscuro" : "claro") : t;
  document.documentElement.dataset.tema = real; marcar("#temas", t);
  $("#btnTema").innerHTML = ico(real === "oscuro" ? "sol" : "luna");
  $("meta[name=theme-color]").content = real === "oscuro" ? "#0a111e" : "#f2f4f7";
}
function aplicarLetra() { const l = leer("letra", "15"); document.documentElement.style.setProperty("--letra", l + "px"); marcar("#letras", l); }
function aplicarIdioma() { marcar("#idiomas", idioma()); llenarVoces(); }
$$("#temas button").forEach(b => b.onclick = () => { guardar("tema", b.dataset.v); aplicarTema(); });
$$("#letras button").forEach(b => b.onclick = () => { guardar("letra", b.dataset.v); aplicarLetra(); });
/* Personalización: color principal, tablero, esquinas, intro */
const ACENTOS = [
  ["Cobalto", "#1e4fd6", "#6f98ff"], ["Turquesa", "#0b7f8f", "#3fd0e0"], ["Verde", "#13804a", "#3ecf8e"],
  ["Naranja", "#d0530b", "#ff8a4c"], ["Rojo", "#c42b2b", "#ff6b6b"], ["Morado", "#6a3fd0", "#a98bff"], ["Grafito", "#334155", "#a7b4c8"],
];
function aplicarAcento(par) {
  const r = document.documentElement;
  if (par) { r.style.setProperty("--ac-c", par[0]); r.style.setProperty("--ac-o", par[1]); } else { r.style.removeProperty("--ac-c"); r.style.removeProperty("--ac-o"); }
}
function pintarAcentos() {
  const actual = JSON.parse(leer("acento", "null") || "null")?.[0] || ACENTOS[0][1];
  $("#acentos").innerHTML = ACENTOS.map(([n, c, o]) => `<button class="muestra${c === actual ? " on" : ""}" data-c="${c}" data-o="${o}" style="--m:${c};--m2:${o}" title="${n}" aria-label="${n}"><i></i><span>${n}</span></button>`).join("");
  $$("#acentos .muestra").forEach(b => b.onclick = () => {
    const par = [b.dataset.c, b.dataset.o];
    const cambiar = () => { guardar("acento", JSON.stringify(par)); aplicarAcento(par); pintarAcentos(); };
    if (document.startViewTransition && !sinMovimiento) document.startViewTransition(cambiar); else cambiar();
  });
}
pintarAcentos();
function aplicarDato(clave, valor) { document.documentElement.dataset[clave] = valor; }
marcar("#tableros", leer("tablero", "oscuro"));
$$("#tableros button").forEach(b => b.onclick = () => { guardar("tablero", b.dataset.v); aplicarDato("tablero", b.dataset.v); marcar("#tableros", b.dataset.v); });
marcar("#esquinas", leer("esquinas", "redondas"));
$$("#esquinas button").forEach(b => b.onclick = () => { guardar("esquinas", b.dataset.v); aplicarDato("esquinas", b.dataset.v); marcar("#esquinas", b.dataset.v); });
marcar("#intros", leer("intro", "si"));
$$("#intros button").forEach(b => b.onclick = () => { guardar("intro", b.dataset.v); marcar("#intros", b.dataset.v); });
$("#verIntro").onclick = () => { try { sessionStorage.removeItem("introVista"); } catch (e) {} if (leer("intro", "si") === "no") guardar("intro", "si"); location.reload(); };
$("#restablecerAspecto").onclick = () => {
  ["acento", "tablero", "esquinas", "intro", "movimiento", "letra"].forEach(k => { try { localStorage.removeItem(k); } catch (e) {} });
  aplicarAcento(null); aplicarDato("tablero", "oscuro"); aplicarDato("esquinas", "redondas"); aplicarLetra();
  pintarAcentos(); marcar("#tableros", "oscuro"); marcar("#esquinas", "redondas"); marcar("#intros", "si"); marcar("#letras", leer("letra", "15"));
  avisar("Listo: la app volvió a como venía.", "ok");
};
marcar("#movimientos", leer("movimiento", "completo"));
$$("#movimientos button").forEach(b => b.onclick = () => { guardar("movimiento", b.dataset.v); marcar("#movimientos", b.dataset.v); avisar("Listo. Se aplica al recargar la app.", "ok"); setTimeout(() => location.reload(), 900); });
$$("#idiomas button").forEach(b => b.onclick = () => { guardar("idioma", b.dataset.v); detenerVoz(); aplicarIdioma(); });
$$("#velocidades button").forEach(b => b.onclick = () => { guardar("velocidad", b.dataset.v); marcar("#velocidades", b.dataset.v); });
$("#btnTema").onclick = e => {
  const cambiar = () => { guardar("tema", document.documentElement.dataset.tema === "oscuro" ? "claro" : "oscuro"); aplicarTema(); };
  if (!document.startViewTransition || document.documentElement.classList.contains("menos-mov")) return cambiar();
  const r = e.currentTarget.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
  const radio = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
  document.startViewTransition(cambiar).ready.then(() => document.documentElement.animate(
    { clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${radio}px at ${x}px ${y}px)`] },
    { duration: 650, easing: "cubic-bezier(.2,.8,.2,1)", pseudoElement: "::view-transition-new(root)" }));
};
mq.addEventListener?.("change", aplicarTema);

/* ---------- Leer respuestas en voz alta ---------- */
const sintesis = window.speechSynthesis || null;
let botonHablando = null;
const LATAM = ["es-419", "es-MX", "es-US", "es-CO", "es-AR", "es-CL", "es-PE", "es-HN", "es-GT", "es-CR", "es-VE", "es-EC", "es-DO", "es-PR", "es-UY", "es-PA", "es-NI", "es-SV", "es-BO", "es-PY"];
function vocesDe(id) {
  if (!sintesis) return [];
  const pref = id === "en" ? ["en-US"] : LATAM, base = id === "en" ? "en" : "es";
  const puntos = v => {
    const l = v.lang.replace("_", "-"); let p = pref.indexOf(l);
    p = p >= 0 ? 100 - p : (l.toLowerCase().startsWith(base) ? (l === "es-ES" ? 5 : 20) : -1);
    return p < 0 ? -1 : p + (/natural|online|neural|google/i.test(v.name) ? 50 : 0);
  };
  return sintesis.getVoices().filter(v => puntos(v) >= 0).sort((a, b) => puntos(b) - puntos(a));
}
function vozDispositivo(nombre) { const lista = vocesDe(idioma()); return lista.find(v => v.name === nombre) || lista[0] || null; }
let vocesNaturales = { disponible: false, voces: {} };
async function cargarVoces() { try { vocesNaturales = await (await api("/api/voces")).json(); } catch (e) { vocesNaturales = { disponible: false, voces: {} }; } llenarVoces(); }
function llenarVoces() {
  const sel = $("#selVoz"), elegida = leer("voz_" + idioma(), ""), naturales = vocesNaturales.disponible ? (vocesNaturales.voces[idioma()] || []) : [];
  sel.innerHTML = ""; sel.disabled = false;
  if (naturales.length) {
    const g = document.createElement("optgroup"); g.label = "Voces naturales (recomendado)";
    naturales.forEach(([id, nombre], i) => g.appendChild(new Option(nombre, "n:" + id, false, elegida === "n:" + id || (!elegida && i === 0))));
    sel.appendChild(g);
  }
  const lista = vocesDe(idioma());
  if (lista.length) {
    const g = document.createElement("optgroup"); g.label = "Voces del dispositivo";
    lista.forEach(v => g.appendChild(new Option(`${v.name} · ${v.lang}`, "d:" + v.name, false, elegida === "d:" + v.name)));
    sel.appendChild(g);
  }
  if (!sel.options.length) { sel.add(new Option("No hay voces disponibles en este dispositivo", "")); sel.disabled = true; }
}
$("#selVoz").onchange = e => guardar("voz_" + idioma(), e.target.value);
sintesis?.addEventListener?.("voiceschanged", llenarVoces);
function textoParaVoz(t) {
  return t.replace(/```[\s\S]*?```/g, " ").replace(/⚠️[^\n]*/g, "").replace(/\[(M|W)\d{1,2}\]/g, "")
    .replace(/\[([^\]]+)\]\((https?:[^)]+)\)/g, "$1").replace(/[*_`#>|]/g, "").replace(/^\s*[-•]\s+/gm, "")
    .replace(/^\s*(\d+)[.)]\s+/gm, (m, n) => (idioma() === "en" ? "Step " : "Paso ") + n + ": ")
    .replace(/[\[\]]/g, "").replace(/:\s*\n/g, ": ").replace(/\n+/g, ". ").replace(/\s+([.,;:!?])/g, "$1").replace(/([.!?;:])\s*\./g, "$1").replace(/\s+/g, " ").trim();
}
function trozos(t) {
  const frases = t.match(/[^.!?;]+[.!?;]*/g) || [t], salida = []; let actual = "";
  for (const f of frases) { if ((actual + f).length > 220 && actual) { salida.push(actual.trim()); actual = ""; } actual += f; }
  if (actual.trim()) salida.push(actual.trim());
  return salida;
}
function marcarBoton(btn, on) { if (!btn) return; btn.classList.toggle("on", on); btn.innerHTML = on ? ico("parar") + "Detener" : (btn.dataset.etq || ico("volumen") + "Escuchar"); }
const reproductor = new Audio();
const SILENCIO = "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=";
let tokenVoz = 0;
function detenerVoz() { tokenVoz++; sintesis?.cancel(); try { reproductor.pause(); } catch (e) {} marcarBoton(botonHablando, false); botonHablando = null; }
function agrupar(partes, max = 380) {
  const salida = []; let actual = "";
  for (const p of partes) { if ((actual + " " + p).length > max && actual) { salida.push(actual); actual = ""; } actual = (actual + " " + p).trim(); }
  if (actual) salida.push(actual);
  return salida;
}
async function pedirAudio(texto, voz) {
  const r = await api("/api/voz", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ texto, voz, velocidad: parseFloat(leer("velocidad", "1")) }) });
  return URL.createObjectURL(await r.blob());
}
async function hablarNatural(partes, voz, btn, token) {
  let siguiente = pedirAudio(partes[0], voz);
  for (let i = 0; i < partes.length; i++) {
    let url;
    try { url = await siguiente; } catch (e) { if (i === 0) throw e; break; }
    if (token !== tokenVoz) { URL.revokeObjectURL(url); return; }
    siguiente = i + 1 < partes.length ? pedirAudio(partes[i + 1], voz) : null;
    siguiente?.catch(() => {});
    await new Promise(ok => { reproductor.onended = reproductor.onerror = ok; reproductor.src = url; reproductor.play().catch(ok); });
    URL.revokeObjectURL(url);
    if (token !== tokenVoz) return;
  }
  if (token === tokenVoz) { marcarBoton(btn, false); botonHablando = null; }
}
function hablarDispositivo(texto, btn, nombre, token) {
  if (!sintesis) { avisar("Este navegador no puede leer en voz alta.", "aviso-a"); marcarBoton(btn, false); botonHablando = null; return; }
  const voz = vozDispositivo(nombre), lang = voz ? voz.lang : (idioma() === "en" ? "en-US" : "es-MX"), vel = parseFloat(leer("velocidad", "1"));
  const partes = trozos(texto);
  partes.forEach((p, i) => {
    const u = new SpeechSynthesisUtterance(p); u.lang = lang; u.rate = vel; if (voz) u.voice = voz;
    if (i === partes.length - 1) u.onend = () => { if (token === tokenVoz) { marcarBoton(btn, false); botonHablando = null; } };
    sintesis.speak(u);
  });
}
function hablar(texto, btn) {
  if (btn && botonHablando === btn) { detenerVoz(); return; }
  detenerVoz();
  const limpio = textoParaVoz(texto); if (!limpio) return;
  const elegida = leer("voz_" + idioma(), ""), token = tokenVoz;
  botonHablando = btn; marcarBoton(btn, true);
  // Se "desbloquea" el audio dentro del toque del usuario (necesario en iPhone)
  reproductor.src = SILENCIO; reproductor.play().catch(() => {});
  const natural = vocesNaturales.disponible && !elegida.startsWith("d:");
  if (natural) {
    const id = elegida.startsWith("n:") ? elegida.slice(2) : (vocesNaturales.voces[idioma()]?.[0]?.[0] || "");
    hablarNatural(agrupar(trozos(limpio)), id, btn, token).catch(() => {
      if (token !== tokenVoz) return;
      avisar("La voz natural no respondió; uso la voz del dispositivo.", "aviso-a");
      hablarDispositivo(limpio, btn, null, token);
    });
  } else hablarDispositivo(limpio, btn, elegida.startsWith("d:") ? elegida.slice(2) : null, token);
}
$("#probarVoz").onclick = e => { const b = e.currentTarget; b.dataset.etq = ico("volumen") + "Probar voz"; hablar(idioma() === "en" ? "Diagnosis: the drive shows an undervoltage fault. Check the supply voltage." : "Diagnóstico: el variador muestra una falla de subtensión. Revisa la tensión de alimentación.", b); };

/* ============================================================
   Arranque y acceso
   ============================================================ */
let yo = null, nombreApp = "Volta IA", servidor = { ollama: false };

async function arrancar() {
  if (window.top !== window.self) {
    // Dentro de otra página (por ejemplo, la vista de Hugging Face) el navegador bloquea la sesión: se abre aparte.
    $("#carga .centro").innerHTML = `<img src="/static/icono-192.png" alt=""><b>Volta IA</b><small>Para iniciar sesión, abre la app en su propia pestaña.</small><a class="btn primario" href="${location.href}" target="_blank" rel="noopener">Abrir Volta IA</a>`;
    return;
  }
  pintarIconos(); aplicarTema(); aplicarLetra(); aplicarIdioma(); marcar("#velocidades", leer("velocidad", "1"));
  const t0 = Date.now();
  let e = null;
  for (let intento = 0; intento < 40 && !e; intento++) {
    try { e = await (await fetch("/api/auth/estado", { credentials: "same-origin" })).json(); }
    catch (err) { $("#cargaTxt").textContent = "No hay conexión con el servidor. Reintentando…"; await espera(3000); }
  }
  if (!e) { $("#cargaTxt").textContent = "No se pudo conectar. Revisa que la PC servidor esté encendida."; return; }
  nombreApp = e.app || nombreApp; $$(".nombre-app").forEach(x => x.textContent = nombreApp); document.title = `${nombreApp} · Asistente de Variadores y Motores`;
  await espera(Math.max(0, 650 - (Date.now() - t0)));
  registroAbierto = e.registro !== false;
  if (e.usuario) entrarApp(e.usuario); else mostrarAcceso(e.configurado ? (location.hash === "#/registro" ? "registro" : "entrar") : "configurar");
  $("#carga").classList.add("fuera");
}

let registroAbierto = true;
function mostrarAcceso(modo, mensaje = "") {
  $("#app").hidden = true; $("#acceso").hidden = false;
  if (modo === "registro" && !registroAbierto) modo = "entrar";
  for (const [id, m] of [["#formEntrar", "entrar"], ["#formRegistro", "registro"], ["#formConfigurar", "configurar"]]) {
    const el = $(id), ver = modo === m;
    if (ver && el.hidden) { el.hidden = false; el.classList.remove("entra-form"); void el.offsetWidth; el.classList.add("entra-form"); } else if (!ver) el.hidden = true;
  }
  $("#irRegistro").hidden = !registroAbierto;
  $("#errEntrar").textContent = mensaje;
  animarAcceso();
  setTimeout(() => $({ entrar: "#fEntrar [name=usuario]", registro: "#fRegistro [name=nombre]", configurar: "#fConfigurar [name=nombre]" }[modo])?.focus(), 100);
}
document.addEventListener("click", e => { const b = e.target.closest("#acceso [data-ir]"); if (b) mostrarAcceso(b.dataset.ir); });
function sesionTerminada() {
  if (!yo) return;
  yo = null; detenerVoz(); if (grabando || reconoc) pararMic(true); vistaActual = null;
  dialogoAbierto?.cerrar(false);
  mostrarAcceso("entrar", "Tu sesión terminó. Vuelve a iniciar sesión.");
}
$$(".ver-clave").forEach(b => b.onclick = () => { const i = b.parentElement.querySelector("input"); const ver = i.type === "password"; i.type = ver ? "text" : "password"; b.innerHTML = ico(ver ? "ojoNo" : "ojo"); });

function cargando(btn, on, txt) { if (on) { btn.dataset.txt = btn.innerHTML; btn.disabled = true; btn.innerHTML = `<span class="girar"></span>${txt || ""}`; } else { btn.disabled = false; btn.innerHTML = btn.dataset.txt; } }

$("#fEntrar").onsubmit = async e => {
  e.preventDefault();
  const f = e.target, btn = $("button.primario", f); $("#errEntrar").textContent = "";
  cargando(btn, true, "Entrando…");
  try {
    const r = await fetch("/api/auth/entrar", { method: "POST", headers: { "Content-Type": "application/json" }, credentials: "same-origin",
      body: JSON.stringify({ usuario: f.usuario.value.trim(), clave: f.clave.value, recordar: f.recordar.checked }) });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || "No se pudo entrar.");
    f.clave.value = ""; entrarApp(d.usuario, true);
  } catch (err) { $("#errEntrar").textContent = err.message === "Failed to fetch" ? "No hay conexión con el servidor." : err.message; $(".tarjeta-acceso").animate([{ transform: "translateX(0)" }, { transform: "translateX(-8px)" }, { transform: "translateX(8px)" }, { transform: "translateX(0)" }], { duration: 300 }); }
  finally { cargando(btn, false); }
};

function fuerzaClave(c) {
  let p = 0; if (c.length >= 8) p++; if (c.length >= 12) p++; if (/[a-z]/i.test(c) && /\d/.test(c)) p++; if (/[^a-z0-9]/i.test(c)) p++; if (/[A-Z]/.test(c) && /[a-z]/.test(c)) p++;
  return Math.min(p, 4);
}
function medidorFuerza(input, barra) {
  input.addEventListener("input", () => {
    const p = fuerzaClave(input.value), colores = ["#dc2626", "#dc2626", "#d97706", "#16a34a", "#16a34a"];
    barra.style.width = (input.value ? Math.max(1, p) * 25 : 0) + "%"; barra.style.background = colores[p];
  });
}
medidorFuerza($("#fConfigurar [name=clave]"), $("#fConfigurar .fuerza i"));
medidorFuerza($("#fRegistro [name=clave]"), $("#fRegistro .fuerza i"));
$("#fRegistro").onsubmit = async e => {
  e.preventDefault();
  const f = e.target, btn = $("button.primario", f), err = $("#errRegistro"); err.textContent = "";
  cargando(btn, true, "Creando tu cuenta…");
  try {
    const r = await fetch("/api/auth/registro", { method: "POST", headers: { "Content-Type": "application/json" }, credentials: "same-origin",
      body: JSON.stringify({ nombre: f.nombre.value, correo: f.correo.value.trim(), clave: f.clave.value, cargo: f.cargo.value }) });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || "No se pudo crear la cuenta.");
    f.reset(); entrarApp(d.usuario, true);
    try { localStorage.removeItem("tourVisto"); } catch (x) {}

  } catch (er) {
    err.textContent = er.message === "Failed to fetch" ? "No hay conexión con el servidor." : er.message;
    $(".tarjeta-acceso").animate([{ transform: "translateX(0)" }, { transform: "translateX(-8px)" }, { transform: "translateX(8px)" }, { transform: "translateX(0)" }], { duration: 300 });
  } finally { cargando(btn, false); }
};
$("#fConfigurar").onsubmit = async e => {
  e.preventDefault();
  const f = e.target, btn = $("button.primario", f), err = $("#errConfigurar"); err.textContent = "";
  if (f.clave.value !== f.clave2.value) { err.textContent = "Las contraseñas no coinciden."; return; }
  cargando(btn, true, "Creando la cuenta…");
  try {
    const r = await fetch("/api/auth/configurar", { method: "POST", headers: { "Content-Type": "application/json" }, credentials: "same-origin",
      body: JSON.stringify({ nombre: f.nombre.value, cargo: f.cargo.value, usuario: f.usuario.value.trim(), clave: f.clave.value }) });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || "No se pudo crear la cuenta.");
    entrarApp(d.usuario);
    setTimeout(() => avisar("¡Listo! Ya eres el administrador. Crea las cuentas de los técnicos en Usuarios.", "ok", 7000), 600);
  } catch (er) { err.textContent = er.message; }
  finally { cargando(btn, false); }
};

/* ============================================================
   Osciloscopio: lo que hace un variador, dibujado en vivo.
   Pulsos PWM (comparación seno-triángulo) y la corriente senoidal que resulta en el motor.
   ============================================================ */
// Animaciones: se controlan desde Ajustes (por defecto completas). El ajuste del sistema no las apaga solo.
const sinMovimiento = leer("movimiento", "completo") === "reducido";
document.documentElement.classList.toggle("menos-mov", sinMovimiento);
const TRAZO = '<svg class="trazo" viewBox="0 0 48 16" aria-hidden="true"><path d="M0 8 C4 0 8 0 12 8 S20 16 24 8 S32 0 36 8 S44 16 48 8"/></svg>';
function osciloscopio(cv, o = {}) {
  if (!cv) return null;
  const cx = cv.getContext("2d"), dpr = Math.min(devicePixelRatio || 1, 2);
  const op = { ciclos: 2.2, portadora: 21, rejilla: true, velocidad: .00035, fases: 1, amp: .32, ...o };
  let W = 0, H = 0, vivo = true, id = 0, faseAcum = 0, tPrev = performance.now();
  const t0 = performance.now();
  const tam = () => { const r = cv.getBoundingClientRect(); W = cv.width = Math.max(1, Math.round(r.width * dpr)); H = cv.height = Math.max(1, Math.round(r.height * dpr)); };
  new ResizeObserver(tam).observe(cv); tam();
  const color = (n, d) => getComputedStyle(cv).getPropertyValue(n).trim() || d;
  const dibujar = ahora => {
    if (!vivo) return;
    op.alDibujar?.(ahora);
    if (cv.isConnected && cv.offsetParent !== null && W > 2 && !document.hidden) {
      if (op.frec) { faseAcum += (ahora - tPrev) * op.velocidad * (op.frec() / 60); tPrev = ahora; }
      const fase = sinMovimiento ? .6 : op.frec ? faseAcum : (ahora - t0) * op.velocidad;
      const cPwm = color("--osc-pwm", "rgba(242,169,0,.4)"), cSen = color("--osc-seno", "#8fb0ff"), cRej = color("--osc-rejilla", "rgba(255,255,255,.07)");
      cx.clearRect(0, 0, W, H);
      const fr = op.frec ? Math.max(.02, op.frec() / 60) : 1;   // fracción de la frecuencia nominal
      const mid = H / 2, amp = H * op.amp * (op.frec ? .25 + .75 * fr : 1), k = (Math.PI * 2 * op.ciclos * (op.frec ? .25 + .75 * fr : 1)) / W;
      if (op.rejilla) {   // retícula del osciloscopio: 10 × 8 divisiones
        cx.strokeStyle = cRej; cx.lineWidth = dpr; cx.beginPath();
        for (let i = 1; i < 10; i++) { const x = Math.round(W * i / 10) + .5; cx.moveTo(x, 0); cx.lineTo(x, H); }
        for (let j = 1; j < 8; j++) { const y = Math.round(H * j / 8) + .5; cx.moveTo(0, y); cx.lineTo(W, y); }
        cx.stroke();
      }
      // Pulsos PWM de la fase U: alto cuando la referencia senoidal supera la portadora triangular
      cx.strokeStyle = cPwm; cx.lineWidth = 1.3 * dpr; cx.lineJoin = "miter"; cx.beginPath();
      let antes = null;
      for (let x = 0; x <= W; x += dpr) {
        const ref = Math.sin(x * k - fase * 6) * .9 * (op.frec ? .2 + .8 * fr : 1);   // índice de modulación ∝ f (V/f)
        const u = (x / W * op.ciclos * op.portadora) % 1;
        const tri = 2 * Math.abs(u * 2 - 1) - 1;
        const y = mid - (ref > tri ? 1 : -1) * amp * 1.12;
        if (antes === null) cx.moveTo(x, y);
        else if (y !== antes) { cx.lineTo(x, antes); cx.lineTo(x, y); }
        antes = y;
      }
      cx.lineTo(W, antes); cx.stroke();
      // Corriente resultante (la fundamental) en una o tres fases
      for (let f = op.fases - 1; f >= 0; f--) {
        cx.strokeStyle = f === 0 ? cSen : color("--osc-seno-2", cSen);
        cx.globalAlpha = f === 0 ? 1 : .45;
        cx.lineWidth = (f === 0 ? 2.2 : 1.3) * dpr; cx.beginPath();
        for (let x = 0; x <= W; x += 2 * dpr) { const y = mid - Math.sin(x * k - fase * 6 - f * 2.0944) * amp; x ? cx.lineTo(x, y) : cx.moveTo(x, y); }
        cx.stroke();
      }
      cx.globalAlpha = 1;
    }
    if (!sinMovimiento) id = requestAnimationFrame(dibujar);
  };
  id = requestAnimationFrame(dibujar);
  if (sinMovimiento) new ResizeObserver(() => requestAnimationFrame(dibujar)).observe(cv);
  return () => { vivo = false; cancelAnimationFrame(id); };
}
/* Motor virtual: arranca con una rampa de aceleración (0 → 60 Hz) como un variador real.
   La frecuencia mueve el osciloscopio (V/f constante), el rotor y las lecturas del display. */
function motorVirtual({ rampa = 4200, nominal = 60, polos = 4, desliz = .028, alCambiar } = {}) {
  let t0 = null, f = 0, ang = 0, prev = 0;
  const m = {
    get f() { return f; },
    arrancar() { t0 = performance.now(); },
    paso(ahora) {
      if (t0 === null) t0 = ahora;
      const k = sinMovimiento ? 1 : Math.min(1, (ahora - t0) / rampa);
      const curva = k < 1 ? k * k * (3 - 2 * k) : 1;   // rampa en S
      f = nominal * curva + (k >= 1 && !sinMovimiento ? Math.sin(ahora / 900) * .08 : 0);
      ang = (ang + (ahora - (prev || ahora)) * f * .006) % 360; prev = ahora;
      alCambiar?.(f, f * 120 / polos * (1 - desliz * Math.min(1, f / nominal)), ang, k >= 1);
    }
  };
  return m;
}
/* ============================================================
   Intro: rayos, engrane que arranca, título y rampa de 0 a 60 Hz
   ============================================================ */
(function intro() {
  const raiz = document.documentElement, caja = $("#intro");
  if (!caja || !raiz.classList.contains("con-intro")) { caja?.remove(); return; }
  if (sinMovimiento) { raiz.classList.remove("con-intro"); caja.remove(); return; }
  $(".dientes", caja).innerHTML = Array.from({ length: 12 }, (_, i) => `<rect x="54" y="14" width="12" height="16" rx="3" transform="rotate(${i * 30} 60 60)"/>`).join("");
  const cv = $("#introRayos"), cx = cv.getContext("2d"), dpr = Math.min(devicePixelRatio || 1, 2);
  const tam = () => { cv.width = innerWidth * dpr; cv.height = innerHeight * dpr; };
  tam(); addEventListener("resize", tam);
  // Rayo: segmentos con desplazamiento aleatorio (subdivisión del punto medio) y ramas
  function rayo(x1, y1, x2, y2, grueso, alfa) {
    let pts = [[x1, y1], [x2, y2]];
    for (let n = 0, d = Math.hypot(x2 - x1, y2 - y1) / 4; n < 6; n++, d /= 2) {
      const nuevos = [pts[0]];
      for (let i = 1; i < pts.length; i++) {
        const [a, b] = [pts[i - 1], pts[i]];
        nuevos.push([(a[0] + b[0]) / 2 + (Math.random() - .5) * d, (a[1] + b[1]) / 2 + (Math.random() - .5) * d], b);
      }
      pts = nuevos;
    }
    cx.save(); cx.globalAlpha = alfa; cx.lineCap = "round"; cx.lineJoin = "round";
    for (const [ancho, color, blur] of [[grueso * 5, "rgba(120,160,255,.25)", 30], [grueso * 2, "rgba(190,210,255,.7)", 12], [grueso, "#fff", 0]]) {
      cx.shadowColor = "#9db8ff"; cx.shadowBlur = blur * dpr; cx.strokeStyle = color; cx.lineWidth = ancho * dpr;
      cx.beginPath(); pts.forEach(([x, y], i) => i ? cx.lineTo(x, y) : cx.moveTo(x, y)); cx.stroke();
    }
    cx.restore();
    if (grueso > 1.2) for (let k = 0; k < 2; k++) {   // ramas
      const [bx, by] = pts[Math.floor(pts.length * (.3 + Math.random() * .4))];
      rayo(bx, by, bx + (Math.random() - .5) * cv.width * .25, by + Math.random() * cv.height * .2, grueso * .45, alfa * .8);
    }
  }
  let descargas = 0, vivo = true;
  function descarga() {
    if (!vivo) return;
    const W = cv.width, H = cv.height, cxm = W / 2, cym = H * .38;
    const lado = descargas % 2 ? 1 : -1;
    cx.clearRect(0, 0, W, H);
    rayo(cxm + lado * W * (.25 + Math.random() * .2), 0, cxm + lado * 30 * dpr, cym - 20 * dpr, 2.4, 1);
    caja.classList.remove("destello"); void caja.offsetWidth; caja.classList.add("destello");
    descargas++;
    let a = 1;
    (function apagar() { if (!vivo) return; a -= .08; cv.style.opacity = Math.max(0, a); if (a > 0) requestAnimationFrame(apagar); else cx.clearRect(0, 0, W, H); })();
    cv.style.opacity = 1;
  }
  [250, 650, 1000].forEach(ms => setTimeout(descarga, ms));
  setTimeout(() => caja.classList.add("encendido"), 1050);
  // Rampa 0 → 60 Hz en la onda de abajo
  const motor = motorVirtual({ rampa: 2300, alCambiar: (f, n, ang, listo) => {
    $("#introHz").textContent = f.toFixed(1);
    $("#introEstado").textContent = listo ? "LISTO" : "ARRANCANDO";
    caja.style.setProperty("--avance", Math.min(1, f / 60));
    caja.classList.toggle("listo", listo);
  } });
  let paraOnda = null;
  setTimeout(() => { motor.arrancar(); paraOnda = osciloscopio($("#introOnda"), { ciclos: 3, portadora: 15, fases: 3, amp: .28, rejilla: false, frec: () => motor.f, alDibujar: t => motor.paso(t) }); }, 1500);
  const salir = () => {
    if (!vivo) return; vivo = false;
    try { sessionStorage.setItem("introVista", "1"); } catch (e) {}
    caja.classList.add("salir");
    setTimeout(() => { paraOnda?.(); caja.remove(); raiz.classList.remove("con-intro"); removeEventListener("resize", tam); }, 750);
  };
  setTimeout(salir, 4600);
  $(".intro-saltar", caja).onclick = salir;
  caja.addEventListener("click", e => { if (!e.target.closest(".intro-saltar")) salir(); });
  addEventListener("keydown", function k(e) { if (e.key === "Escape" || e.key === "Enter" || e.key === " ") { salir(); removeEventListener("keydown", k); } });
})();

let paraAcceso = null, paraHero = null, motorHero = null, motorAcceso = null;
function animarAcceso() {
  if (paraAcceso) { motorAcceso?.arrancar(); return; }
  motorAcceso = motorVirtual({ rampa: 5000, alCambiar: f => { const e = $("#accHz"); if (e) e.textContent = f.toFixed(1); } });
  paraAcceso = osciloscopio($("#lienzoAcceso"), { ciclos: 1.6, portadora: 15, fases: 3, amp: .2, frec: () => motorAcceso.f, alDibujar: t => motorAcceso.paso(t) });
}
function dibujarRotor() {
  const g = $("#rotor"); if (!g || g.childElementCount) return;
  // Rotor de jaula de ardilla visto de frente: 12 barras alrededor del eje
  g.innerHTML = Array.from({ length: 12 }, (_, i) => `<rect x="-3" y="-34" width="6" height="16" rx="2" transform="rotate(${i * 30})"/>`).join("") + '<circle r="20" class="nucleo"/>';
}
function animarHero() {
  dibujarRotor();
  if (motorHero) { motorHero.arrancar(); return; }
  const hz = $("#lecHz"), rpm = $("#lecRpm"), est = $("#lecEstado"), rot = $("#rotor"), caja = $(".osc-hero-caja");
  motorHero = motorVirtual({ alCambiar: (f, n, ang, listo) => {
    hz.textContent = f.toFixed(1); rpm.textContent = Math.round(n);
    rot.setAttribute("transform", `rotate(${ang.toFixed(1)})`);
    est.textContent = listo ? "RUN" : f < .5 ? "STOP" : "ACEL";
    caja.classList.toggle("en-marcha", listo);
  } });
  paraHero = osciloscopio($(".osc-hero"), { ciclos: 2, portadora: 13, rejilla: false, amp: .3, fases: 3, frec: () => motorHero.f, alDibujar: t => motorHero.paso(t) });
  $(".osc-hero-caja").onclick = () => motorHero.arrancar();   // tocar el tablero vuelve a arrancar el motor
}

/* ============================================================
   Dentro de la app
   ============================================================ */
function pintarYo() {
  $$("[data-nombre]").forEach(x => x.textContent = yo.nombre);
  $$("[data-usuario]").forEach(x => x.textContent = "@" + yo.usuario + (yo.cargo ? " · " + yo.cargo : ""));
  $$("[data-rol]").forEach(x => x.textContent = yo.rol === "admin" ? "Administrador" : "Técnico");
  $$("[data-avatar]").forEach(x => x.textContent = iniciales(yo.nombre));
  document.body.classList.toggle("es-admin", yo.rol === "admin");
  const f = $("#fPerfil"); f.nombre.value = yo.nombre; f.cargo.value = yo.cargo || ""; f.correo.value = yo.correo || "";
}
function animarMenu() {
  if (sinMovimiento) return;
  $$("#nav .nav-item, #nav .nav-sec").forEach((el, i) => { el.style.setProperty("--d", (i * 35 + 120) + "ms"); el.classList.remove("entra-menu"); void el.offsetWidth; el.classList.add("entra-menu"); });
}
function arranqueVisual() {
  if (sinMovimiento) return;
  const d = document.createElement("div"); d.className = "arranque";
  d.innerHTML = `<div class="arr-centro"><img src="/static/icono-192.png" alt=""><div class="arr-barra"><i></i></div><small>Arrancando el sistema…</small></div>`;
  document.body.appendChild(d);
  setTimeout(() => d.classList.add("fuera"), 900); setTimeout(() => d.remove(), 1400);
}
function entrarApp(usuario, recienEntrado = false) {
  if (recienEntrado) arranqueVisual();
  setTimeout(animarMenu, recienEntrado ? 900 : 50);
  setTimeout(() => ofrecerTour(), recienEntrado ? 2600 : 1800);
  yo = usuario; pintarYo(); cargarVoces();
  $("#acceso").hidden = true; $("#app").hidden = false;
  if (!location.hash || location.hash === "#") location.hash = "#/inicio"; else enrutar();
  revisarServidor();
  if (recienEntrado && !yo.debe_cambiar) avisar(`Bienvenido, ${yo.nombre.split(" ")[0]}.`, "ok");
  if (yo.debe_cambiar) cambiarClave(true);
}
async function salir() {
  try { await fetch("/api/auth/salir", { method: "POST", credentials: "same-origin" }); } catch (e) {}
  yo = null; detenerVoz(); actual = null; casosCache = []; col.innerHTML = ""; vistaActual = null; location.hash = "";
  mostrarAcceso("entrar");
  avisar("Cerraste sesión.", "info");
}
async function cambiarClave(obligatorio = false) {
  const r = await dialogo({
    icono: "llave", titulo: obligatorio ? "Crea tu contraseña" : "Cambiar contraseña", fijo: obligatorio,
    html: `${obligatorio ? '<p>Entraste con una contraseña temporal. Crea una nueva que solo tú conozcas.</p>' : ""}
      <form class="form-ajustes">
        <label class="campo">${obligatorio ? "Contraseña temporal" : "Contraseña actual"}<input class="entrada" type="password" name="actual" required autocomplete="current-password"></label>
        <label class="campo">Contraseña nueva<input class="entrada" type="password" name="nueva" required autocomplete="new-password"><div class="fuerza"><i></i></div><small>Mínimo 8 caracteres, con letras y números.</small></label>
        <label class="campo">Repetir contraseña nueva<input class="entrada" type="password" name="nueva2" required autocomplete="new-password"></label>
        <div class="error-txt"></div>
      </form>`,
    botones: obligatorio ? [{ txt: "Guardar contraseña", clase: "primario", valor: true }] : [{ txt: "Cancelar", valor: false }, { txt: "Guardar contraseña", clase: "primario", valor: true }],
    alEnviar: async d => {
      if (d.nueva !== d.nueva2) throw new Error("Las contraseñas nuevas no coinciden.");
      const r = await json("/api/auth/clave", "POST", { actual: d.actual, nueva: d.nueva });
      yo = r.usuario; return true;
    },
  });
  if (r) avisar("Contraseña actualizada.", "ok");
}
// El medidor se conecta cuando la ventana ya está pintada
new MutationObserver(() => { const n = $("#modal [name=nueva]"); if (n && !n.dataset.m) { n.dataset.m = 1; medidorFuerza(n, $("#modal .fuerza i")); } }).observe($("#modal [data-cuerpo]"), { childList: true });

$("#fPerfil").onsubmit = async e => {
  e.preventDefault();
  try { const r = await json("/api/auth/perfil", "PATCH", { nombre: e.target.nombre.value, cargo: e.target.cargo.value, correo: e.target.correo.value }); yo = r.usuario; pintarYo(); avisar("Perfil actualizado.", "ok"); }
  catch (er) { if (er.message !== "sesion") avisar(er.message, "error"); }
};
$("#salirNav").onclick = salir;
document.addEventListener("click", e => {
  const a = e.target.closest("[data-accion]");
  if (a) { $("#menuUsuario").hidden = true; ({ salir, clave: () => cambiarClave(), instalar, tour: () => iniciarTour() })[a.dataset.accion]?.(); }
  if (!e.target.closest(".menu-usuario")) $("#menuUsuario").hidden = true;
});
$("#btnUsuario").onclick = () => { $("#menuUsuario").hidden = !$("#menuUsuario").hidden; };

/* ---------- Navegación ---------- */
const VISTAS = {
  inicio: { sec: "#vInicio", titulo: "Inicio", sub: () => new Date().toLocaleDateString("es", { weekday: "long", day: "numeric", month: "long" }), cargar: cargarPanel },
  diagnostico: { sec: "#vDiagnostico", titulo: "Diagnóstico", sub: () => "Describe la falla, manda una foto o háblale a la IA", cargar: entrarDiagnostico },
  casos: { sec: "#vCasos", titulo: "Casos", sub: () => "Historial de diagnósticos", cargar: cargarCasos },
  hojas: { sec: "#vHojas", titulo: "Hojas de mantenimiento", sub: () => "Órdenes de trabajo generadas", cargar: cargarHojas },
  estadisticas: { sec: "#vEstadisticas", titulo: "Estadísticas", sub: () => "Análisis de fallas y equipos", cargar: cargarEstadisticas },
  equipos: { sec: "#vEquipos", titulo: "Equipos", sub: () => "Inventario con código QR", cargar: cargarEquipos },
  manuales: { sec: "#vManuales", titulo: "Manuales", sub: () => "Base de conocimiento", cargar: cargarManuales },
  usuarios: { sec: "#vUsuarios", titulo: "Usuarios", sub: () => "Administración de cuentas", cargar: cargarUsuarios, admin: true },
  ajustes: { sec: "#vAjustes", titulo: "Ajustes", sub: () => "Cuenta, apariencia y voz", cargar: cargarAjustes },
};
let vistaActual = null;
function enrutar() {
  if (!yo) return;
  const [, nombre = "inicio", param] = location.hash.split("/");
  let v = VISTAS[nombre] ? nombre : "inicio";
  if (VISTAS[v].admin && yo.rol !== "admin") v = "inicio";
  const cfg = VISTAS[v];
  if (vistaActual !== v) {
    const orden = Object.keys(VISTAS), dir = orden.indexOf(v) >= orden.indexOf(vistaActual) ? "abajo" : "arriba";
    $$(".vista").forEach(s => s.hidden = true);
    const sec = $(cfg.sec); sec.hidden = false;
    sec.dataset.desde = dir; sec.classList.remove("entra"); void sec.offsetWidth; sec.classList.add("entra");
    vistaActual = v;
  }
  $("#tituloVista").textContent = cfg.titulo; $("#subVista").textContent = cfg.sub();
  $$(".nav-item").forEach(a => a.classList.toggle("on", a.dataset.v === v));
  moverIndicador();
  $$("#tabbar button").forEach(b => b.classList.toggle("on", b.dataset.v === v));
  document.body.classList.remove("nav-abierto");
  document.body.classList.toggle("en-chat", v === "diagnostico");
  if (v !== "diagnostico") detenerVoz();
  cfg.cargar(param);
}
addEventListener("hashchange", enrutar);
/* Luz que sigue al cursor sobre paneles y tarjetas */
if (matchMedia("(pointer: fine)").matches) document.addEventListener("pointermove", e => {
  const el = e.target.closest(".panel, .ejemplo, .fila-caso, .kpi, .tarjeta-acceso");
  if (!el) return;
  const r = el.getBoundingClientRect();
  el.style.setProperty("--mx", (e.clientX - r.left) + "px"); el.style.setProperty("--my", (e.clientY - r.top) + "px");
}, { passive: true });
/* Aparecer al hacer scroll: los paneles de cada sección entran cuando se ven */
const alVer = "IntersectionObserver" in window ? new IntersectionObserver(es => es.forEach(x => { if (x.isIntersecting) { x.target.classList.add("visto"); alVer.unobserve(x.target); } }), { threshold: .08 }) : null;
function observarPaneles(raiz = document) { if (!alVer || sinMovimiento) return; $$(".vista .panel:not(.visto), .vista .kpi:not(.visto)", raiz).forEach(p => { p.classList.add("por-ver"); alVer.observe(p); }); }
let pendientePaneles = false;
new MutationObserver(() => { if (pendientePaneles) return; pendientePaneles = true; requestAnimationFrame(() => { pendientePaneles = false; observarPaneles(); }); })
  .observe(document.getElementById("app") || document.body, { childList: true, subtree: true });

/* Onda al tocar: responde al toque en botones, menú y tarjetas */
document.addEventListener("pointerdown", e => {
  if (sinMovimiento) return;
  const el = e.target.closest(".btn, .nav-item, .ejemplo, .fila-caso, .item-caso, #tabbar button, .accion");
  if (!el || el.disabled) return;
  const r = el.getBoundingClientRect(), d = Math.max(r.width, r.height) * 2.2, o = document.createElement("span");
  o.className = "onda-toque"; o.style.cssText = `width:${d}px;height:${d}px;left:${e.clientX - r.left - d / 2}px;top:${e.clientY - r.top - d / 2}px`;
  if (getComputedStyle(el).position === "static") el.style.position = "relative";
  el.style.overflow = "hidden"; el.appendChild(o); setTimeout(() => o.remove(), 600);
});
/* Indicador del menú: se desliza hasta la sección activa */
function moverIndicador() {
  const nav = $("#nav"), on = $(".nav-item.on", nav);
  let ind = $(".indicador-nav", nav);
  if (!ind) { ind = document.createElement("i"); ind.className = "indicador-nav"; nav.appendChild(ind); }
  if (!on || !on.offsetParent) { ind.style.opacity = 0; return; }
  const r = on.getBoundingClientRect(), rn = nav.getBoundingClientRect();
  ind.style.opacity = 1;
  ind.style.transform = `translateY(${r.top - rn.top + nav.scrollTop}px)`;
  ind.style.height = r.height + "px";
}
addEventListener("resize", () => moverIndicador());
$("#btnMenu").onclick = () => document.body.classList.toggle("nav-abierto");
$("#velo").onclick = () => document.body.classList.remove("nav-abierto");
$$("#tabbar button").forEach(b => b.onclick = () => { if (b.dataset.v === "mas") document.body.classList.add("nav-abierto"); else location.hash = "#/" + b.dataset.v; });

/* ---------- Estado del servidor ---------- */
async function revisarServidor() {
  try {
    servidor = await (await fetch("/api/estado", { credentials: "same-origin" })).json();
    const p = $("#pastilla"); p.className = "pastilla-estado " + (servidor.ollama ? "ok" : "mal");
    $("span", p).textContent = servidor.ollama ? (servidor.modo === "nube" ? "IA en la nube" : "IA en línea") : "IA sin conexión";
    p.title = servidor.ollama ? `Modelo: ${servidor.modelo || "—"}` : (servidor.error || "La IA no responde");
  } catch (e) { const p = $("#pastilla"); p.className = "pastilla-estado mal"; $("span", p).textContent = "Sin servidor"; }
  if (vistaActual === "inicio") pintarEstadoSistema();
  return servidor;
}
setInterval(() => { if (yo) revisarServidor(); }, 30000);
function pintarEstadoSistema() {
  const s = servidor, docs = Object.values(s.base?.documentos || {}).reduce((a, b) => a + b, 0);
  const fila = (icono, titulo, detalle, est) => `<div class="estado-fila"><div class="ic">${ico(icono)}</div><div class="t"><b>${titulo}</b><small>${esc(detalle)}</small></div><span class="punto-e ${est}"></span></div>`;
  $("#estadoSistema").innerHTML =
    fila("cpu", s.modo === "nube" ? "IA en la nube" : "IA local (Ollama)", s.ollama ? (s.modelo || "—") : (s.error || "La IA no responde"), s.ollama ? "ok" : "mal") +
    fila("camara", "Visión (fotos y placas)", s.vision || "Falta el modelo de visión", s.vision ? "ok" : "medio") +
    fila("mic", "Voz a texto", s.voz ? (s.modo === "nube" ? "Whisper en la nube" : "Whisper en el servidor") : "No instalada en el servidor", s.voz ? "ok" : "medio") +
    fila("volumen", "Voz natural", s.voz_natural ? "Voces neuronales (Dalia, Jorge, Karla…)" : "Se usa la voz del dispositivo", s.voz_natural ? "ok" : "medio") +
    fila("base", "Base de conocimiento", `${docs} documentos · ${s.base?.fragmentos ?? 0} fragmentos · ${s.db || ""}`, docs ? "ok" : "medio");
}

/* ============================================================
   Panel de inicio
   ============================================================ */
function contar(el, fin) {
  const ini = parseInt(el.textContent) || 0, t0 = performance.now();
  const paso = t => { const k = Math.min(1, (t - t0) / 700); el.textContent = Math.round(ini + (fin - ini) * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(paso); };
  requestAnimationFrame(paso);
}
function filaCaso(c) {
  return `<button class="fila-caso" data-id="${c.id}"><div class="ic">${ico(c.estado === "resuelta" ? "resuelto" : "chat")}</div>
    <div class="t"><b>${esc(c.titulo)}</b><small>${hace(c.actualizada)}</small></div><span class="insignia ${c.estado}">${c.estado === "resuelta" ? "Resuelto" : "En seguimiento"}</span></button>`;
}
let panelVisto = false;
async function cargarPanel() {
  animarHero();
  if (!panelVisto && !sinMovimiento) { panelVisto = true; $("#vInicio").classList.add("escalonar"); setTimeout(() => $("#vInicio").classList.remove("escalonar"), 1600); }
  const h = new Date().getHours();
  $("#saludo").textContent = `${h < 12 ? "Buenos días" : h < 19 ? "Buenas tardes" : "Buenas noches"}, ${yo.nombre.split(" ")[0]}`;
  pintarEstadoSistema();
  try {
    const d = await (await api("/api/panel")).json();
    $("#saludoSub").textContent = d.abiertos ? `Tienes ${d.abiertos} caso${d.abiertos === 1 ? "" : "s"} en seguimiento. ¿Seguimos?` : "No tienes casos pendientes. ¿Qué equipo vamos a revisar hoy?";
    for (const k of ["abiertos", "resueltos", "hojas", "manuales"]) contar($(`[data-kpi=${k}]`), d[k]);
    actualizarCuenta(d.abiertos);
    const max = Math.max(1, ...d.actividad.map(x => x.casos)), total = d.actividad.reduce((a, x) => a + x.casos, 0);
    $("#totalActividad").textContent = `${total} caso${total === 1 ? "" : "s"} nuevo${total === 1 ? "" : "s"}`;
    $("#grafica").innerHTML = d.actividad.map((x, i) => {
      const dia = new Date(x.dia + "T12:00:00");
      return `<div class="col"><div class="barra-g ${x.casos ? "" : "cero"}" data-v="${x.casos} caso${x.casos === 1 ? "" : "s"}" style="height:${x.casos ? Math.max(8, x.casos / max * 100) : 3}%;animation-delay:${i * 30}ms"></div><small>${dia.toLocaleDateString("es", { weekday: "narrow" })}</small></div>`;
    }).join("");
    $("#recientes").innerHTML = d.recientes.length ? d.recientes.map(filaCaso).join("")
      : `<div class="vacio"><div class="ic">${ico("chat")}</div><b>Todavía no hay casos</b>Empieza un diagnóstico nuevo para verlo aquí.</div>`;
    $$("#recientes .fila-caso").forEach(b => b.onclick = () => location.hash = "#/diagnostico/" + b.dataset.id);
  } catch (e) { if (e.message !== "sesion") avisar("No se pudo cargar el panel: " + e.message, "error"); }
}
/* ============================================================
   Estadísticas
   ============================================================ */
let alcanceEst = "mios";
function duracion(h) {
  if (h == null) return "—";
  if (h < 1) return Math.max(1, Math.round(h * 60)) + " min";
  if (h < 48) return (Math.round(h * 10) / 10) + " h";
  return (Math.round(h / 24 * 10) / 10) + " días";
}
function barrasH(lista, total, vacio) {
  if (!lista.length) return `<p class="tenue-p">${vacio}</p>`;
  const max = Math.max(...lista.map(x => x.n));
  return `<div class="barras-h">` + lista.map((x, i) => {
    const pct = total ? Math.round(x.n / total * 100) : 0;
    return `<div class="fila-bh" title="${esc(x.nombre)}: ${x.n} caso${x.n === 1 ? "" : "s"}${total ? ` (${pct} %)` : ""}">
      <span class="nom">${esc(x.nombre)}</span>
      <span class="pista"><i style="width:${Math.max(3, x.n / max * 100)}%;animation-delay:${i * 50}ms"></i></span>
      <b>${x.n}</b></div>`;
  }).join("") + `</div>`;
}
async function cargarEstadisticas() {
  const seg = $("#alcanceEst");
  seg.hidden = yo.rol !== "admin";
  $$("#alcanceEst button").forEach(b => { b.classList.toggle("on", b.dataset.v === alcanceEst); b.onclick = () => { alcanceEst = b.dataset.v; cargarEstadisticas(); }; });
  try {
    const d = await (await api("/api/estadisticas" + (alcanceEst === "todos" ? "?todas=true" : ""))).json();
    contar($("[data-est=total]"), d.total); contar($("[data-est=tasa]"), d.tasa); contar($("[data-est=hojas]"), d.hojas);
    $("[data-est=mediana]").textContent = duracion(d.mediana_horas);
    const vacio = !d.total;
    $("#estVacio").hidden = !vacio; $("#estCuerpo").hidden = vacio;
    if (vacio) {
      $("#estVacio").innerHTML = `<div class="panel"><div class="vacio"><div class="ic">${ico("actividad")}</div><b>Todavía no hay datos</b>Cuando hagas diagnósticos, aquí vas a ver qué fallas se repiten y qué equipos fallan más.</div></div>`;
      return;
    }
    pintarPrediccion(alcanceEst === "todos");
    $("#estHallazgos").innerHTML = `<div class="panel-cab"><h3><span>${ico("cpu")}</span>Hallazgos</h3></div><div class="panel-cuerpo">` +
      (d.hallazgos.length ? `<ul>${d.hallazgos.map(h => `<li>${md(h)}</li>`).join("")}</ul>` : `<p class="tenue-p">Aún hay pocos casos para sacar conclusiones.</p>`) + `</div>`;
    $("#estTipos").innerHTML = barrasH(d.tipos, d.total, "Sin datos.");
    $("#estEquipos").innerHTML = barrasH(d.equipos, 0, "Escribe marca y modelo en tus casos (ej. “Yaskawa GA500”) para ver aquí qué equipos fallan más.");
    const max = Math.max(1, ...d.semanas.map(s => s.casos)), tot = d.semanas.reduce((a, s) => a + s.casos, 0);
    $("#estSemTotal").textContent = `${tot} en 8 semanas`;
    $("#estSemanas").innerHTML = d.semanas.map((s, i) => {
      const f = new Date(s.semana + "T12:00:00");
      return `<div class="col"><div class="barra-g ${s.casos ? "" : "cero"}" data-v="${s.casos} caso${s.casos === 1 ? "" : "s"} · ${s.resueltos} resuelto${s.resueltos === 1 ? "" : "s"}" style="height:${s.casos ? Math.max(8, s.casos / max * 100) : 3}%;animation-delay:${i * 40}ms"></div><small>${f.toLocaleDateString("es", { day: "numeric", month: "short" })}</small></div>`;
    }).join("");
    $("#estAlertas").innerHTML = d.alertas.length ? d.alertas.map(a => `<div class="alerta-est"><div class="ic">${ico("alerta")}</div><div><b>${esc(a.equipo)}</b>
      <small>${a.casos} casos · ${a.veces} de ${esc(a.tipo.toLowerCase())}. Revisa la causa raíz y programa una revisión preventiva.</small></div></div>`).join("")
      : `<p class="tenue-p">${ico("check")} Ningún equipo tiene fallas repetidas.</p>`;
  } catch (e) { if (e.message !== "sesion") avisar("No se pudieron cargar las estadísticas: " + e.message, "error"); }
}

/* ============================================================
   Equipos (inventario con QR) y predicción de fallas
   ============================================================ */
let listaEquipos = [];
const NIVEL = { alto: "Alto", medio: "Medio", bajo: "Bajo" };
// Estado del equipo en palabras simples (la predicción de fallas por debajo)
const ESTADO_EQ = { alto: ["Revisar pronto", "Ha fallado varias veces hace poco"], medio: ["Vigilar", "Tuvo fallas recientes"], bajo: ["Funcionando bien", "Sin fallas recientes"] };
const pastillaRiesgo = (nivel, pct) => `<span class="riesgo ${nivel}"><i></i>${(ESTADO_EQ[nivel] || ESTADO_EQ.bajo)[0]}${pct != null ? ` · ${pct} %` : ""}</span>`;
const icoEquipo = tipo => tipo === "Motor eléctrico" || tipo === "Servomotor" ? "motor" : "cpu";
async function cargarEquipos(id) {
  const ficha = id && /^\d+$/.test(id);
  $("#equiposLista").hidden = !!ficha; $("#equipoFicha").hidden = !ficha;
  if (ficha) return verEquipo(+id);
  try { listaEquipos = await (await api("/api/equipos")).json(); pintarEquipos(); }
  catch (e) { if (e.message !== "sesion") avisar("No se pudieron cargar los equipos: " + e.message, "error"); }
}
function pintarEquipos() {
  const q = ($("#buscarEquipos").value || "").toLowerCase();
  const filas = listaEquipos.filter(e => !q || [e.codigo, e.nombre, e.marca, e.modelo, e.ubicacion].join(" ").toLowerCase().includes(q));
  $(".pasos-eq").hidden = listaEquipos.length > 2;
  $(".buscar-eq").hidden = listaEquipos.length < 4;
  $("#tarjetasEquipos").innerHTML = filas.map((e, i) => `<button class="tarjeta-eq ${e.nivel}" data-id="${e.id}" style="animation-delay:${i * 45}ms">
      <span class="ic-eq">${ico(icoEquipo(e.tipo))}</span>
      <span class="txt-eq"><b>${esc(e.nombre)}</b><small>${esc([e.marca, e.modelo].filter(Boolean).join(" ") || e.tipo)}${e.ubicacion ? " · " + esc(e.ubicacion) : ""}</small></span>
      <span class="pie-eq"><span class="mono cod-eq">${esc(e.codigo)}</span><span class="estado-eq"><i></i>${ESTADO_EQ[e.nivel]?.[0] || "Funcionando bien"}</span></span>
    </button>`).join("");
  $$("#tarjetasEquipos .tarjeta-eq").forEach(b => b.onclick = () => location.hash = "#/equipos/" + b.dataset.id);
  const vacio = !filas.length;
  $("#vacioEquipos").hidden = !vacio;
  $("#vacioEquipos").innerHTML = vacio ? `<div class="panel"><div class="vacio"><div class="ic">${ico("motor")}</div><b>${listaEquipos.length ? "Ningún equipo coincide" : "Todavía no hay equipos"}</b>${listaEquipos.length ? "Prueba con otra palabra." : "Agrega tu primer variador o motor con el botón «Agregar equipo»."}</div></div>` : "";
}
$("#buscarEquipos").oninput = pintarEquipos;
function formEquipo(e = {}) {
  const tipos = [["Variador de frecuencia", "cpu", "Variador"], ["Motor eléctrico", "motor", "Motor"], ["Otro", "info", "Otro"]];
  const actual = e.tipo && !tipos.some(x => x[0] === e.tipo) ? "Otro" : (e.tipo || "Variador de frecuencia");
  const v = k => esc(e[k] || "");
  return `<form class="form-ajustes form-eq">
    <div class="campo">¿Qué es?<div class="tipos-eq">${tipos.map(([val, ic, txt]) => `<label><input type="radio" name="tipo" value="${val}"${val === actual ? " checked" : ""}><span>${ico(ic)}${txt}</span></label>`).join("")}</div></div>
    <label class="campo">Nombre<input class="entrada" name="nombre" required value="${v("nombre")}" placeholder="ej. Variador de la banda 2"></label>
    <div class="fila-2"><label class="campo">Marca<input class="entrada" name="marca" value="${v("marca")}" placeholder="ej. Yaskawa"></label><label class="campo">Modelo<input class="entrada" name="modelo" value="${v("modelo")}" placeholder="ej. GA500"></label></div>
    <label class="campo">¿Dónde está? <small class="tenue">(opcional)</small><input class="entrada" name="ubicacion" value="${v("ubicacion")}" placeholder="ej. Línea 2"></label>
    <details class="mas-datos"><summary>Más datos (opcional)</summary>
      <div class="fila-2"><label class="campo">Potencia<input class="entrada" name="potencia" value="${v("potencia")}" placeholder="15 HP"></label><label class="campo">N.º de serie<input class="entrada" name="serie" value="${v("serie")}"></label></div>
      <label class="campo">Código para la etiqueta<input class="entrada mono" name="codigo" value="${v("codigo")}" placeholder="Se pone solo, ej. VFD-01"></label>
      <label class="campo">Notas<input class="entrada" name="notas" value="${v("notas")}"></label>
    </details>
    <div class="error-txt"></div></form>`;
}
$("#nuevoEquipo").onclick = async () => {
  const r = await dialogo({ icono: "motor", titulo: "Agregar equipo", ancho: "520px", html: formEquipo(),
    botones: [{ txt: "Cancelar", valor: false }, { txt: "Agregar", clase: "primario", valor: true }],
    alEnviar: async d => (await json("/api/equipos", "POST", d)).id });
  if (r) { avisar("Equipo agregado. Ya puedes imprimir su QR.", "ok"); location.hash = "#/equipos/" + r; }
};
async function verEquipo(id) {
  const f = $("#equipoFicha");
  f.innerHTML = `<div class="vacio"><span class="girar"></span></div>`;
  try {
    const d = await (await api("/api/equipos/" + id)).json(), e = d.equipo, r = d.riesgo || { nivel: "bajo", riesgo: 0, factores: [] };
    const [estado, detalle] = ESTADO_EQ[r.nivel] || ESTADO_EQ.bajo;
    const consejo = { alto: "Conviene revisarlo esta semana.", medio: "Revísalo en el próximo mantenimiento.", bajo: "Sigue con su mantenimiento normal." }[r.nivel] || "";
    const dato = (k, v) => v ? `<div><small>${k}</small><b>${esc(v)}</b></div>` : "";
    f.innerHTML = `<a class="volver" href="#/equipos">${ico("derecha")}Equipos</a>
      <div class="cab-eq"><span class="ic-eq grande">${ico(icoEquipo(e.tipo))}</span><div><h1>${esc(e.nombre)}</h1><p>${esc([e.marca, e.modelo].filter(Boolean).join(" ") || e.tipo)}${e.ubicacion ? " · " + esc(e.ubicacion) : ""}</p></div>
        <div class="acc-ficha"><button class="btn primario" id="eqDiag">${ico("chat")}Reportar una falla</button><button class="btn" id="eqEditar">${ico("lapiz")}Editar</button>${yo.rol === "admin" ? `<button class="btn fantasma peligro" id="eqBorrar" title="Borrar">${ico("basura")}</button>` : ""}</div></div>
      <div class="rejilla-ficha">
        <div style="display:grid;gap:1.2rem;align-content:start">
          <div class="panel estado-grande ${r.nivel}"><div class="foco"><i></i></div><div><small>¿Cómo está?</small><b>${estado}</b><p>${esc(detalle)}. ${consejo}</p>
            ${r.casos ? `<p class="tenue-p">${r.casos} falla${r.casos === 1 ? "" : "s"} registrada${r.casos === 1 ? "" : "s"} · probabilidad de fallar el próximo mes: ${r.riesgo} %</p>` : ""}</div></div>
          <div class="panel"><div class="panel-cab"><h3>${ico("casos")}Fallas de este equipo</h3><small class="tenue">${d.casos.length}</small></div>
            <div class="lista-casos">${d.casos.length ? d.casos.map(filaCaso).join("") : `<div class="vacio"><div class="ic">${ico("check")}</div><b>Sin fallas registradas</b>Cuando reportes una falla de este equipo aparecerá aquí.</div>`}</div></div>
          ${[e.potencia, e.serie, e.notas].some(Boolean) ? `<div class="panel"><div class="panel-cab"><h3>${ico("info")}Más datos</h3></div><div class="panel-cuerpo datos-eq">${dato("Potencia", e.potencia)}${dato("N.º de serie", e.serie)}${dato("Notas", e.notas)}</div></div>` : ""}
        </div>
        <div class="panel etiqueta-qr"><div class="panel-cab"><h3>${ico("qr")}Su código QR</h3></div><div class="panel-cuerpo">
          <img src="/api/equipos/${e.id}/qr.svg" alt="Código QR de ${esc(e.nombre)}" width="220" height="220">
          <b class="mono">${esc(e.codigo)}</b>
          <p class="tenue-p" style="justify-content:center;text-align:center">Imprímelo y pégalo en el equipo. Al escanearlo con la cámara del cel se abre esta página.</p>
          <button class="btn primario" id="eqImprimir">${ico("imprimir")}Imprimir QR</button></div></div>
      </div>`;
    pintarIconos(f);
    $$(".fila-caso", f).forEach(b => b.onclick = () => location.hash = "#/diagnostico/" + b.dataset.id);
    $("#eqDiag").onclick = () => { location.hash = "#/diagnostico/nuevo"; setTimeout(() => { entrada.value = `Equipo ${e.codigo}${e.marca || e.modelo ? ` (${[e.marca, e.modelo].filter(Boolean).join(" ")})` : ""}${e.ubicacion ? `, ${e.ubicacion}` : ""}: `; entrada.focus(); entrada.dispatchEvent(new Event("input")); }, 250); };
    $("#eqEditar").onclick = async () => {
      const ok = await dialogo({ icono: "lapiz", titulo: "Editar equipo", ancho: "520px", html: formEquipo(e),
        botones: [{ txt: "Cancelar", valor: false }, { txt: "Guardar", clase: "primario", valor: true }],
        alEnviar: async x => { await json("/api/equipos/" + e.id, "PATCH", x); return true; } });
      if (ok) { avisar("Equipo actualizado.", "ok"); verEquipo(id); }
    };
    $("#eqBorrar")?.addEventListener("click", async () => {
      if (!await confirmar("Borrar equipo", `Se borra <b>${esc(e.nombre)}</b> de la lista. Sus fallas registradas no se borran.`, "Borrar", true)) return;
      await json("/api/equipos/" + e.id, "DELETE"); avisar("Equipo borrado.", "ok"); location.hash = "#/equipos";
    });
    $("#eqImprimir").onclick = () => {
      const w = open("", "_blank");
      if (!w) { avisar("Permite las ventanas emergentes para imprimir.", "aviso-a"); return; }
      w.document.write(`<!doctype html><title>QR ${esc(e.codigo)}</title><style>body{font-family:system-ui,sans-serif;display:grid;place-items:center;margin:0;min-height:100vh}
        .et{border:2px solid #000;border-radius:12px;padding:16px 20px;text-align:center;width:260px}.et img{width:220px;height:220px}.c{font:700 26px ui-monospace,monospace;margin-top:4px}
        .n{font-size:14px;margin-top:2px}.a{font-size:11px;color:#444;margin-top:8px}</style>
        <div class="et"><img src="${location.origin}/api/equipos/${e.id}/qr.svg"><div class="c">${esc(e.codigo)}</div><div class="n">${esc(e.nombre)}</div>
        <div class="a">${esc(nombreApp)} · Escanea para ver sus fallas</div></div><script>document.querySelector("img").onload=()=>setTimeout(()=>print(),150)<\/script>`);
      w.document.close();
    };
  } catch (err) {
    if (err.message === "sesion") return;
    f.innerHTML = `<div class="panel"><div class="vacio"><div class="ic">${ico("alerta")}</div><b>No se encontró el equipo</b>${esc(err.message)}<br><br><a class="btn" href="#/equipos">Ver equipos</a></div></div>`;
  }
}
async function pintarPrediccion(todas) {
  try {
    const d = await (await api("/api/prediccion" + (todas ? "?todas=true" : ""))).json();
    const lista = d.equipos.slice(0, 8);
    $("#estPrediccion").innerHTML = `<p class="modelo-ml">${ico(d.modelo.tipo === "entrenado" ? "cpu" : "info")}${esc(d.modelo.descripcion)}</p>` +
      (lista.length ? `<div class="tabla-env"><table class="tabla pred"><thead><tr><th>Equipo</th><th>Riesgo</th><th class="ocultar-m">Por qué</th></tr></thead><tbody>` +
        lista.map(e => `<tr${e.equipo_id ? ` class="clic" data-id="${e.equipo_id}"` : ""}><td><b>${esc(e.nombre)}</b>${e.codigo ? `<small class="mono"> ${esc(e.codigo)}</small>` : ""}</td>
          <td>${pastillaRiesgo(e.nivel, e.riesgo)}</td><td class="ocultar-m tenue">${esc(e.factores.join(" · "))}</td></tr>`).join("") + `</tbody></table></div>`
        : `<p class="tenue-p">Registra equipos o escribe marca y modelo en tus casos para ver su riesgo.</p>`) +
      `<details class="pesos"><summary>Qué pesa en el modelo</summary>${d.modelo.pesos.map(p => `<div><span>${esc(p.nombre)}</span><b>${p.peso > 0 ? "+" : ""}${p.peso}</b></div>`).join("")}</details>`;
    $$("#estPrediccion tr.clic").forEach(tr => tr.onclick = () => location.hash = "#/equipos/" + tr.dataset.id);
  } catch (e) { if (e.message !== "sesion") $("#estPrediccion").innerHTML = `<p class="tenue-p">No se pudo calcular la predicción.</p>`; }
}

function actualizarCuenta(n) {
  const c = $("#cuentaAbiertos"), antes = c.textContent;
  c.hidden = !n; c.textContent = n;
  if (antes && String(n) !== antes) { c.classList.remove("salta"); void c.offsetWidth; c.classList.add("salta"); }   // late cuando cambia
}
$("#refrescarEstado").onclick = () => revisarServidor().then(() => avisar("Estado actualizado.", "ok", 2000));
$("#heroPlaca").onclick = () => { placaPendiente = true; abrirCamara(); location.hash = "#/diagnostico/nuevo"; };
$("#heroDisplay").onclick = () => { placaPendiente = "display"; abrirCamara(); location.hash = "#/diagnostico/nuevo"; };

/* ============================================================
   Diagnóstico (chat)
   ============================================================ */
let actual = null, estadoActual = null, ocupado = false, usarWeb = leer("web", "1") === "1", pendienteImg = null, modoImagen = "auto", placaPendiente = false;
let casosCache = [];
const col = $("#col"), chat = $("#chat"), entrada = $("#entrada");

function entrarDiagnostico(param) {
  cargarCasosLat();
  if (param === "nuevo") { history.replaceState(null, "", "#/diagnostico"); nuevo(); }
  else if (param && param !== actual) abrir(param);
  else if (!param && !col.children.length) nuevo();
  setTimeout(() => { if (innerWidth > 860) entrada.focus(); }, 50);
}

/* Markdown seguro */
function enLinea(s) {
  s = esc(s);
  s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
  s = s.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
  s = s.replace(/(^|[^*])\*([^*\s][^*]*)\*/g, "$1<i>$2</i>");
  s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  s = s.replace(/\[([MW]\d{1,2})\]/g, '<span class="cita">$1</span>');
  return s;
}
function md(texto) {
  const lineas = texto.split("\n"); let html = "", lista = null, enCodigo = false, codigo = [], tabla = [];
  const volcarTabla = () => {
    if (!tabla.length) return;
    const filas = tabla.map(l => l.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map(c => c.trim()));
    const sep = f => f.every(c => /^:?-{2,}:?$/.test(c));
    let t = "<table>", cuerpo = filas;
    if (filas.length > 1 && sep(filas[1])) { t += "<thead><tr>" + filas[0].map(c => `<th>${enLinea(c)}</th>`).join("") + "</tr></thead>"; cuerpo = filas.slice(2); }
    t += "<tbody>" + cuerpo.filter(f => !sep(f)).map(f => "<tr>" + f.map(c => `<td>${enLinea(c)}</td>`).join("") + "</tr>").join("") + "</tbody></table>";
    html += t; tabla = [];
  };
  const cerrar = () => { if (lista) { html += `</${lista}>`; lista = null; } volcarTabla(); };
  for (const l of lineas) {
    if (l.trim().startsWith("```")) { if (enCodigo) { html += `<pre><code>${esc(codigo.join("\n"))}</code></pre>`; codigo = []; enCodigo = false; } else { cerrar(); enCodigo = true; } continue; }
    if (enCodigo) { codigo.push(l); continue; }
    if (/^\s*\|.*\|\s*$/.test(l)) { if (lista) { html += `</${lista}>`; lista = null; } tabla.push(l); continue; }
    volcarTabla();
    let m;
    if (!l.trim()) { cerrar(); continue; }
    if ((m = l.match(/^\s*#{1,4}\s+(.*)$/))) { cerrar(); html += `<h3>${enLinea(m[1])}</h3>`; continue; }
    // Sub-punto dentro de un paso numerado: va dentro del paso, sin romper la numeración
    if (lista === "ol" && (m = l.match(/^\s{2,}[-*•]\s+(.*)$/))) { html = html.replace(/<\/li>$/, `<ul class="sub"><li>${enLinea(m[1])}</li></ul></li>`); continue; }
    if ((m = l.match(/^\s*(\d+)[.)]\s+(.*)$/))) { if (lista !== "ol") { cerrar(); html += +m[1] > 1 ? `<ol start="${+m[1]}">` : "<ol>"; lista = "ol"; } html += `<li>${enLinea(m[2])}</li>`; continue; }
    if ((m = l.match(/^\s*[-*•]\s+(.*)$/))) { if (lista !== "ul") { cerrar(); html += "<ul>"; lista = "ul"; } html += `<li>${enLinea(m[1])}</li>`; continue; }
    cerrar(); html += `<p>${enLinea(l)}</p>`;
  }
  if (enCodigo) html += `<pre><code>${esc(codigo.join("\n"))}</code></pre>`;
  cerrar();
  return html;
}

function abajo() { chat.scrollTop = chat.scrollHeight; }
function galeria(cuerpo, fotos) {
  if (!fotos?.length || $(".galeria", cuerpo)) return;
  const g = document.createElement("div"); g.className = "galeria";
  g.innerHTML = `<div class="galeria-tit">${ico("imagen")}Imágenes de referencia</div><div class="tira"></div>`;
  for (const f of fotos) {
    const b = document.createElement("button"); b.className = "foto"; b.title = f.titulo || f.sitio || "";
    b.innerHTML = `<img src="${esc(f.miniatura)}" alt="${esc(f.titulo || "Imagen del equipo")}" loading="lazy" referrerpolicy="no-referrer">`;
    $("img", b).onerror = () => b.remove();
    b.onclick = () => verImagen(f.imagen, f.miniatura, f.titulo, f.url, f.sitio);
    $(".tira", g).appendChild(b);
  }
  const f = $(".fuentes", cuerpo); cuerpo.insertBefore(g, f || null);
}
function verImagen(src, respaldo, titulo, url, sitio) {
  const v = $("#visor"), img = $("img", v);
  img.onerror = () => { if (respaldo && img.src !== respaldo) img.src = respaldo; };
  img.referrerPolicy = "no-referrer"; img.src = src;
  $(".visor-pie", v).innerHTML = url ? `<span>${esc(titulo || "")}</span><a href="${esc(url)}" target="_blank" rel="noopener" onclick="event.stopPropagation()">${ico("externo")}${esc(sitio || "Ver la fuente")}</a>` : "";
  v.classList.add("abierto");
}
function pintarFuentes(cont, fuentes) {
  cont.innerHTML = "";
  for (const f of (fuentes || []).filter(x => x.tipo !== "imagen")) {
    const el = document.createElement(f.url ? "a" : "span"); el.className = "fuente";
    if (f.url) { el.href = f.url; el.target = "_blank"; el.rel = "noopener"; }
    let host = ""; try { host = f.url ? new URL(f.url).hostname.replace(/^www\./, "") : ""; } catch (e) {}
    const det = f.tipo === "manual" ? `${f.titulo}${f.pagina ? " · pág. " + f.pagina : ""}` : (f.titulo || host);
    el.innerHTML = `<b>${esc(f.id)}</b>${ico(f.tipo === "manual" ? "libro" : "globo")}${esc(det)}`; el.title = f.url || det;
    cont.appendChild(el);
  }
}
function bloqueVision(cuerpo, texto) {
  let d = $(".vision", cuerpo);
  if (!d) { d = document.createElement("details"); d.className = "vision"; d.innerHTML = `<summary>${ico("ojo")} Lo que vio la IA en la imagen</summary><div></div>`; cuerpo.appendChild(d); }
  $("div", d).textContent = texto;
}
function accionesRespuesta(cuerpo, obtener) {
  const barra = document.createElement("div"); barra.className = "acciones-msg";
  { const b = document.createElement("button"); b.className = "accion"; b.dataset.etq = ico("volumen") + "Escuchar"; b.innerHTML = b.dataset.etq; b.title = "Leer la respuesta en voz alta"; b.onclick = () => hablar(obtener(), b); barra.appendChild(b); }
  const c = document.createElement("button"); c.className = "accion"; c.innerHTML = ico("copiar") + "Copiar";
  c.onclick = async () => { try { await navigator.clipboard.writeText(obtener()); c.innerHTML = ico("check") + "Copiado"; setTimeout(() => c.innerHTML = ico("copiar") + "Copiar", 1500); } catch (e) { avisar("No se pudo copiar.", "error"); } };
  barra.appendChild(c);
  const pasos = pasosDe(obtener());
  if (pasos.length >= 2) {
    const g = document.createElement("button"); g.className = "accion guia-btn"; g.innerHTML = ico("rayo") + "Guíame paso a paso";
    g.title = "El Ing. Volta te acompaña paso por paso"; g.onclick = () => abrirGuia(pasos, obtener());
    barra.prepend(g);
  }
  cuerpo.appendChild(barra);
}
/* ============================================================
   Ing. Volta: asistente que guía la solución paso a paso
   ============================================================ */
// Saca los pasos de la respuesta: la lista numerada más larga (1. … 2. …), con sus sub-puntos
function pasosDe(md) {
  const lineas = String(md || "").split("\n"), listas = [];
  let actual = null;
  for (const l of lineas) {
    const m = l.match(/^\s{0,3}(\d+)[.)]\s+(.*)/);
    if (m) {
      if (!actual || +m[1] !== actual.ultimo + 1) { actual = { items: [], ultimo: 0 }; listas.push(actual); }
      actual.items.push(m[2]); actual.ultimo = +m[1];
    } else if (actual && /^\s+([-*•]|\d+[.)])\s+/.test(l) && actual.items.length) {
      actual.items[actual.items.length - 1] += "\n" + l.trim();
    } else if (actual && l.trim() && !/^\s/.test(l)) {
      actual = null;   // un párrafo corta la lista
    }
  }
  const mejor = listas.sort((a, b) => b.items.length - a.items.length)[0];
  return mejor && mejor.items.length >= 2 ? mejor.items.map(s => s.trim()).slice(0, 12) : [];
}
const VOLTA_SVG = `<svg class="volta-mascota" viewBox="0 0 120 120" aria-hidden="true">
  <ellipse cx="60" cy="112" rx="30" ry="5" class="sombra"/>
  <g class="cuerpo-m">
    <rect x="30" y="80" width="60" height="30" rx="14" class="torso"/>
    <path d="M52 86h16l-6 10h7l-12 12 3-9h-7z" class="rayito"/>
    <g class="cabeza">
      <rect x="22" y="34" width="76" height="52" rx="22" class="cara"/>
      <rect x="30" y="44" width="60" height="32" rx="14" class="visor"/>
      <g class="ojos"><rect x="42" y="53" width="10" height="13" rx="5"/><rect x="68" y="53" width="10" height="13" rx="5"/></g>
      <rect x="54" y="70" width="12" height="3" rx="1.5" class="boca"/>
      <path d="M20 40c0-17 18-28 40-28s40 11 40 28z" class="casco"/>
      <rect x="16" y="37" width="88" height="7" rx="3.5" class="ala"/>
      <path d="M62 15 54 29h6l-3 9 10-14h-6l3-9z" class="rayo-casco"/>
      <circle cx="22" cy="62" r="4" class="oreja"/><circle cx="98" cy="62" r="4" class="oreja"/>
    </g>
  </g>
</svg>`;
let guia = null;
function abrirGuia(pasos, textoCompleto) {
  cerrarGuia(true);
  const seguridad = /desenergiz|bloqueo|loto|abrir|medir|mide|tensi[oó]n|bus dc|condensador|capacitor/i.test(textoCompleto);
  const el = document.createElement("div"); el.className = "guia"; el.setAttribute("role", "dialog"); el.setAttribute("aria-label", "Ing. Volta te guía");
  el.innerHTML = `<div class="guia-fondo"></div>
    <div class="guia-panel">
      <div class="guia-cab">${VOLTA_SVG}<div class="globo"><b>Ing. Volta</b><span class="dice"></span></div>
        <button class="boton-r guia-voz" title="Leer cada paso en voz alta">${ico("volumen")}</button>
        <button class="boton-r guia-cerrar" title="Cerrar">${ico("x")}</button></div>
      <div class="guia-progreso">${pasos.map((_, i) => `<i data-i="${i}"></i>`).join("")}</div>
      <div class="guia-paso"></div>
      <div class="guia-acciones">
        <button class="btn" data-g="atras">${ico("derecha")}Anterior</button>
        <button class="btn" data-g="leer">${ico("volumen")}Leer</button>
        <button class="btn peligro-suave" data-g="nopude">No pude</button>
        <button class="btn primario" data-g="listo">${ico("check")}Listo</button>
      </div>
    </div>`;
  document.body.appendChild(el);
  const sonido = { leer: leer("guiaVoz", "no") === "si" };
  guia = { el, pasos, i: 0, seguridad, sonido, hablante: document.createElement("button"), mira: null };
  // La boca se mueve mientras habla
  guia.mira = setInterval(() => el.classList.toggle("hablando", guia?.hablante.classList.contains("on")), 150);
  $(".guia-voz", el).classList.toggle("on", sonido.leer);
  $(".guia-voz", el).onclick = e => {
    sonido.leer = !sonido.leer; guardar("guiaVoz", sonido.leer ? "si" : "no"); e.currentTarget.classList.toggle("on", sonido.leer);
    decir(sonido.leer ? "Te leo cada paso en voz alta." : "Listo, ya no leo en voz alta.");
    if (sonido.leer) hablar(textoParaVoz(`Paso ${guia.i + 1}. ${guia.pasos[guia.i]}`), guia.hablante); else detenerVoz();
  };
  $(".guia-fondo", el).onclick = () => cerrarGuia();
  $(".guia-cerrar", el).onclick = () => cerrarGuia();
  $("[data-g=atras]", el).onclick = () => irPaso(guia.i - 1);
  $("[data-g=listo]", el).onclick = () => { chispas($("[data-g=listo]", el)); irPaso(guia.i + 1); };
  $("[data-g=leer]", el).onclick = () => hablar(textoParaVoz(`Paso ${guia.i + 1}. ${guia.pasos[guia.i]}`), guia.hablante);
  $("[data-g=nopude]", el).onclick = () => {
    const paso = guia.pasos[guia.i].split("\n")[0].replace(/\*\*/g, "").slice(0, 160);
    const num = guia.i + 1;
    cerrarGuia();
    entrada.value = `No pude completar el paso ${num} («${paso}»). ¿Qué hago?`; ajustar(); actualizarEnviar(); entrada.focus();
    avisar("Te dejé el mensaje listo: agrega lo que viste y envíalo.", "info", 3500);
  };
  addEventListener("keydown", teclaGuia);
  requestAnimationFrame(() => el.classList.add("abierta"));
  irPaso(0, true);
}
function teclaGuia(e) {
  if (!guia) return;
  if (e.key === "Escape") cerrarGuia();
  else if (e.key === "ArrowRight") irPaso(guia.i + 1);
  else if (e.key === "ArrowLeft") irPaso(guia.i - 1);
}
function decir(txt) {
  const d = $(".dice", guia.el); d.classList.remove("escribe"); void d.offsetWidth;
  d.textContent = txt; d.classList.add("escribe");
}
function irPaso(n, primero = false) {
  if (!guia) return;
  const { el, pasos } = guia;
  if (n < 0) return;
  detenerVoz();
  if (n >= pasos.length) return finGuia();
  const dir = n >= guia.i ? "adelante" : "atras";
  guia.i = n;
  $$(".guia-progreso i", el).forEach((b, k) => { b.classList.toggle("hecho", k < n); b.classList.toggle("actual", k === n); });
  const caja = $(".guia-paso", el);
  caja.classList.remove("entra-adelante", "entra-atras"); void caja.offsetWidth;
  caja.innerHTML = `<small>Paso ${n + 1} de ${pasos.length}</small><div class="texto-paso">${md(pasos[n])}</div>`;
  caja.classList.add("entra-" + dir);
  $("[data-g=atras]", el).disabled = n === 0;
  $("[data-g=listo]", el).innerHTML = ico("check") + (n === pasos.length - 1 ? "Terminé" : "Listo");
  const frases = n === 0 ? (guia.seguridad ? "Antes de empezar: desenergiza y aplica bloqueo y etiquetado. ¡Vamos paso a paso!" : "¡Vamos paso a paso! Avísame cuando termines cada uno.")
    : n === pasos.length - 1 ? "Último paso, ya casi." : ["¡Bien! Sigamos.", "Perfecto, el siguiente.", "Vas muy bien.", "Excelente, continuemos."][n % 4];
  decir(frases);
  if (guia.sonido.leer && !primero) hablar(textoParaVoz(`Paso ${n + 1}. ${pasos[n]}`), guia.hablante);
}
function finGuia() {
  const { el } = guia;
  $$(".guia-progreso i", el).forEach(b => { b.classList.add("hecho"); b.classList.remove("actual"); });
  el.classList.add("final");
  decir("¡Terminaste todos los pasos!");
  const caja = $(".guia-paso", el);
  caja.classList.remove("entra-adelante"); void caja.offsetWidth; caja.classList.add("entra-adelante");
  caja.innerHTML = `<div class="fin-guia"><b>¿Se resolvió la falla?</b><p>Si el equipo ya funciona, cierro el caso. Si no, seguimos buscando la causa.</p></div>`;
  $(".guia-acciones", el).innerHTML = `<button class="btn" data-g="sigue">${ico("alerta")}Sigue fallando</button><button class="btn primario" data-g="resuelto">${ico("check")}¡Sí, ya funciona!</button>`;
  $("[data-g=sigue]", el).onclick = () => { cerrarGuia(); entrada.value = "Hice todos los pasos y la falla sigue."; ajustar(); actualizarEnviar(); entrada.focus(); };
  $("[data-g=resuelto]", el).onclick = e => {
    chispas(e.currentTarget, 26); el.classList.add("celebra"); decir("¡Excelente trabajo! 🎉");
    setTimeout(() => { cerrarGuia(); if (!$("#btnResuelto").hidden) $("#btnResuelto").click(); }, 1300);
  };
}
function cerrarGuia(inmediato = false) {
  if (!guia) return;
  const { el, mira } = guia; clearInterval(mira); detenerVoz(); removeEventListener("keydown", teclaGuia); guia = null;
  if (inmediato) { el.remove(); return; }
  el.classList.remove("abierta"); setTimeout(() => el.remove(), 350);
}
// Después de una respuesta con pasos, el Ing. Volta se ofrece a guiar
function invitarGuia(pasos, texto) {
  $(".invita-guia")?.remove();
  const d = document.createElement("div"); d.className = "invita-guia";
  d.innerHTML = `${VOLTA_SVG}<div><b>¿Te guío paso a paso?</b><small>${pasos.length} pasos · te aviso de la seguridad</small></div>
    <button class="btn primario chico">Sí, guíame</button><button class="boton-r" title="No, gracias">${ico("x")}</button>`;
  $("#pie").appendChild(d);
  $(".btn", d).onclick = () => { d.remove(); abrirGuia(pasos, texto); };
  $(".boton-r", d).onclick = () => { d.classList.add("sale"); setTimeout(() => d.remove(), 300); };
  setTimeout(() => { if (d.isConnected) { d.classList.add("sale"); setTimeout(() => d.remove(), 300); } }, 14000);
}
// Chispas al confirmar: celebran cada paso hecho
function chispas(origen, n = 12) {
  if (sinMovimiento || !origen) return;
  const r = origen.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
  for (let k = 0; k < n; k++) {
    const s = document.createElement("i"); s.className = "chispa";
    const ang = Math.random() * Math.PI * 2, dist = 40 + Math.random() * (n > 15 ? 140 : 70);
    s.style.cssText = `left:${x}px;top:${y}px;--dx:${Math.cos(ang) * dist}px;--dy:${Math.sin(ang) * dist - 20}px;--c:${["#f2a900", "var(--primario)", "#4ade80", "#fff"][k % 4]}`;
    document.body.appendChild(s); setTimeout(() => s.remove(), 900);
  }
}

function agregar(rol, texto, { fuentes, imagen, vision } = {}) {
  $(".bienvenida", col)?.remove();
  const m = document.createElement("div"); m.className = "msg " + rol;
  m.innerHTML = rol === "assistant" ? `<div class="av"><img src="/static/icono-192.png" alt=""></div><div class="cuerpo"><div class="quien">${esc(nombreApp)}</div></div>` : `<div class="av">${esc(iniciales(yo?.nombre))}</div><div class="cuerpo"></div>`;
  const cuerpo = $(".cuerpo", m);
  if (imagen) { const im = document.createElement("img"); im.className = "adjunto"; im.src = imagen; im.alt = "Imagen enviada"; im.onclick = () => verImagen(imagen); cuerpo.appendChild(im); }
  const b = document.createElement("div"); b.className = "burbuja";
  if (rol === "user") b.textContent = texto; else b.innerHTML = md(texto);
  if (rol === "assistant" || texto) cuerpo.appendChild(b);
  if (vision) bloqueVision(cuerpo, vision);
  const f = document.createElement("div"); f.className = "fuentes";
  if (rol === "assistant") { cuerpo.appendChild(f); pintarFuentes(f, fuentes); galeria(cuerpo, (fuentes || []).filter(x => x.tipo === "imagen")); }
  col.appendChild(m); abajo();
  return { m, cuerpo, burbuja: b, fuentes: f };
}
function mostrarEstado(est) {
  estadoActual = est;
  const chip = $("#chipEstado"); chip.hidden = !est; chip.className = "insignia " + (est || "");
  chip.textContent = est === "resuelta" ? "Resuelto" : "En seguimiento";
  $("#btnResuelto").hidden = est !== "abierta"; $("#btnHoja").hidden = !est;
}
function plantillaBienvenida() {
  const ej = [
    ["cpu", "Variador con código de falla", "Variador Schneider ATV320 muestra la falla USF"],
    ["engrane", "Motor que se calienta", "Motor trifásico WEG se calienta demasiado después de 20 minutos"],
    ["rayo", "Disparo al arrancar", "El variador dispara OCF al arrancar la banda transportadora"],
    ["ondas", "Ruido o vibración", "El motor zumba pero no arranca"],
  ];
  return `<div class="bienvenida"><div class="logo-vivo" aria-hidden="true"><svg viewBox="0 0 100 100"><g class="engrane-g">${Array.from({ length: 10 }, (_, i) => `<rect x="44" y="6" width="12" height="16" rx="3" transform="rotate(${i * 36} 50 50)"/>`).join("")}<circle cx="50" cy="50" r="30"/></g><circle cx="50" cy="50" r="22" class="hueco"/><path class="rayo-g" d="M54 30 40 54h10l-4 16 15-25H51z"/></svg></div>
    <h2>¿Qué falla tiene el equipo?</h2>
    <p>Describe el problema del variador o del motor, adjunta una foto de la pantalla, del daño o de la placa de datos, o háblame con el micrófono. Te doy la causa probable y los pasos, y te sigo hasta que quede resuelto.</p>
    <div class="ejemplos">${ej.map(([i, t, q]) => `<button class="ejemplo" data-q="${esc(q)}"><div class="ic">${ico(i)}</div><div><b>${t}</b><small>${esc(q)}</small></div></button>`).join("")}</div>
    <div class="capacidades"><span>${ico("libro")}Manuales del fabricante</span><span>${ico("camara")}Lee fotos y placas</span><span>${ico("mic")}Mensajes de voz</span><span>${ico("hoja")}Hoja de mantenimiento</span></div></div>`;
}
function nuevo() {
  if (ocupado) return;
  detenerVoz(); actual = null; mostrarEstado(null); $("#tituloCaso").textContent = "Nuevo diagnóstico";
  col.innerHTML = plantillaBienvenida();
  $$(".ejemplo", col).forEach(b => b.onclick = () => enviar(b.dataset.q));
  $("#vDiagnostico").classList.remove("casos-abiertos");
  pintarCasosLat();
}
function avisoCaso() { const d = document.createElement("div"); d.className = "aviso-caso"; d.innerHTML = ico("resuelto") + "Caso resuelto. Si el problema vuelve, escribe aquí y se reabre."; col.appendChild(d); abajo(); }
async function abrir(id) {
  if (ocupado) return;
  detenerVoz();
  try {
    const c = await (await api(`/api/conversaciones/${id}`)).json();
    actual = id; col.innerHTML = ""; $("#tituloCaso").textContent = c.titulo; mostrarEstado(c.estado);
    for (const m of c.mensajes) {
      const esHoja = m.rol === "assistant" && (m.contexto || "").startsWith("hoja:");
      const r = agregar(m.rol, m.contenido, { fuentes: m.fuentes, imagen: m.imagen ? `/api/imagenes/${m.imagen}` : null, vision: m.rol === "user" ? m.contexto : null });
      if (esHoja) botonHoja(r.cuerpo, m.contexto.slice(5)); else if (m.rol === "assistant") accionesRespuesta(r.cuerpo, () => m.contenido);
    }
    if (c.estado === "resuelta") avisoCaso();
    $("#vDiagnostico").classList.remove("casos-abiertos");
    pintarCasosLat();
  } catch (e) { if (e.message !== "sesion") { avisar("No se encontró ese caso.", "error"); location.hash = "#/diagnostico/nuevo"; } }
}
async function borrarCaso(id, titulo) {
  if (!(await confirmar("Borrar caso", `Se borrará <b>${esc(titulo)}</b> con todos sus mensajes. Esta acción no se puede deshacer.`, "Borrar", true))) return false;
  await api(`/api/conversaciones/${id}`, { method: "DELETE" });
  if (id === actual) nuevo();
  avisar("Caso borrado.", "ok"); cargarCasosLat();
  return true;
}
async function cargarCasosLat() { try { casosCache = await (await api("/api/conversaciones")).json(); pintarCasosLat(); actualizarCuenta(casosCache.filter(c => c.estado === "abierta").length); } catch (e) {} }
function pintarCasosLat() {
  const q = $("#buscarLat").value.trim().toLowerCase(), cont = $("#listaCasosLat");
  const lista = casosCache.filter(c => !q || c.titulo.toLowerCase().includes(q));
  if (!lista.length) { cont.innerHTML = `<div class="vacio" style="padding:2rem 1rem"><b>${q ? "Sin resultados" : "Sin casos todavía"}</b>${q ? "" : "Tus diagnósticos aparecerán aquí."}</div>`; return; }
  const grupos = {}, hoy = new Date().toDateString(), ayer = new Date(Date.now() - 864e5).toDateString();
  for (const c of lista) { const d = fecha(c.actualizada), k = d.toDateString() === hoy ? "Hoy" : d.toDateString() === ayer ? "Ayer" : (Date.now() - d < 7 * 864e5 ? "Últimos 7 días" : "Anteriores"); (grupos[k] ??= []).push(c); }
  cont.innerHTML = ["Hoy", "Ayer", "Últimos 7 días", "Anteriores"].filter(k => grupos[k]).map(k => `<div class="grupo-fecha">${k}</div>` + grupos[k].map(c =>
    `<button class="item-caso ${c.id === actual ? "on" : ""}" data-id="${c.id}"><span class="p ${c.estado}"></span><div class="t"><b>${esc(c.titulo)}</b><small>${c.estado === "resuelta" ? "Resuelto" : "En seguimiento"} · ${hace(c.actualizada)}</small></div><span class="x" title="Borrar caso">${ico("basura")}</span></button>`).join("")).join("");
  $$(".item-caso", cont).forEach(b => b.onclick = e => {
    const c = casosCache.find(x => x.id === b.dataset.id);
    if (e.target.closest(".x")) borrarCaso(c.id, c.titulo); else location.hash = "#/diagnostico/" + c.id;
  });
}
$("#buscarLat").oninput = pintarCasosLat;
$("#nuevoCaso").onclick = () => { location.hash = "#/diagnostico/nuevo"; };
$("#btnCasosMovil").onclick = () => $("#vDiagnostico").classList.toggle("casos-abiertos");

/* Imágenes adjuntas */
function reducirImagen(archivo, max = 1600) {
  return new Promise((ok, mal) => {
    const url = URL.createObjectURL(archivo), img = new Image();
    img.onload = () => {
      const k = Math.min(1, max / Math.max(img.naturalWidth, img.naturalHeight));
      const c = document.createElement("canvas"); c.width = Math.round(img.naturalWidth * k); c.height = Math.round(img.naturalHeight * k);
      const x = c.getContext("2d"); x.fillStyle = "#fff"; x.fillRect(0, 0, c.width, c.height); x.drawImage(img, 0, 0, c.width, c.height);
      URL.revokeObjectURL(url); ok(c.toDataURL("image/jpeg", 0.85));
    };
    img.onerror = () => { URL.revokeObjectURL(url); mal(new Error("imagen")); };
    img.src = url;
  });
}
async function adjuntarImagen(archivo) {
  if (!archivo || !archivo.type.startsWith("image/")) { avisar("Solo se pueden adjuntar imágenes (JPG o PNG).", "aviso-a"); return; }
  try { pendienteImg = await reducirImagen(archivo); } catch (e) { avisar("No pude abrir esa imagen. Prueba con una foto JPG o PNG.", "error"); return; }
  $("#previa img").src = pendienteImg; $("#previa").hidden = false;
  if (placaPendiente) { marcarModo(placaPendiente === "display" ? "display" : "especificaciones"); placaPendiente = false; }
  if (servidor.ollama && !servidor.vision) avisar("El servidor no tiene modelo de visión instalado; la foto no se podrá analizar.", "aviso-a", 6000);
  actualizarEnviar(); entrada.focus();
}
function marcarModo(m) {
  modoImagen = m;
  const e = $("#modoEspecs"), d = $("#modoDisplay");
  e.classList.toggle("on", m === "especificaciones"); e.innerHTML = ico(m === "especificaciones" ? "check" : "hoja") + "Leer placa";
  d.classList.toggle("on", m === "display"); d.innerHTML = ico(m === "display" ? "check" : "alerta") + "Leer código de falla";
}
$("#modoEspecs").onclick = () => marcarModo(modoImagen === "especificaciones" ? "auto" : "especificaciones");
$("#modoDisplay").onclick = () => marcarModo(modoImagen === "display" ? "auto" : "display");
function quitarImagen() { marcarModo("auto"); pendienteImg = null; $("#previa").hidden = true; $("#previa img").removeAttribute("src"); actualizarEnviar(); }
$("#btnAdjuntar").onclick = () => $("#archivoImg").click();
/* Cámara: en celular abre la cámara del teléfono; en compu usa la webcam en vivo */
const esTactil = matchMedia("(pointer: coarse)").matches;
let flujoCam = null;
function cerrarCamara() { flujoCam?.getTracks().forEach(t => t.stop()); flujoCam = null; $("#camaraModal").classList.remove("abierto"); }
async function abrirCamara() {
  if (esTactil || !navigator.mediaDevices?.getUserMedia) { $("#camaraImg").click(); return; }
  try {
    flujoCam = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment", width: { ideal: 1920 }, height: { ideal: 1080 } }, audio: false });
    $("#camaraVideo").srcObject = flujoCam; $("#camaraModal").classList.add("abierto");
  } catch (e) {
    avisar(e.name === "NotAllowedError" ? "Permite el acceso a la cámara en el candado de la barra de direcciones, o elige una foto." : "No encontré una cámara; elige una foto.", "aviso-a", 6000);
    $("#archivoImg").click();
  }
}
$("#btnCamara").onclick = abrirCamara;
$("#camaraImg").onchange = e => { adjuntarImagen(e.target.files[0]); e.target.value = ""; };
$("#camaraCerrar").onclick = cerrarCamara;
$("#camaraGaleria").onclick = () => { cerrarCamara(); $("#archivoImg").click(); };
$("#camaraDisparo").onclick = () => {
  const v = $("#camaraVideo"), c = document.createElement("canvas");
  c.width = v.videoWidth; c.height = v.videoHeight; c.getContext("2d").drawImage(v, 0, 0);
  c.toBlob(b => { cerrarCamara(); if (b) adjuntarImagen(new File([b], "foto.jpg", { type: "image/jpeg" })); }, "image/jpeg", 0.9);
};
$("#archivoImg").onchange = e => { adjuntarImagen(e.target.files[0]); e.target.value = ""; };
$("#quitarImg").onclick = quitarImagen;
entrada.addEventListener("paste", e => { const it = [...(e.clipboardData?.items || [])].find(i => i.type.startsWith("image/")); if (it) { e.preventDefault(); adjuntarImagen(it.getAsFile()); } });
const zonaChat = $("#zonaChat");
zonaChat.addEventListener("dragover", e => { if ([...e.dataTransfer.types].includes("Files")) { e.preventDefault(); zonaChat.classList.add("arrastrando"); } });
zonaChat.addEventListener("dragleave", e => { if (!zonaChat.contains(e.relatedTarget)) zonaChat.classList.remove("arrastrando"); });
zonaChat.addEventListener("drop", e => { e.preventDefault(); zonaChat.classList.remove("arrastrando"); const f = [...e.dataTransfer.files].find(x => x.type.startsWith("image/")); if (f) adjuntarImagen(f); });
$("#visor").onclick = () => $("#visor").classList.remove("abierto");

/* ---------- Mensaje de voz ---------- */
const Reconocimiento = window.SpeechRecognition || window.webkitSpeechRecognition;
const AC = window.AudioContext || window.webkitAudioContext;
let grabando = null, reconoc = null, cancelarGrabacion = false, iniciandoMic = false, relojT = null, limiteT = null;
const PLACEHOLDER = "Describe la falla del variador o del motor…";
function uiMic(estado) {
  const b = $("#btnMic"); b.classList.toggle("grabando", estado === "grabando"); b.classList.toggle("trabajando", estado === "trabajando");
  b.innerHTML = ico(estado === "grabando" ? "parar" : estado === "trabajando" ? "reloj" : "mic");
  b.title = estado === "grabando" ? "Terminar (Esc para cancelar)" : "Mensaje de voz";
  $("#reloj").hidden = estado !== "grabando"; $("#nivel").hidden = !(estado === "grabando" && grabando);
  entrada.placeholder = estado === "grabando" ? "Te escucho… habla y toca ■ para terminar" : estado === "trabajando" ? "Pasando tu voz a texto…" : PLACEHOLDER;
  clearInterval(relojT); clearTimeout(limiteT);
  if (estado === "grabando") {
    const t0 = Date.now(); $("#reloj").textContent = "0:00";
    relojT = setInterval(() => { const s = Math.floor((Date.now() - t0) / 1000); $("#reloj").textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; }, 250);
    limiteT = setTimeout(() => pararMic(), 120000);
  }
}
function nivelMic(v) { $("#nivel").style.setProperty("--n", Math.min(1, v * 8).toFixed(2)); }
function insertarTexto(t) {
  t = t.trim(); if (!t) { avisar("No se entendió el audio. Intenta de nuevo, más cerca del micrófono.", "aviso-a"); return; }
  entrada.value = (entrada.value.trim() ? entrada.value.trimEnd() + " " : "") + t; ajustar(); actualizarEnviar(); entrada.focus();
  avisar("Revisa el texto y envíalo.", "info", 2500);
}
async function estadoPermiso() { try { return (await navigator.permissions.query({ name: "microphone" })).state; } catch (e) { return "desconocido"; } }
function instruccionesPermiso(delSistema = false) {
  const ua = navigator.userAgent;
  const ios = /iPhone|iPad|iPod/.test(ua), android = /Android/.test(ua), mac = /Mac OS X/.test(ua) && !ios, edge = /Edg\//.test(ua);
  let pasos;
  if (delSistema && !ios && !android) pasos = mac
    ? ["Abre <b>Configuración del Sistema</b> › <b>Privacidad y seguridad</b> › <b>Micrófono</b>.", `Activa tu navegador (${edge ? "Edge" : "Chrome/Safari"}).`, "Cierra y vuelve a abrir el navegador."]
    : ["Abre <b>Configuración de Windows</b> › <b>Privacidad y seguridad</b> › <b>Micrófono</b>.", "Activa <b>Acceso al micrófono</b> y <b>Permitir que las aplicaciones de escritorio accedan al micrófono</b>.", "Revisa que el micrófono esté conectado y vuelve a intentar."];
  else if (ios) pasos = ["Toca <b>aA</b> en la barra de direcciones.", "<b>Configuración del sitio web</b> › <b>Micrófono</b> › <b>Permitir</b>.", "Recarga la página."];
  else if (android) pasos = ["Toca el <b>candado</b> junto a la dirección.", "<b>Permisos</b> › <b>Micrófono</b> › <b>Permitir</b>.", "Recarga la página."];
  else pasos = ["Haz clic en el <b>candado</b> 🔒 a la izquierda de la dirección.", "En <b>Micrófono</b>, elige <b>Permitir</b>.", "Recarga la página con <b>F5</b>."];
  const titulo = delSistema ? "Tu computadora no deja usar el micrófono" : "El navegador bloqueó el micrófono";
  const intro = delSistema ? "El sitio tiene permiso, pero el sistema operativo no deja que el navegador use el micrófono." : "Alguna vez se eligió «Bloquear» para este sitio. Se arregla en 3 pasos:";
  dialogo({ icono: "mic", tono: "peligro", titulo, ancho: "500px",
    html: `<p>${intro}</p><ol class="pasos-permiso">${pasos.map(x => `<li>${x}</li>`).join("")}</ol>
      <p class="tenue-p">${ico("info")}En el celular también puedes usar el micrófono del teclado para dictar.</p>`,
    botones: [{ txt: "Cerrar", valor: false }, { txt: "Probar otra vez", clase: "primario", valor: true }] })
    .then(otra => { if (otra) $("#btnMic")?.click(); });
}
async function obtenerMicrofono() {
  if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) { avisar("El micrófono solo funciona en la dirección segura https://volta-ia.onrender.com.", "aviso-a", 6000); return null; }
  const est = await estadoPermiso();
  if (est === "denied") { instruccionesPermiso(); return null; }
  if (est !== "granted") {
    const si = await dialogo({ icono: "mic", titulo: "¿Permitir el micrófono?", fijo: true,
      html: "<p>Para enviar mensajes de voz, la app necesita usar el micrófono de tu dispositivo. Al tocar <b>Permitir</b>, tu navegador te pedirá confirmarlo. Solo se graba mientras el botón está en rojo.</p>",
      botones: [{ txt: "Ahora no", valor: false }, { txt: "Permitir", clase: "primario", valor: true }] });
    if (!si) return null;
  }
  const t0 = performance.now();
  try { return await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } }); }
  catch (e) {
    // Si el sitio no estaba bloqueado y el error llega al instante, lo bloquea el sistema operativo
    const sistema = est !== "denied" && (await estadoPermiso()) !== "denied" && performance.now() - t0 < 600;
    if (e.name === "NotAllowedError" || e.name === "SecurityError") instruccionesPermiso(sistema);
    else if (e.name === "NotFoundError") avisar("No se encontró ningún micrófono en este dispositivo.", "error", 6000);
    else if (e.name === "NotReadableError") avisar("Otra aplicación está usando el micrófono. Ciérrala e intenta de nuevo.", "error", 6000);
    else avisar("No se pudo abrir el micrófono: " + e.message, "error", 6000);
    return null;
  }
}
async function grabarParaServidor() {
  const stream = await obtenerMicrofono(); if (!stream) return;
  const ctx = new AC(); if (ctx.state === "suspended") await ctx.resume();
  const fuente = ctx.createMediaStreamSource(stream), nodo = ctx.createScriptProcessor(4096, 1, 1);
  const g = { ctx, stream, fuente, nodo, trozos: [], tasa: ctx.sampleRate, maxNivel: 0 };
  nodo.onaudioprocess = ev => {
    const d = ev.inputBuffer.getChannelData(0); g.trozos.push(new Float32Array(d));
    let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i] * d[i];
    const rms = Math.sqrt(s / (d.length / 4)); g.maxNivel = Math.max(g.maxNivel, rms); nivelMic(rms);
  };
  fuente.connect(nodo); nodo.connect(ctx.destination);
  grabando = g; cancelarGrabacion = false; uiMic("grabando");
}
function aWav(trozosA, tasa) {
  const total = trozosA.reduce((a, t) => a + t.length, 0), datos = new Float32Array(total);
  let o = 0; for (const t of trozosA) { datos.set(t, o); o += t.length; }
  const destino = Math.min(16000, tasa), k = tasa / destino, n = Math.floor(total / k), pcm = new Int16Array(n);
  for (let i = 0; i < n; i++) {
    const a = Math.floor(i * k), b = Math.max(a + 1, Math.min(total, Math.floor((i + 1) * k)));
    let s = 0; for (let j = a; j < b; j++) s += datos[j];
    const v = Math.max(-1, Math.min(1, s / (b - a))); pcm[i] = v < 0 ? v * 0x8000 : v * 0x7fff;
  }
  const buf = new ArrayBuffer(44 + pcm.length * 2), v = new DataView(buf);
  const txt = (p, t) => { for (let i = 0; i < t.length; i++) v.setUint8(p + i, t.charCodeAt(i)); };
  txt(0, "RIFF"); v.setUint32(4, 36 + pcm.length * 2, true); txt(8, "WAVE"); txt(12, "fmt "); v.setUint32(16, 16, true);
  v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, destino, true); v.setUint32(28, destino * 2, true);
  v.setUint16(32, 2, true); v.setUint16(34, 16, true); txt(36, "data"); v.setUint32(40, pcm.length * 2, true);
  new Int16Array(buf, 44).set(pcm);
  return new Blob([buf], { type: "audio/wav" });
}
async function terminarGrabacion() {
  const g = grabando; grabando = null;
  try { g.fuente.disconnect(); g.nodo.disconnect(); } catch (e) {}
  g.stream.getTracks().forEach(t => t.stop()); g.ctx.close().catch(() => {}); nivelMic(0);
  if (cancelarGrabacion) { uiMic(null); return; }
  const muestras = g.trozos.reduce((a, t) => a + t.length, 0);
  if (muestras < g.tasa * 0.5) { uiMic(null); avisar("La grabación fue muy corta. Toca el micrófono, habla y luego toca ■.", "aviso-a"); return; }
  if (g.maxNivel < 0.003) { uiMic(null); avisar("No llegó sonido del micrófono. Revisa que no esté silenciado.", "aviso-a", 7000); return; }
  uiMic("trabajando");
  const fd = new FormData(); fd.append("audio", aWav(g.trozos, g.tasa), "voz.wav"); fd.append("idioma", idioma());
  try { const r = await api("/api/transcribir", { method: "POST", body: fd }); insertarTexto((await r.json()).texto || ""); }
  catch (e) { if (e.message !== "sesion") avisar("No pude pasar el audio a texto: " + e.message, "error", 7000); }
  uiMic(null);
}
const AVISO_SIN_VOZ = "La voz a texto no está instalada en la PC servidor. Corre revisar_voz.bat en esa PC.";
async function dictarEnNavegador() {
  const stream = await obtenerMicrofono(); if (!stream) return;
  stream.getTracks().forEach(t => t.stop());
  reconoc = new Reconocimiento(); reconoc.lang = idioma() === "en" ? "en-US" : "es-MX";
  reconoc.interimResults = true; reconoc.continuous = !/Android/i.test(navigator.userAgent);
  const base = entrada.value.trim() ? entrada.value.trimEnd() + " " : "";
  reconoc.onresult = ev => { let t = ""; for (const r of ev.results) t += r[0].transcript; entrada.value = base + t; ajustar(); actualizarEnviar(); };
  reconoc.onerror = ev => {
    const m = { "service-not-allowed": "Este navegador no permite el dictado por voz. " + AVISO_SIN_VOZ, network: "El dictado del navegador no tiene conexión. " + AVISO_SIN_VOZ,
      "no-speech": "No escuché nada. Habla cerca del micrófono.", "audio-capture": "No se encontró el micrófono." }[ev.error];
    if (ev.error === "not-allowed") instruccionesPermiso(); else if (m) avisar(m, "aviso-a", 8000);
  };
  reconoc.onend = () => { reconoc = null; uiMic(null); if (cancelarGrabacion) { entrada.value = base.trimEnd(); ajustar(); actualizarEnviar(); } };
  cancelarGrabacion = false; reconoc.start(); uiMic("grabando");
}
async function alternarMic() {
  if (grabando || reconoc) { pararMic(); return; }
  if (iniciandoMic) return;
  iniciandoMic = true;
  try {
    if (servidor.voz && AC) await grabarParaServidor();
    else if (Reconocimiento && !navigator.brave) await dictarEnNavegador();
    else avisar((navigator.brave ? "Brave no permite el dictado del navegador. " : "") + AVISO_SIN_VOZ, "aviso-a", 9000);
  } finally { iniciandoMic = false; }
}
function pararMic(cancelar = false) { cancelarGrabacion = cancelar; if (grabando) terminarGrabacion(); if (reconoc) reconoc.stop(); }
$("#btnMic").onclick = alternarMic;
document.addEventListener("keydown", e => {
  if (e.key !== "Escape") return;
  if (grabando || reconoc) pararMic(true);
  if (dialogoAbierto && !dialogoAbierto.fijo) dialogoAbierto.cerrar(false);
  $("#visor").classList.remove("abierto"); if (flujoCam) cerrarCamara(); $("#menuUsuario").hidden = true; document.body.classList.remove("nav-abierto");
});

/* ---------- Enviar ---------- */
async function enviar(texto) {
  if (!sinMovimiento) $("#enviar").animate([{ transform: "translateY(0)" }, { transform: "translateY(-5px) scale(1.06)" }, { transform: "translateY(0)" }], { duration: 320, easing: "cubic-bezier(.2,.8,.2,1)" });
  texto = (texto ?? entrada.value).trim();
  const img = pendienteImg, modo = modoImagen;
  if ((!texto && !img) || ocupado) return;
  if (texto && !img && actual && PIDE_HOJA.test(texto)) { entrada.value = ""; ajustar(); actualizarEnviar(); agregar("user", texto); tarjetaHoja({ cerrar: false, mencion: texto }); return; }
  if (grabando || reconoc) pararMic(true);
  ocupado = true; document.body.classList.add("ia-trabajando"); entrada.value = ""; ajustar(); quitarImagen(); $("#enviar").disabled = true;
  $(".aviso-caso", col)?.remove();
  const yoMsg = agregar("user", texto, { imagen: img });
  const r = agregar("assistant", "");
  const pasos = document.createElement("div"); pasos.className = "pasos-ia"; pasos.innerHTML = TRAZO + '<span>Pensando…</span>';
  r.burbuja.appendChild(pasos);
  let respuesta = "", buffer = "", preguntarHoja = false;
  try {
    const res = await api("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mensaje: texto, conversacion_id: actual, web: usarWeb, imagen: img, modo_imagen: modo, idioma: idioma() }) });
    const lector = res.body.getReader(), dec = new TextDecoder();
    for (;;) {
      const { value, done } = await lector.read(); if (done) break;
      buffer += dec.decode(value, { stream: true });
      let i;
      while ((i = buffer.indexOf("\n")) >= 0) {
        const linea = buffer.slice(0, i); buffer = buffer.slice(i + 1);
        if (!linea.trim()) continue;
        const ev = JSON.parse(linea);
        if (ev.t === "conv") { const eraNuevo = !actual; actual = ev.id; $("#tituloCaso").textContent = ev.titulo; if (!estadoActual) mostrarEstado("abierta"); if (eraNuevo) { history.replaceState(null, "", "#/diagnostico/" + ev.id); cargarCasosLat(); } }
        else if (ev.t === "paso") $("span:last-child", pasos).textContent = ev.c;
        else if (ev.t === "vision") bloqueVision(yoMsg.cuerpo, ev.c);
        else if (ev.t === "fuentes") pintarFuentes(r.fuentes, ev.fuentes);
        else if (ev.t === "tok") { respuesta += ev.c; r.burbuja.innerHTML = md(respuesta); r.burbuja.classList.add("cursor"); abajo(); }
        else if (ev.t === "estado_caso") mostrarEstado(ev.estado);
        else if (ev.t === "imagenes") galeria(r.cuerpo, ev.imagenes);
        else if (ev.t === "preguntar_hoja") preguntarHoja = true;
      }
    }
  } catch (e) {
    if (e.message !== "sesion") { respuesta = "⚠️ Se cortó la conexión con el servidor. Espera unos segundos y vuelve a enviar tu mensaje (si la app estuvo sin usarse, el servidor tarda hasta un minuto en despertar)."; r.burbuja.innerHTML = md(respuesta); }
  }
  r.burbuja.classList.remove("cursor"); if (!respuesta) pasos.remove();
  if (respuesta) {
    const final = respuesta; accionesRespuesta(r.cuerpo, () => final);
    const ps = pasosDe(final); if (ps.length >= 2 && !manos) invitarGuia(ps, final);
  }
  ocupado = false; document.body.classList.remove("ia-trabajando"); actualizarEnviar(); cargarCasosLat();
  if (preguntarHoja && !manos) tarjetaHoja({ cerrar: true });
  return respuesta;
}

/* ---------- Hoja de mantenimiento ---------- */
const PIDE_HOJA = /(hoja|orden|reporte|informe|formato|registro)s? de (mantenimiento|trabajo)|\bOT\b|maintenance (sheet|report|record)|work order/i;
const NORMAS = [
  ["ISO 9001", "Calidad: formato controlado, verificación, conformidad y firmas", /9001/],
  ["ISO 55001", "Gestión de activos: datos del activo, criticidad, costos y plan", /55001/],
  ["ISO 14224", "Datos de fallas: modo, mecanismo, causa, detección y tiempos", /14224/],
  ["OSHA", "Seguridad: bloqueo y etiquetado (1910.147) y EPP (1910.132)", /osha/i],
  ["ISO 45001", "Seguridad y salud: peligros, evaluación de riesgo y controles", /45001/],
];
function botonHoja(cuerpo, id) {
  const barra = document.createElement("div"); barra.className = "acciones-msg";
  barra.innerHTML = `<a class="btn chico primario" href="/api/hojas/${id}" target="_blank" rel="noopener">${ico("imprimir")}Abrir e imprimir la hoja</a>`;
  cuerpo.appendChild(barra);
}
function cerrarCaso() {
  return json(`/api/conversaciones/${actual}/estado`, "POST", { estado: "resuelta" }).then(() => { mostrarEstado("resuelta"); avisoCaso(); cargarCasosLat(); });
}
function tarjetaHoja({ cerrar = false, mencion = "" } = {}) {
  $$(".msg.hoja-pendiente", col).forEach(x => x.remove());
  const r = agregar("assistant", ""); r.m.classList.add("hoja-pendiente"); r.burbuja.remove(); r.fuentes.remove();
  const t = document.createElement("div"); t.className = "tarjeta-hoja"; r.cuerpo.appendChild(t);
  const previo = JSON.parse(leer("hoja_form", "{}") || "{}");
  const formulario = () => {
    const ahora = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16);
    t.innerHTML = `<h4>${ico("hoja")}Hoja de mantenimiento</h4>
      <div class="auto-normas">${ico("escudo")}<div><b>Normas elegidas automáticamente</b><small>La IA revisa el caso y aplica las que corresponden (ISO 9001, ISO 14224, OSHA, ISO 45001 o ISO 55001), y te explica por qué.</small></div>
        <button class="accion" data-a="manual">${mencion && NORMAS.some(([, , re]) => re.test(mencion)) ? "Usar las que pedí" : "Elegir a mano"}</button></div>
      <div class="normas" hidden>${NORMAS.map(([n, d, re]) => `<label><input type="checkbox" value="${n}"${re.test(mencion) ? " checked" : ""}><span><b>${n}</b><small>${d}</small></span></label>`).join("")}</div>
      <details class="datos-orden"><summary>Datos de la orden <small>(opcional)</small></summary>
      <div class="form-hoja">
        <label>Técnico<input class="entrada" data-k="tecnico" value="${esc(previo.tecnico || yo.nombre)}"></label>
        <label>Supervisor<input class="entrada" data-k="supervisor" value="${esc(previo.supervisor || "")}"></label>
        <label>Empresa o planta<input class="entrada" data-k="empresa" value="${esc(previo.empresa || "")}"></label>
        <label>Área o ubicación del equipo<input class="entrada" data-k="area" value="${esc(previo.area || "")}"></label>
        <label>Código del activo (opcional)<input class="entrada" data-k="codigo_activo"></label>
        <label>Tipo de mantenimiento<select class="entrada" data-k="tipo"><option value="">Que lo decida la IA</option><option>Correctivo</option><option>Preventivo</option><option>Predictivo</option></select></label>
        <label>Inicio del trabajo<input class="entrada" type="datetime-local" data-k="inicio"></label>
        <label>Fin del trabajo<input class="entrada" type="datetime-local" data-k="fin" value="${ahora}"></label>
      </div></details>
      <div class="botones"><button class="btn primario" data-a="generar">${ico("hoja")}Generar hoja</button><button class="btn" data-a="cancelar">${cerrar ? "Cerrar el caso sin hoja" : "Cancelar"}</button></div>
      <div data-estado style="margin-top:.6rem"></div>`;
    $('[data-a="manual"]', t).onclick = e => { const n = $(".normas", t); n.hidden = !n.hidden; e.currentTarget.textContent = n.hidden ? "Elegir a mano" : "Que las elija la IA"; abajo(); };
    if (mencion && NORMAS.some(([, , re]) => re.test(mencion))) { $(".normas", t).hidden = false; $('[data-a="manual"]', t).textContent = "Que las elija la IA"; }
    $('[data-a="cancelar"]', t).onclick = async () => { r.m.remove(); if (cerrar) await cerrarCaso(); };
    $('[data-a="generar"]', t).onclick = generar;
    abajo();
  };
  const generar = async () => {
    const manual = !$(".normas", t).hidden, normas = manual ? $$(".normas input:checked", t).map(x => x.value) : null;
    const datos = {}; $$("[data-k]", t).forEach(x => datos[x.dataset.k] = x.value);
    guardar("hoja_form", JSON.stringify({ tecnico: datos.tecnico, supervisor: datos.supervisor, empresa: datos.empresa, area: datos.area }));
    $$("button, input, select", t).forEach(x => x.disabled = true);
    const est = $("[data-estado]", t); est.className = "pasos-ia"; est.innerHTML = `${TRAZO}<span>La IA está ${manual ? "" : "eligiendo las normas y "}llenando la hoja con lo que se habló…</span>`;
    try {
      const res = await json("/api/hojas", "POST", { conversacion_id: actual, normas, datos, idioma: idioma(), cerrar });
      r.m.classList.remove("hoja-pendiente"); r.cuerpo.innerHTML = `<div class="quien">${esc(nombreApp)}</div>`;
      const b = document.createElement("div"); b.className = "burbuja"; b.innerHTML = md(res.texto); r.cuerpo.appendChild(b); botonHoja(r.cuerpo, res.id);
      if (cerrar) { mostrarEstado("resuelta"); avisoCaso(); }
      cargarCasosLat(); abajo(); avisar(`Hoja ${res.numero} generada.`, "ok");
      window.open(`/api/hojas/${res.id}`, "_blank");
    } catch (e) {
      est.className = "error-txt"; est.textContent = e.message === "sesion" ? "" : "No se pudo generar la hoja: " + e.message;
      $$("button, input, select", t).forEach(x => x.disabled = false);
    }
  };
  if (cerrar) {
    t.innerHTML = `<h4>${ico("resuelto")}Antes de cerrar el caso</h4><div>¿Quieres generar la hoja de mantenimiento de este trabajo?</div>
      <div class="botones"><button class="btn primario" data-a="si">${ico("hoja")}Sí, generar hoja</button><button class="btn" data-a="no">No, solo cerrar el caso</button></div>`;
    $('[data-a="si"]', t).onclick = formulario;
    $('[data-a="no"]', t).onclick = async () => { r.m.remove(); await cerrarCaso(); };
    abajo();
  } else formulario();
}
$("#btnHoja").onclick = () => { if (actual && !ocupado) tarjetaHoja({ cerrar: false }); };
$("#btnResuelto").onclick = () => enviar(idioma() === "en" ? "Problem solved." : "Problema resuelto.");
$("#enviar").onclick = () => enviar();
$("#btnWeb").classList.toggle("on", usarWeb);
$("#btnWeb").onclick = () => { usarWeb = !usarWeb; guardar("web", usarWeb ? "1" : "0"); $("#btnWeb").classList.toggle("on", usarWeb); avisar(usarWeb ? "También buscará en internet." : "Solo usará los manuales.", "info", 2000); };
function ajustar() { entrada.style.height = "auto"; entrada.style.height = Math.min(entrada.scrollHeight, innerHeight * .4) + "px"; }
function actualizarEnviar() { $("#enviar").disabled = ocupado || (!entrada.value.trim() && !pendienteImg); }
entrada.addEventListener("input", () => { ajustar(); actualizarEnviar(); });
entrada.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing && innerWidth > 860) { e.preventDefault(); enviar(); } });

/* ============================================================
   Casos
   ============================================================ */
let todosCasos = [], filtroCasos = "todos";
async function cargarCasos() {
  try { todosCasos = await (await api("/api/conversaciones?detalle=true")).json(); pintarCasos(); }
  catch (e) { if (e.message !== "sesion") avisar("No se pudieron cargar los casos.", "error"); }
}
function pintarCasos() {
  const q = $("#buscarCasos").value.trim().toLowerCase();
  const lista = todosCasos.filter(c => (filtroCasos === "todos" || c.estado === filtroCasos) && (!q || c.titulo.toLowerCase().includes(q)));
  $("#tablaCasos").innerHTML = lista.map(c => `<tr data-id="${c.id}">
      <td><div class="titulo-celda">${esc(c.titulo)}</div><small style="color:var(--suave)">Creado ${hace(c.creada)}</small></td>
      <td><span class="insignia ${c.estado}">${c.estado === "resuelta" ? "Resuelto" : "En seguimiento"}</span></td>
      <td class="ocultar-m tenue">${c.mensajes}</td><td class="ocultar-m tenue">${c.hojas ? `<span class="etiqueta">${c.hojas} hoja${c.hojas === 1 ? "" : "s"}</span>` : "—"}</td>
      <td class="ocultar-m tenue">${hace(c.actualizada)}</td>
      <td class="acc"><button class="btn chico" data-a="abrir">${ico("chat")}Abrir</button> <button class="btn chico fantasma peligro" data-a="borrar" title="Borrar">${ico("basura")}</button></td></tr>`).join("");
  $("#vacioCasos").hidden = !!lista.length;
  $("#vacioCasos").innerHTML = `<div class="vacio"><div class="ic">${ico("casos")}</div><b>${todosCasos.length ? "Ningún caso coincide" : "Todavía no hay casos"}</b>${todosCasos.length ? "Prueba con otra búsqueda o filtro." : "Cuando hagas un diagnóstico, aparecerá aquí."}</div>`;
  $$("#tablaCasos tr").forEach(tr => {
    const c = todosCasos.find(x => x.id === tr.dataset.id);
    $('[data-a="abrir"]', tr).onclick = () => location.hash = "#/diagnostico/" + c.id;
    $('[data-a="borrar"]', tr).onclick = async () => { if (await borrarCaso(c.id, c.titulo)) cargarCasos(); };
  });
}
$("#buscarCasos").oninput = pintarCasos;
$$("#filtroCasos button").forEach(b => b.onclick = () => { filtroCasos = b.dataset.v; marcar("#filtroCasos", filtroCasos); pintarCasos(); });

/* ============================================================
   Hojas de mantenimiento
   ============================================================ */
let todasHojas = [], alcanceHojas = "mias";
async function cargarHojas() {
  try { todasHojas = await (await api("/api/hojas" + (alcanceHojas === "todas" && yo.rol === "admin" ? "?todas=true" : ""))).json(); pintarHojas(); }
  catch (e) { if (e.message !== "sesion") avisar("No se pudieron cargar las hojas.", "error"); }
}
function pintarHojas() {
  const q = $("#buscarHojas").value.trim().toLowerCase();
  const lista = todasHojas.filter(h => !q || [h.numero, h.titulo, h.equipo, h.tecnico, h.autor].join(" ").toLowerCase().includes(q));
  $("#colAutor").textContent = alcanceHojas === "todas" ? "Generada por" : "Técnico";
  $("#tablaHojas").innerHTML = lista.map(h => `<tr>
      <td><span class="mono">${esc(h.numero)}</span></td>
      <td><div class="titulo-celda">${esc(h.titulo)}</div>${h.equipo ? `<small style="color:var(--suave)">${esc(h.equipo)}</small>` : ""}</td>
      <td class="ocultar-m tenue">${esc(h.tipo || "—")}</td>
      <td class="ocultar-m">${h.normas.length ? h.normas.map(n => `<span class="etiqueta">${esc(n)}</span>`).join("") : '<span class="tenue">Básica</span>'}</td>
      <td class="ocultar-m tenue">${esc((alcanceHojas === "todas" ? h.autor : h.tecnico) || "—")}</td>
      <td class="ocultar-m tenue">${fechaCorta(h.creado)}</td>
      <td class="acc"><a class="btn chico" href="/api/hojas/${h.id}" target="_blank" rel="noopener">${ico("imprimir")}Abrir</a>${h.conversacion_id && alcanceHojas === "mias" ? ` <a class="btn chico fantasma" href="#/diagnostico/${h.conversacion_id}" title="Ver el caso">${ico("chat")}</a>` : ""}</td></tr>`).join("");
  $("#vacioHojas").hidden = !!lista.length;
  $("#vacioHojas").innerHTML = `<div class="vacio"><div class="ic">${ico("hoja")}</div><b>${todasHojas.length ? "Ninguna hoja coincide" : "Todavía no hay hojas"}</b>${todasHojas.length ? "Prueba con otra búsqueda." : "Al cerrar un caso, la app te ofrece generar la hoja de mantenimiento."}</div>`;
}
$("#buscarHojas").oninput = pintarHojas;
$$("#alcanceHojas button").forEach(b => b.onclick = () => { alcanceHojas = b.dataset.v; marcar("#alcanceHojas", alcanceHojas); cargarHojas(); });

/* ============================================================
   Manuales
   ============================================================ */
let tipoManual = "variador", pdfsElegidos = [], sondeo = null;
$$("#tipoManual button").forEach(b => b.onclick = () => { tipoManual = b.dataset.v; marcar("#tipoManual", tipoManual); });
function elegirPdfs(lista) {
  pdfsElegidos = [...lista].filter(f => /\.pdf$/i.test(f.name) || f.type === "application/pdf");
  const mb = pdfsElegidos.reduce((a, f) => a + f.size, 0) / 1048576;
  $("#zonaTxt").textContent = pdfsElegidos.length ? `${pdfsElegidos.length} PDF elegido${pdfsElegidos.length === 1 ? "" : "s"} · ${mb.toFixed(1)} MB: ${pdfsElegidos.map(f => f.name).join(", ")}` : "Toca para elegir uno o varios PDF, o arrástralos aquí";
  $("#btnSubir").disabled = !pdfsElegidos.length;
}
$("#archivosPdf").onchange = e => elegirPdfs(e.target.files);
const zonaPdf = $("#zonaPdf");
zonaPdf.addEventListener("dragover", e => { e.preventDefault(); zonaPdf.classList.add("encima"); });
zonaPdf.addEventListener("dragleave", () => zonaPdf.classList.remove("encima"));
zonaPdf.addEventListener("drop", e => { e.preventDefault(); zonaPdf.classList.remove("encima"); elegirPdfs(e.dataTransfer.files); });
function mensajeSubida(t, error = false) { const m = $("#msgSubida"); m.textContent = t; m.style.color = error ? "var(--peligro)" : "var(--suave)"; }
$("#btnSubir").onclick = () => {
  if (!pdfsElegidos.length) return;
  const fd = new FormData(); fd.append("equipo", tipoManual);
  for (const f of pdfsElegidos) fd.append("archivos", f, f.name);
  const xhr = new XMLHttpRequest(); xhr.open("POST", "/api/manuales");
  const barra = $("#progreso"); barra.hidden = false; barra.firstElementChild.style.width = "0";
  $("#btnSubir").disabled = true; mensajeSubida("Subiendo…");
  xhr.upload.onprogress = e => { if (e.lengthComputable) { const p = Math.round(e.loaded / e.total * 100); barra.firstElementChild.style.width = p + "%"; mensajeSubida(`Subiendo… ${p}%`); } };
  xhr.onload = () => {
    barra.hidden = true; let d = {}; try { d = JSON.parse(xhr.responseText); } catch (e) {}
    if (xhr.status === 200) {
      mensajeSubida(""); avisar(`Recibido: ${d.aceptados.join(", ")}. Se está procesando.`, "ok", 6000);
      if (d.rechazados?.length) avisar("No se aceptaron: " + d.rechazados.join("; "), "aviso-a", 8000);
      pdfsElegidos = []; $("#archivosPdf").value = ""; elegirPdfs([]); cargarManuales();
    } else if (xhr.status === 401) { sesionTerminada(); }
    else { mensajeSubida("No se pudo subir: " + (d.detail || xhr.status), true); $("#btnSubir").disabled = false; }
  };
  xhr.onerror = () => { barra.hidden = true; mensajeSubida("Se cortó la conexión al subir.", true); $("#btnSubir").disabled = false; };
  xhr.send(fd);
};
async function borrarManual(fuente, titulo) {
  if (!(await confirmar("Quitar manual", `Se quitará <b>${esc(titulo)}</b> de la base de conocimiento. La IA dejará de usarlo en sus respuestas.`, "Quitar", true))) return;
  try { await api(`/api/manuales?fuente=${encodeURIComponent(fuente)}`, { method: "DELETE" }); avisar("Manual quitado.", "ok"); cargarManuales(); revisarServidor(); }
  catch (e) { if (e.message !== "sesion") avisar("No se pudo quitar: " + e.message, "error"); }
}
const GRUPOS_MAN = { variador: ["cpu", "Variadores de frecuencia"], motor: ["engrane", "Motores eléctricos"], general: ["hoja", "Otros documentos"] };
async function cargarManuales() {
  try {
    const d = await (await api("/api/manuales")).json();
    const cont = $("#listaManuales"), enCola = new Set(d.cola.map(c => c.nombre)), grupos = {};
    for (const m of d.manuales) if (!enCola.has(m.fuente)) (grupos[m.equipo || "general"] ??= []).push({ ...m, estado: "listo" });
    for (const c of d.cola) (grupos[c.equipo] ??= []).push({ fuente: c.nombre, titulo: c.nombre.replace(/\.pdf$/i, ""), estado: c.estado, error: c.error, equipo: c.equipo });
    const orden = ["variador", "motor", "general"].filter(k => grupos[k]);
    cont.innerHTML = orden.length ? "" : `<div class="vacio"><div class="ic">${ico("libro")}</div><b>Todavía no hay manuales</b>${d.puede_editar ? "Sube el primero arriba." : "El administrador puede subirlos."}</div>`;
    for (const k of orden) {
      cont.insertAdjacentHTML("beforeend", `<div class="titulo-grupo">${ico(GRUPOS_MAN[k][0])}${GRUPOS_MAN[k][1]} <span>(${grupos[k].length})</span></div>`);
      const rej = document.createElement("div"); rej.className = "rejilla-manuales"; cont.appendChild(rej);
      for (const m of grupos[k]) {
        const det = m.estado === "listo" ? `${m.fragmentos} fragmento${m.fragmentos === 1 ? "" : "s"} · ${hace(m.creado)}` : m.estado === "procesando" ? "Procesando…" : m.estado === "en cola" ? "En cola" : (m.error || "Error");
        const t = document.createElement("div"); t.className = "tarjeta-manual " + (k === "motor" ? "motor" : "");
        t.innerHTML = `<div class="ic">PDF</div><div class="t"><b title="${esc(m.fuente)}">${esc(m.titulo)}</b><small class="${m.estado === "error" ? "error" : ""}">${m.estado === "procesando" ? '<span class="girar" style="display:inline-block;width:.8em;height:.8em;border:2px solid currentColor;border-right-color:transparent;border-radius:50%;animation:gira .7s linear infinite;vertical-align:-.1em"></span> ' : ""}${esc(det)}</small></div>`;
        if (d.puede_editar && m.estado !== "procesando") { const x = document.createElement("button"); x.className = "btn icono fantasma chico peligro"; x.title = "Quitar manual"; x.innerHTML = ico("basura"); x.onclick = () => borrarManual(m.fuente, m.titulo); t.appendChild(x); }
        rej.appendChild(t);
      }
    }
    clearTimeout(sondeo);
    if (d.cola.some(c => c.estado !== "error") && vistaActual === "manuales") sondeo = setTimeout(() => { cargarManuales(); revisarServidor(); }, 4000);
  } catch (e) { if (e.message !== "sesion") $("#listaManuales").textContent = "No se pudo leer la lista de manuales."; }
}

/* ============================================================
   Usuarios (administrador)
   ============================================================ */
let usuarios = [];
async function cargarUsuarios() {
  try {
    usuarios = await (await api("/api/usuarios")).json(); pintarUsuarios();
    const est = await (await api("/api/auth/estado")).json(); registroAbierto = est.registro !== false; marcar("#registroAbierto", registroAbierto ? "1" : "0");
  }
  catch (e) { if (e.message !== "sesion") avisar(e.message, "error"); }
}
$$("#registroAbierto button").forEach(b => b.onclick = async () => {
  try { const r = await json("/api/usuarios/registro", "POST", { abierto: b.dataset.v === "1" }); registroAbierto = r.registro; marcar("#registroAbierto", r.registro ? "1" : "0");
    avisar(r.registro ? "Listo: cualquiera con el enlace puede crear su cuenta." : "Registro cerrado: solo tú creas las cuentas.", "ok"); }
  catch (e) { if (e.message !== "sesion") avisar(e.message, "error"); }
});
function pintarUsuarios() {
  $("#tablaUsuarios").innerHTML = usuarios.map(u => `<tr data-id="${u.id}">
    <td><div class="persona"><div class="avatar">${esc(iniciales(u.nombre))}</div><div><b>${esc(u.nombre)}${u.id === yo.id ? ' <span class="etiqueta">Tú</span>' : ""}</b><small>${u.correo ? esc(u.correo) : "@" + esc(u.usuario)}${u.cargo ? " · " + esc(u.cargo) : ""}</small></div></div></td>
    <td><span class="insignia sin-punto ${u.rol}">${u.rol === "admin" ? "Administrador" : "Técnico"}</span></td>
    <td class="ocultar-m">${u.activo ? (u.debe_cambiar ? '<span class="insignia abierta">Clave temporal</span>' : '<span class="insignia resuelta">Activo</span>') : '<span class="insignia inactivo">Desactivado</span>'}</td>
    <td class="ocultar-m tenue">${u.casos}</td>
    <td class="ocultar-m tenue">${u.ultimo_acceso ? hace(u.ultimo_acceso) : "Nunca"}</td>
    <td class="acc"><button class="btn chico" data-a="editar">${ico("lapiz")}Editar</button> <button class="btn chico fantasma" data-a="clave" title="Restablecer contraseña">${ico("llave")}</button>${u.id !== yo.id ? ` <button class="btn chico fantasma peligro" data-a="borrar" title="Borrar">${ico("basura")}</button>` : ""}</td></tr>`).join("");
  $$("#tablaUsuarios tr").forEach(tr => {
    const u = usuarios.find(x => x.id === +tr.dataset.id);
    $('[data-a="editar"]', tr).onclick = () => editarUsuario(u);
    $('[data-a="clave"]', tr).onclick = () => restablecerClave(u);
    $('[data-a="borrar"]', tr)?.addEventListener("click", () => borrarUsuario(u));
  });
}
function claveAleatoria() {
  const a = "abcdefghjkmnpqrstuvwxyz", n = "23456789", A = "ABCDEFGHJKLMNPQRSTUVWXYZ";
  const r = s => s[crypto.getRandomValues(new Uint32Array(1))[0] % s.length];
  return [r(A), r(a), r(a), r(a), r(n), r(n), r(a), r(A), r(n), r(a)].join("");
}
async function mostrarCredenciales(usuario, clave) {
  await dialogo({ icono: "llave", titulo: "Comparte estos datos", html: `<p>Entrégale a la persona su usuario y contraseña temporal. Al entrar por primera vez, la app le pedirá crear su propia contraseña.</p>
    <div class="panel" style="padding:1rem;display:grid;gap:.4rem;font-size:.95em"><div>Usuario: <span class="mono">${esc(usuario)}</span></div><div>Contraseña temporal: <span class="mono">${esc(clave)}</span></div><div style="color:var(--suave);font-size:.85em">Enlace: ${esc(location.origin)}</div></div>`,
    botones: [{ txt: "Copiar datos", valor: "copiar", icono: "copiar" }, { txt: "Listo", clase: "primario", valor: true }],
    alEnviar: async (d, v) => { if (v === "copiar") { await navigator.clipboard.writeText(`${nombreApp}\n${location.origin}\nUsuario: ${usuario}\nContraseña temporal: ${clave}`).catch(() => {}); avisar("Datos copiados.", "ok", 2000); throw new Error(""); } return true; } });
}
$("#nuevoUsuario").onclick = async () => {
  const clave = claveAleatoria();
  const r = await dialogo({
    icono: "usuarios", titulo: "Nuevo usuario", ancho: "560px",
    html: `<form class="form-ajustes">
      <div class="fila-2"><label class="campo">Nombre completo<input class="entrada" name="nombre" required></label><label class="campo">Cargo<input class="entrada" name="cargo" placeholder="Técnico electricista"></label></div>
      <div class="fila-2"><label class="campo">Usuario<input class="entrada" name="usuario" required autocapitalize="none" spellcheck="false" placeholder="ej. kennet.flores"></label>
        <label class="campo">Rol<select class="entrada" name="rol"><option value="tecnico">Técnico</option><option value="admin">Administrador</option></select></label></div>
      <label class="campo">Contraseña temporal<input class="entrada mono" name="clave" value="${clave}" required><small>La persona la cambiará al entrar por primera vez.</small></label>
      <div class="error-txt"></div></form>`,
    botones: [{ txt: "Cancelar", valor: false }, { txt: "Crear usuario", clase: "primario", valor: true }],
    alEnviar: async d => { await json("/api/usuarios", "POST", d); return d; },
  });
  if (r) { avisar(`Usuario ${r.usuario} creado.`, "ok"); cargarUsuarios(); mostrarCredenciales(r.usuario.trim(), r.clave); }
};
async function editarUsuario(u) {
  const propio = u.id === yo.id;
  const r = await dialogo({
    icono: "lapiz", titulo: `Editar a ${u.nombre}`,
    html: `<form class="form-ajustes">
      <div class="fila-2"><label class="campo">Nombre<input class="entrada" name="nombre" value="${esc(u.nombre)}" required></label><label class="campo">Cargo<input class="entrada" name="cargo" value="${esc(u.cargo || "")}"></label></div>
      <div class="fila-2"><label class="campo">Rol<select class="entrada" name="rol" ${propio ? "disabled" : ""}><option value="tecnico" ${u.rol === "tecnico" ? "selected" : ""}>Técnico</option><option value="admin" ${u.rol === "admin" ? "selected" : ""}>Administrador</option></select></label>
        <label class="campo">Estado<select class="entrada" name="activo" ${propio ? "disabled" : ""}><option value="1" ${u.activo ? "selected" : ""}>Activo</option><option value="0" ${u.activo ? "" : "selected"}>Desactivado (no puede entrar)</option></select></label></div>
      ${propio ? '<small style="color:var(--suave)">No puedes cambiar tu propio rol ni desactivar tu cuenta.</small>' : ""}
      <div class="error-txt"></div></form>`,
    botones: [{ txt: "Cancelar", valor: false }, { txt: "Guardar", clase: "primario", valor: true }],
    alEnviar: async d => json(`/api/usuarios/${u.id}`, "PATCH", { nombre: d.nombre, cargo: d.cargo, ...(propio ? {} : { rol: d.rol, activo: d.activo === "1" }) }),
  });
  if (r) { avisar("Usuario actualizado.", "ok"); if (propio) { yo = { ...yo, ...r }; pintarYo(); } cargarUsuarios(); }
}
async function restablecerClave(u) {
  const clave = claveAleatoria();
  const r = await dialogo({
    icono: "llave", titulo: "Restablecer contraseña",
    html: `<p>Se le pondrá una contraseña temporal a <b>${esc(u.nombre)}</b> y se cerrarán sus sesiones abiertas.</p><form class="form-ajustes"><label class="campo">Contraseña temporal<input class="entrada mono" name="clave" value="${clave}" required></label><div class="error-txt"></div></form>`,
    botones: [{ txt: "Cancelar", valor: false }, { txt: "Restablecer", clase: "primario", valor: true }],
    alEnviar: async d => { await json(`/api/usuarios/${u.id}/clave`, "POST", { clave: d.clave }); return d.clave; },
  });
  if (r) { cargarUsuarios(); if (u.id !== yo.id) mostrarCredenciales(u.usuario, r); else avisar("Contraseña actualizada.", "ok"); }
}
async function borrarUsuario(u) {
  if (!(await confirmar("Borrar usuario", `Se borrará la cuenta de <b>${esc(u.nombre)}</b>. Ya no podrá entrar. Sus casos y hojas se conservan en la base de datos.`, "Borrar usuario", true))) return;
  try { await api(`/api/usuarios/${u.id}`, { method: "DELETE" }); avisar("Usuario borrado.", "ok"); cargarUsuarios(); }
  catch (e) { if (e.message !== "sesion") avisar(e.message, "error"); }
}

/* ============================================================
   Ajustes y app instalable
   ============================================================ */
let eventoInstalar = null;
const esIOS = /iPhone|iPad|iPod/.test(navigator.userAgent);
const instalada = () => matchMedia("(display-mode: standalone)").matches || navigator.standalone;
addEventListener("beforeinstallprompt", e => { e.preventDefault(); eventoInstalar = e; $('[data-accion="instalar"]').hidden = false; });
addEventListener("appinstalled", () => { eventoInstalar = null; $('[data-accion="instalar"]').hidden = true; avisar("App instalada. Ábrela desde su ícono.", "ok"); cargarAjustes(); });
async function instalar() {
  if (eventoInstalar) { eventoInstalar.prompt(); await eventoInstalar.userChoice; eventoInstalar = null; return; }
  const pasos = esIOS ? "En iPhone (Safari): toca <b>Compartir</b> <span style='font-size:1.1em'>⎋</span> › <b>Agregar a pantalla de inicio</b> › <b>Agregar</b>."
    : /Android/.test(navigator.userAgent) ? "En Android (Chrome): toca el menú <b>⋮</b> › <b>Instalar app</b> o <b>Agregar a la pantalla principal</b>."
      : "En la PC (Chrome, Edge o Brave): haz clic en el ícono de <b>instalar</b> al final de la barra de direcciones, o en el menú › <b>Instalar " + esc(nombreApp) + "</b>.";
  dialogo({ icono: "descargar", titulo: "Instalar la app", html: `<p>${pasos}</p><p>Necesitas abrirla con el enlace <b>https://</b> del túnel (o en localhost en la PC servidor).</p>` });
}
$("#btnInstalar").onclick = instalar;
function cargarAjustes() {
  pintarYo(); llenarVoces();
  $("#txtInstalar").textContent = instalada() ? "Ya la estás usando como app instalada." : "Ábrela como una app, con su propio ícono y sin la barra del navegador.";
  $("#btnInstalar").hidden = instalada();
  const s = servidor;
  $("#infoServidor").textContent = `${location.host} · ${s.modo === "nube" ? "en la nube" : "en esta red"} · IA ${s.ollama ? (s.modelo || "—") : "sin conexión"} · base ${s.db || "—"}`;
}
if ("serviceWorker" in navigator && window.isSecureContext) navigator.serviceWorker.register("/sw.js").catch(() => {});

arrancar();

/* "Personalizar la app" desde el menú del usuario: abre Ajustes y baja hasta los colores */
document.addEventListener("click", e => {
  if (!e.target.closest('[data-ir="personalizar"]')) return;
  setTimeout(() => { const p = $("#acentos")?.closest(".panel"); p?.scrollIntoView({ behavior: "smooth", block: "start" }); p?.classList.add("resaltar"); setTimeout(() => p?.classList.remove("resaltar"), 1600); }, 350);
});

/* ============================================================
   Tour de la app: el Ing. Volta muestra cada sección
   ============================================================ */
const PASOS_TOUR = [
  { ruta: "inicio", sel: ".hero", titulo: "¡Hola! Soy el Ing. Volta", texto: "Te muestro la app en un minuto. Este es el Inicio: aquí ves cómo van tus casos y empiezas un diagnóstico." },
  { ruta: "inicio", sel: ".osc-hero-caja", titulo: "Un variador en vivo", texto: "Este motor virtual arranca con una rampa de 0 a 60 Hz. Ves los pulsos PWM y la corriente de las 3 fases, como en un osciloscopio. Tócalo para volver a arrancarlo." },
  { ruta: "inicio", sel: ".acciones-hero", titulo: "Atajos", texto: "Desde aquí reportas una falla, lees la placa de un motor, el código del display o escuchas el ruido del motor." },
  { ruta: "diagnostico/nuevo", sel: "#pie .caja", titulo: "Cuéntame la falla", texto: "Escribe la marca, el modelo y qué pasa. Yo busco en los manuales y en internet, y te doy la causa y los pasos." },
  { ruta: "diagnostico/nuevo", sel: "#btnCamara", titulo: "Foto al equipo", texto: "Tómale foto al display con el código de falla o a la placa del motor. La IA lee lo que dice." },
  { ruta: "diagnostico/nuevo", sel: "#btnMic", titulo: "Mensaje de voz", texto: "Si no quieres escribir, dímelo hablando." },
  { ruta: "diagnostico/nuevo", sel: "#btnManos", titulo: "Manos libres", texto: "Para trabajar con guantes: conversamos por voz. Te leo los pasos y tú me dices «siguiente» cuando termines cada uno." },
  { ruta: "diagnostico/nuevo", sel: "#btnOido", titulo: "Escuchar el motor", texto: "Acerca el celular al motor y analizo su sonido: zumbido eléctrico, ruido de rodamientos o golpeteo." },
  { ruta: "equipos", sel: "#tarjetasEquipos .tarjeta-eq, #nuevoEquipo", titulo: "Tus equipos", texto: "Registra tus variadores y motores. Cada uno tiene su QR para pegarlo en el tablero y te digo cuáles hay que revisar pronto." },
  { ruta: "estadisticas", sel: "#estPrediccion", fallback: ".kpis", titulo: "Predicción de fallas", texto: "Con el historial aprendo qué equipos tienen más riesgo de fallar el próximo mes. Es machine learning con tus propios datos." },
  { ruta: "hojas", sel: "#vHojas .cab-vista", titulo: "Hojas de mantenimiento", texto: "Cuando resuelves un caso, armo la hoja con las normas ISO que aplican, lista para imprimir." },
  { ruta: "ajustes", sel: "#acentos", titulo: "Hazla tuya", texto: "Cambia el color, el tema y más. ¡Eso es todo! Cuando quieras, empieza un diagnóstico." },
];
let tour = null;
function iniciarTour() {
  terminarTour();
  document.body.classList.remove("nav-abierto");
  const el = document.createElement("div"); el.className = "tour";
  el.innerHTML = `<div class="tour-foco"></div>
    <div class="tour-globo" role="dialog" aria-live="polite">${VOLTA_SVG}<div class="tour-txt"><b></b><p></p>
      <div class="tour-pie"><span class="tour-puntos">${PASOS_TOUR.map(() => "<i></i>").join("")}</span>
      <button class="btn fantasma" data-t="salir">Salir</button><button class="btn" data-t="atras">${ico("derecha")}</button><button class="btn primario" data-t="sig">Siguiente</button></div></div></div>`;
  document.body.appendChild(el);
  tour = { el, i: 0 };
  $("[data-t=salir]", el).onclick = terminarTour;
  $("[data-t=atras]", el).onclick = () => pasoTour(tour.i - 1);
  $("[data-t=sig]", el).onclick = () => pasoTour(tour.i + 1);
  addEventListener("keydown", teclaTour); addEventListener("resize", ubicarTour);
  try { localStorage.setItem("tourVisto", "1"); } catch (e) {}
  pasoTour(0);
}
function teclaTour(e) { if (!tour) return; if (e.key === "Escape") terminarTour(); if (e.key === "ArrowRight") pasoTour(tour.i + 1); if (e.key === "ArrowLeft") pasoTour(tour.i - 1); }
async function pasoTour(n) {
  if (!tour || n < 0) return;
  if (n >= PASOS_TOUR.length) { chispas($("[data-t=sig]", tour.el), 22); setTimeout(terminarTour, 500); return; }
  tour.i = n;
  const p = PASOS_TOUR[n], el = tour.el;
  el.classList.add("moviendo");
  if (!location.hash.startsWith("#/" + p.ruta)) { location.hash = "#/" + p.ruta; await espera(650); }
  let objetivo = $(p.sel); if (!objetivo || !objetivo.offsetParent) objetivo = p.fallback ? $(p.fallback) : null;
  tour.objetivo = objetivo && objetivo.offsetParent ? objetivo : null;
  tour.objetivo?.scrollIntoView({ block: "center", behavior: sinMovimiento ? "auto" : "smooth" });
  await espera(sinMovimiento ? 0 : 320);
  if (!tour) return;
  $(".tour-txt b", el).textContent = p.titulo; $(".tour-txt p", el).textContent = p.texto;
  $$(".tour-puntos i", el).forEach((d, k) => d.classList.toggle("on", k <= n));
  $("[data-t=atras]", el).disabled = n === 0;
  $("[data-t=sig]", el).textContent = n === PASOS_TOUR.length - 1 ? "¡Listo!" : "Siguiente";
  ubicarTour();
  el.classList.remove("moviendo");
  const g = $(".tour-globo", el); g.classList.remove("rebota"); void g.offsetWidth; g.classList.add("rebota");
}
function ubicarTour() {
  if (!tour) return;
  const foco = $(".tour-foco", tour.el), g = $(".tour-globo", tour.el), o = tour.objetivo;
  const m = 8, gw = Math.min(400, innerWidth - 24);
  g.style.width = gw + "px";
  if (!o) { foco.style.cssText = `left:50%;top:50%;width:0;height:0`; g.style.left = (innerWidth - gw) / 2 + "px"; g.style.top = (innerHeight / 2 - 90) + "px"; return; }
  const r = o.getBoundingClientRect();
  foco.style.cssText = `left:${r.left - m}px;top:${r.top - m}px;width:${r.width + 2 * m}px;height:${r.height + 2 * m}px`;
  const gh = g.offsetHeight || 170;
  let top = r.bottom + m + 14; if (top + gh > innerHeight - 12) top = Math.max(12, r.top - m - 14 - gh);
  if (top < 12) top = Math.min(innerHeight - gh - 12, r.top + 20);
  const left = Math.min(innerWidth - gw - 12, Math.max(12, r.left + r.width / 2 - gw / 2));
  g.style.left = left + "px"; g.style.top = top + "px";
}
function terminarTour() {
  if (!tour) return;
  const el = tour.el; tour = null;
  removeEventListener("keydown", teclaTour); removeEventListener("resize", ubicarTour);
  el.classList.add("sale"); setTimeout(() => el.remove(), 300);
}
// La primera vez que alguien entra, el Ing. Volta se ofrece a mostrarle la app
function ofrecerTour() {
  if (leer("tourVisto", "") || $(".invita-tour")) return;
  const d = document.createElement("div"); d.className = "invita-guia invita-tour";
  d.innerHTML = `${VOLTA_SVG}<div><b>¿Primera vez aquí?</b><small>Te muestro la app en un minuto</small></div>
    <button class="btn primario chico">Ver el tour</button><button class="boton-r" title="Ahora no">${ico("x")}</button>`;
  document.body.appendChild(d);
  $(".btn", d).onclick = () => { d.remove(); iniciarTour(); };
  $(".boton-r", d).onclick = () => { try { localStorage.setItem("tourVisto", "1"); } catch (e) {} d.classList.add("sale"); setTimeout(() => d.remove(), 300); };
}

/* ============================================================
   Manos libres: conversar por voz y avanzar los pasos hablando
   ============================================================ */
let manos = null;
const COMANDOS = {
  salir: /^(salir|sal|terminar|termina|adi[oó]s|ya no|detente|para|stop|exit)\b/i,
  siguiente: /^(siguiente|sigue|listo|ya|hecho|ok|okay|continua|continúa|next|done)\b/i,
  repite: /^(repite|repetir|otra vez|de nuevo|qu[eé] dijiste|repeat)\b/i,
  anterior: /^(anterior|atr[aá]s|regresa|back)\b/i,
  si: /^(s[ií]|s[ií] ya|ya funciona|funciona|resuelto|yes)\b/i,
  no: /^(no|sigue fallando|todav[ií]a no|no funciona)\b/i,
};
function abrirManos() {
  if (manos) return;
  if (!location.hash.startsWith("#/diagnostico")) location.hash = "#/diagnostico/" + (actual || "nuevo");
  const el = document.createElement("div"); el.className = "manos";
  el.innerHTML = `<div class="manos-caja">${VOLTA_SVG}
    <div class="anillo"><i></i></div>
    <b class="manos-estado">Preparando…</b>
    <p class="manos-dice"></p>
    <p class="manos-tu"></p>
    <div class="manos-ayuda">Di: <span>«siguiente»</span> <span>«repite»</span> <span>«anterior»</span> <span>«salir»</span></div>
    <button class="btn" data-m="hablar">${ico("mic")}Hablar ahora</button>
    <button class="btn peligro" data-m="salir">${ico("x")}Terminar</button></div>`;
  document.body.appendChild(el);
  manos = { el, vivo: true, pasos: [], i: -1, voz: document.createElement("button"), fase: "", sinOir: 0, forzar: null };
  $("[data-m=salir]", el).onclick = () => cerrarManos();
  $("[data-m=hablar]", el).onclick = () => { detenerVoz(); manos?.forzar?.(); };
  requestAnimationFrame(() => el.classList.add("abierta"));
  cicloManos(true);
}
function cerrarManos(msg) {
  if (!manos) return;
  const m = manos; manos = null; m.vivo = false;
  detenerVoz(); m.cortar?.();
  m.el.classList.remove("abierta"); setTimeout(() => m.el.remove(), 350);
  if (msg) avisar(msg, "info");
}
function faseManos(fase, texto) {
  if (!manos) return;
  manos.fase = fase; manos.el.dataset.fase = fase;
  $(".manos-estado", manos.el).textContent = { escuchando: "Te escucho…", pensando: "Pensando…", hablando: "Hablando…", transcribiendo: "Entendiendo…" }[fase] || texto || "";
}
function decirManos(texto) {
  return new Promise(res => {
    if (!manos) return res();
    faseManos("hablando");
    $(".manos-dice", manos.el).textContent = texto.length > 260 ? texto.slice(0, 260) + "…" : texto;
    const btn = manos.voz; hablar(textoParaVoz(texto), btn);
    const t0 = Date.now(), maxMs = 8000 + texto.length * 90;
    const mira = setInterval(() => {
      manos?.el.classList.toggle("hablando", btn.classList.contains("on"));
      if (!manos || (!btn.classList.contains("on") && Date.now() - t0 > 600) || Date.now() - t0 > maxMs) { clearInterval(mira); manos?.el.classList.remove("hablando"); res(); }
    }, 150);
    manos.forzar = () => { clearInterval(mira); manos?.el.classList.remove("hablando"); res(); };
  });
}
// Graba hasta que la persona deja de hablar (detección de voz por energía con piso de ruido adaptable)
async function escucharFrase() {
  const stream = await obtenerMicrofono(); if (!stream || !manos) { stream?.getTracks().forEach(t => t.stop()); return null; }
  return new Promise(res => {
    const ctx = new AC(), fuente = ctx.createMediaStreamSource(stream), nodo = ctx.createScriptProcessor(4096, 1, 1);
    const trozos = [], tasa = ctx.sampleRate, bloque = 4096 / tasa;
    let ruido = 0.01, hablo = false, silencio = 0, total = 0, previos = [];
    const fin = (ok) => {
      try { fuente.disconnect(); nodo.disconnect(); } catch (e) {}
      stream.getTracks().forEach(t => t.stop()); ctx.close().catch(() => {});
      if (manos) { manos.cortar = null; manos.forzar = null; $(".anillo i", manos.el).style.transform = "scale(1)"; }
      res(ok && hablo ? aWav(trozos, tasa) : null);
    };
    if (manos) { manos.cortar = () => fin(false); manos.forzar = () => fin(true); }
    nodo.onaudioprocess = ev => {
      const d = new Float32Array(ev.inputBuffer.getChannelData(0)); total += bloque;
      let s = 0; for (let i = 0; i < d.length; i += 2) s += d[i] * d[i];
      const rms = Math.sqrt(s / (d.length / 2));
      if (manos) $(".anillo i", manos.el).style.transform = `scale(${1 + Math.min(1.2, rms * 14)})`;
      const umbral = Math.max(0.015, ruido * 3);
      if (!hablo) {
        ruido = ruido * 0.95 + rms * 0.05;
        previos.push(d); if (previos.length > 3) previos.shift();   // guarda el inicio de la frase
        if (rms > umbral) { hablo = true; trozos.push(...previos); }
        else if (total > 9) return fin(false);
      } else {
        trozos.push(d);
        silencio = rms < umbral * 0.7 ? silencio + bloque : 0;
        if (silencio > 1.2 || total > 20) return fin(true);
      }
    };
    fuente.connect(nodo); nodo.connect(ctx.destination);
  });
}
async function oirManos() {
  if (!manos) return "";
  faseManos("escuchando"); $(".manos-tu", manos.el).textContent = "";
  const wav = await escucharFrase();
  if (!manos) return "";
  if (!wav) { manos.sinOir++; return ""; }
  manos.sinOir = 0; faseManos("transcribiendo");
  const fd = new FormData(); fd.append("audio", wav, "voz.wav"); fd.append("idioma", idioma());
  try {
    const t = ((await (await api("/api/transcribir", { method: "POST", body: fd })).json()).texto || "").trim();
    if (manos) $(".manos-tu", manos.el).textContent = t ? `Tú: «${t}»` : "";
    return t;
  } catch (e) { if (e.message !== "sesion") avisar("No pude pasar el audio a texto: " + e.message, "error"); return ""; }
}
async function decirPaso() {
  const m = manos; if (!m) return;
  if (m.i >= m.pasos.length) return decirManos("Terminaste todos los pasos. ¿Se resolvió la falla? Dime sí o no.");
  const txt = m.pasos[m.i].replace(/\*\*/g, "");
  await decirManos(`Paso ${m.i + 1} de ${m.pasos.length}. ${txt}. ${m.i === 0 ? "Cuando termines, di siguiente." : ""}`);
}
async function cicloManos(inicio = false) {
  if (inicio) await decirManos(actual ? "Aquí estoy. Cuéntame qué más pasa con el equipo." : "Hola, soy el Ing. Volta. Cuéntame la falla: marca, modelo y qué está pasando.");
  while (manos?.vivo) {
    const dicho = await oirManos();
    if (!manos) return;
    if (!dicho) {
      if (manos.sinOir >= 3) return cerrarManos("Salí de manos libres porque no te escuché.");
      if (manos.sinOir === 2) await decirManos("¿Sigues ahí? Di algo o di salir.");
      continue;
    }
    const enPasos = manos.pasos.length && manos.i >= 0;
    if (COMANDOS.salir.test(dicho)) { await decirManos("Listo, salgo de manos libres."); return cerrarManos(); }
    if (enPasos && manos.i >= manos.pasos.length) {
      if (COMANDOS.si.test(dicho)) { await decirManos("¡Excelente trabajo! Cierro el caso."); cerrarManos(); if (!$("#btnResuelto").hidden) $("#btnResuelto").click(); return; }
      if (COMANDOS.no.test(dicho)) { manos.pasos = []; manos.i = -1; await responderManos("Hice todos los pasos y la falla sigue."); continue; }
    }
    if (enPasos && COMANDOS.siguiente.test(dicho)) { manos.i++; await decirPaso(); continue; }
    if (enPasos && COMANDOS.repite.test(dicho)) { await decirPaso(); continue; }
    if (enPasos && COMANDOS.anterior.test(dicho)) { manos.i = Math.max(0, manos.i - 1); await decirPaso(); continue; }
    await responderManos(dicho);
  }
}
async function responderManos(texto) {
  faseManos("pensando"); $(".manos-dice", manos.el).textContent = "";
  const resp = await enviar(texto);
  if (!manos) return;
  if (!resp) { await decirManos("No pude responder. Intenta de nuevo."); return; }
  const pasos = pasosDe(resp);
  // Lo que va antes de los pasos (diagnóstico y causas), resumido para escucharlo
  const antes = resp.split(/\n\s*1[.)]\s/)[0].replace(/\|.*\|/g, "").replace(/\[(M|W|I)\d+\]/g, "");
  const resumen = textoParaVoz(antes).slice(0, 420);
  manos.pasos = pasos; manos.i = pasos.length ? 0 : -1;
  if (pasos.length) { await decirManos(`${resumen} Tengo ${pasos.length} pasos para ti.`); await decirPaso(); }
  else await decirManos(textoParaVoz(resp).slice(0, 700));
}
$("#btnManos").onclick = () => manos ? cerrarManos() : abrirManos();

/* ============================================================
   Escuchar el motor: espectro de frecuencias del sonido
   Ayuda orientativa (el micrófono del celular no reemplaza un analizador de vibraciones)
   ============================================================ */
let oido = null;
function abrirOido() {
  cerrarOido();
  const el = document.createElement("div"); el.className = "modal abierto oido-modal";
  el.innerHTML = `<div class="ventana oido"><div class="v-cab"><div class="ic-v">${ico("ondas")}</div><h3>Escuchar el motor</h3><button class="boton-r" data-o="x" style="margin-left:auto">${ico("x")}</button></div>
    <div class="v-cuerpo">
      <p class="tenue-p">${ico("info")}Acerca el celular al motor (sin tocar partes en movimiento) y toca <b>Analizar</b>. Grabo 6 segundos.</p>
      <div class="oido-graf"><canvas class="espectro"></canvas><canvas class="cascada"></canvas><div class="ejes"><span>50 Hz</span><span>200</span><span>1 k</span><span>5 kHz</span><span>12 kHz</span></div></div>
      <div class="oido-datos"><label class="campo">Velocidad del motor (rpm)<input class="entrada mono" name="rpm" type="number" value="1750" min="300" max="3700"></label>
        <label class="campo">Red eléctrica<select class="entrada" name="red"><option value="60">60 Hz</option><option value="50">50 Hz</option></select></label></div>
      <div class="oido-res" hidden></div>
    </div>
    <div class="v-pie"><span class="oido-cuenta mono"></span><button class="btn" data-o="enviar" hidden>${ico("chat")}Enviar al diagnóstico</button><button class="btn primario" data-o="analizar">${ico("ondas")}Analizar 6 s</button></div></div>`;
  document.body.appendChild(el);
  oido = { el, vivo: true };
  $("[data-o=x]", el).onclick = cerrarOido;
  el.addEventListener("click", e => { if (e.target === el) cerrarOido(); });
  $("[data-o=analizar]", el).onclick = analizarMotor;
  iniciarEspectro();
}
function cerrarOido() {
  if (!oido) return;
  const o = oido; oido = null; o.vivo = false; cancelAnimationFrame(o.raf);
  o.stream?.getTracks().forEach(t => t.stop()); o.ctx?.close().catch(() => {});
  o.el.classList.remove("abierto"); setTimeout(() => o.el.remove(), 250);
}
async function iniciarEspectro() {
  const stream = await obtenerMicrofono();
  if (!oido) { stream?.getTracks().forEach(t => t.stop()); return; }
  if (!stream) { cerrarOido(); return; }
  const ctx = new AC(); if (ctx.state === "suspended") await ctx.resume();
  // Sin filtros de voz: se quiere el sonido real del motor
  const an = ctx.createAnalyser(); an.fftSize = 8192; an.smoothingTimeConstant = .6; an.minDecibels = -110; an.maxDecibels = -20;
  ctx.createMediaStreamSource(stream).connect(an);
  Object.assign(oido, { stream, ctx, an, datos: new Float32Array(an.frequencyBinCount), tiempo: new Float32Array(an.fftSize) });
  const cv = $(".espectro", oido.el), cas = $(".cascada", oido.el), c1 = cv.getContext("2d"), c2 = cas.getContext("2d"), dpr = Math.min(devicePixelRatio || 1, 2);
  const tam = () => { for (const c of [cv, cas]) { const r = c.getBoundingClientRect(); c.width = r.width * dpr; c.height = r.height * dpr; } };
  tam();
  const fMin = 40, fMax = 12000, binHz = ctx.sampleRate / an.fftSize;
  const xDe = f => Math.log(f / fMin) / Math.log(fMax / fMin);
  oido.xDe = xDe; oido.binHz = binHz;
  const col = getComputedStyle(document.documentElement).getPropertyValue("--primario").trim() || "#1e4fd6";
  const dibujar = () => {
    if (!oido?.vivo) return;
    an.getFloatFrequencyData(oido.datos);
    const W = cv.width, H = cv.height, d = oido.datos;
    c1.clearRect(0, 0, W, H);
    c1.strokeStyle = "rgba(127,140,160,.18)"; c1.lineWidth = 1;
    for (const f of [50, 100, 200, 500, 1000, 2000, 5000, 10000]) { const x = xDe(f) * W; c1.beginPath(); c1.moveTo(x, 0); c1.lineTo(x, H); c1.stroke(); }
    const grad = c1.createLinearGradient(0, 0, 0, H); grad.addColorStop(0, col); grad.addColorStop(1, "transparent");
    c1.beginPath(); c1.moveTo(0, H);
    for (let px = 0; px < W; px += 2 * dpr) {
      const f = fMin * Math.pow(fMax / fMin, px / W), b = Math.round(f / binHz);
      const v = Math.max(0, Math.min(1, (d[b] + 110) / 90));
      c1.lineTo(px, H - v * H * .95);
    }
    c1.lineTo(W, H); c1.closePath(); c1.globalAlpha = .35; c1.fillStyle = grad; c1.fill(); c1.globalAlpha = 1;
    c1.strokeStyle = col; c1.lineWidth = 1.6 * dpr; c1.stroke();
    // Cascada (espectrograma): cada cuadro baja una línea
    const Wc = cas.width, Hc = cas.height;
    c2.drawImage(cas, 0, 0, Wc, Hc - dpr, 0, dpr, Wc, Hc - dpr);
    for (let px = 0; px < Wc; px += dpr) {
      const f = fMin * Math.pow(fMax / fMin, px / Wc), b = Math.round(f / binHz), v = Math.max(0, Math.min(1, (d[b] + 105) / 80));
      c2.fillStyle = `hsl(${220 - v * 190}, 90%, ${8 + v * 55}%)`; c2.fillRect(px, 0, dpr, dpr);
    }
    if (oido.grabando) {
      oido.suma ??= new Float64Array(d.length); oido.cuadros = (oido.cuadros || 0) + 1;
      for (let i = 0; i < d.length; i++) oido.suma[i] += Math.pow(10, d[i] / 10);
      an.getFloatTimeDomainData(oido.tiempo);
      let pico = 0, s = 0; for (const v of oido.tiempo) { pico = Math.max(pico, Math.abs(v)); s += v * v; }
      const rms = Math.sqrt(s / oido.tiempo.length); oido.crestas = oido.crestas || []; if (rms > 1e-4) oido.crestas.push(pico / rms);
      oido.rmsMax = Math.max(oido.rmsMax || 0, rms);
    }
    oido.raf = requestAnimationFrame(dibujar);
  };
  dibujar();
}
async function analizarMotor() {
  if (!oido?.an) return avisar("Espera a que se abra el micrófono.", "aviso-a");
  const el = oido.el, btn = $("[data-o=analizar]", el);
  btn.disabled = true; $(".oido-res", el).hidden = true; $("[data-o=enviar]", el).hidden = true;
  Object.assign(oido, { grabando: true, suma: null, cuadros: 0, crestas: [], rmsMax: 0 });
  el.classList.add("grabando");
  for (let s = 6; s > 0; s--) { $(".oido-cuenta", el).textContent = `Escuchando… ${s}`; await espera(1000); if (!oido) return; }
  oido.grabando = false; el.classList.remove("grabando"); $(".oido-cuenta", el).textContent = ""; btn.disabled = false; btn.innerHTML = ico("ondas") + "Analizar otra vez";
  const r = diagnosticoSonido(); oido.resultado = r;
  const res = $(".oido-res", el); res.hidden = false;
  res.innerHTML = `<div class="nota-oido ${r.nivel}"><b>${r.titulo}</b><small>${r.nivel === "bajo" ? "Sonido muy bajo: acerca más el celular." : "Resultado orientativo, no reemplaza un análisis de vibraciones."}</small></div>
    <ul class="hallazgos-oido">${r.hallazgos.map(h => `<li class="${h.tipo}"><i></i><div><b>${h.t}</b><small>${h.d}</small></div></li>`).join("")}</ul>
    ${r.picos.length ? `<p class="tenue-p">Picos principales: ${r.picos.map(p => `<span class="mono">${p.f} Hz</span>`).join(" · ")}</p>` : ""}`;
  $("[data-o=enviar]", el).hidden = false;
  $("[data-o=enviar]", el).onclick = () => {
    const txt = `Analicé el sonido del motor (${$("[name=rpm]", el).value} rpm, red de ${$("[name=red]", el).value} Hz): ${r.hallazgos.map(h => h.t).join("; ")}. Picos en ${r.picos.map(p => p.f + " Hz").join(", ") || "—"}. ¿Qué puede ser y qué reviso?`;
    cerrarOido(); location.hash = "#/diagnostico/" + (actual || "nuevo");
    setTimeout(() => { entrada.value = txt; ajustar(); actualizarEnviar(); entrada.focus(); }, 300);
  };
}
function diagnosticoSonido() {
  const o = oido, n = o.cuadros || 1, binHz = o.binHz, esp = Array.from(o.suma || [], v => v / n);
  const rpm = +$("[name=rpm]", o.el).value || 1750, red = +$("[name=red]", o.el).value || 60;
  const db = esp.map(v => 10 * Math.log10(v + 1e-20));
  const banda = (a, b) => { let s = 0; for (let i = Math.max(1, Math.round(a / binHz)); i <= Math.min(esp.length - 1, Math.round(b / binHz)); i++) s += esp[i]; return s; };
  const total = banda(40, 12000) || 1e-20;
  const picoEn = (f, tol = 3) => {   // altura de un pico sobre su vecindario, en dB
    const i = Math.round(f / binHz), w = Math.max(1, Math.round(tol / binHz));
    let max = -999; for (let k = i - w; k <= i + w; k++) max = Math.max(max, db[k] ?? -999);
    let vec = 0, c = 0; for (let k = i - 12 * w; k <= i + 12 * w; k++) if (Math.abs(k - i) > 2 * w && db[k] != null) { vec += db[k]; c++; }
    return max - vec / Math.max(1, c);
  };
  // Picos principales entre 40 Hz y 8 kHz
  const picos = [];
  for (let i = Math.round(40 / binHz); i < Math.round(8000 / binHz); i++) {
    if (db[i] > db[i - 1] && db[i] >= db[i + 1]) { const p = picoEn(i * binHz, binHz * 1.5); if (p > 9) picos.push({ f: Math.round(i * binHz), p }); }
  }
  picos.sort((a, b) => b.p - a.p);
  const fr = rpm / 60, hallazgos = [];
  const zumbido = Math.max(picoEn(2 * red), picoEn(4 * red) - 3);
  if (zumbido > 14) hallazgos.push({ tipo: "medio", t: `Zumbido eléctrico fuerte a ${2 * red} Hz`, d: "Es el doble de la frecuencia de la red. Fuerte puede indicar desbalance o falta de fase, tensión alta o laminaciones flojas. Mide las tensiones y corrientes de las 3 fases." });
  else if (zumbido > 8) hallazgos.push({ tipo: "ok", t: `Zumbido eléctrico normal a ${2 * red} Hz`, d: "Todo motor de inducción tiene un zumbido leve al doble de la frecuencia de la red." });
  const unoX = Math.max(picoEn(fr, 2), picoEn(2 * fr, 2));
  if (unoX > 15) hallazgos.push({ tipo: "medio", t: `Tono a la velocidad de giro (${fr.toFixed(0)}–${(2 * fr).toFixed(0)} Hz)`, d: "Puede ser desbalance (1×) o desalineación (2×). El micrófono capta mal estas frecuencias bajas: confírmalo con un medidor de vibraciones." });
  const altas = banda(2500, 10000) / total, medias = banda(300, 2500) / total;
  if (altas > .35) hallazgos.push({ tipo: "alto", t: "Mucho ruido agudo (2.5–10 kHz)", d: "Suele venir de rodamientos gastados o sin grasa, o de roce. Revisa temperatura y juego del eje, y la lubricación." });
  else if (altas > .18) hallazgos.push({ tipo: "medio", t: "Algo de ruido agudo", d: "Vigila los rodamientos: compara con otra medición en unas semanas." });
  const tonoPwm = picos.find(p => p.f > 1800 && p.f < 8000 && p.p > 18);
  if (tonoPwm) hallazgos.push({ tipo: "ok", t: `Silbido tonal a ${tonoPwm.f} Hz`, d: "Si el motor va con variador, suele ser la frecuencia de conmutación (portadora PWM). Es normal; si molesta, se puede subir en los parámetros." });
  const cresta = o.crestas.length ? o.crestas.sort((a, b) => a - b)[Math.floor(o.crestas.length * .9)] : 0;
  if (cresta > 6) hallazgos.push({ tipo: "alto", t: "Golpes o impactos en el sonido", d: "Hay picos bruscos repetidos: puede ser holgura mecánica, un rodamiento dañado o algo rozando. Detén y revisa con el equipo desenergizado." });
  const bajo = (o.rmsMax || 0) < 0.004;
  if (!hallazgos.length && !bajo) hallazgos.push({ tipo: "ok", t: "No escuché nada fuera de lo común", d: medias > .5 ? "El sonido es parejo, sin tonos ni golpes marcados." : "Sin picos raros. Si el motor hace un ruido que te preocupa, graba más cerca de ese punto." });
  const peor = hallazgos.some(h => h.tipo === "alto") ? "alto" : hallazgos.some(h => h.tipo === "medio") ? "medio" : "ok";
  return { nivel: bajo ? "bajo" : peor, titulo: bajo ? "No llegó suficiente sonido" : { alto: "Hay algo que revisar", medio: "Vale la pena vigilarlo", ok: "Suena normal" }[peor], hallazgos: bajo ? [] : hallazgos, picos: picos.slice(0, 4) };
}
$("#btnOido").onclick = abrirOido;
$("#heroOido").onclick = abrirOido;
