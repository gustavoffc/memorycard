"use strict";
let D = { juegos: [], ajustes: { idioma: "es", tema: "sistema", orden: "nombre", vista: "lista", color: "juego", tono: 275, fondo: null, personales: [] }, tarea: null, jugando: null };
let vista = { que: "biblioteca", id: null }, elegido = null, filtro = "", genero = "", ultimoAviso = 0, antes = "";
const RANURAS = 5, VISTAS = ["lista", "mural", "vitrina"], GRUPOS = ["jugando", null, "pendiente", "pausado", "terminado", "abandonado"];
const $ = (s) => document.querySelector(s);

// ---- ayudas

const t = (clave, datos = {}) => (TEXTOS[D.ajustes.idioma][clave] ?? clave).replace(/\{(\w+)\}/g, (_, c) => datos[c] ?? "");

/** Crea un elemento. El texto entra siempre como texto, nunca como HTML. */
function h(que, atributos = {}, ...hijos) {
  const [etiqueta, ...clases] = que.split("."), e = document.createElement(etiqueta || "div");
  if (clases.length) e.className = clases.join(" ");
  for (const [c, v] of Object.entries(atributos)) {
    if (v === false || v == null) continue;
    if (c.startsWith("on")) e.addEventListener(c.slice(2), v);
    else if (c === "value") e.value = v;
    else e.setAttribute(c, v === true ? "" : v);
  }
  e.append(...hijos.flat(9).filter((x) => x != null && x !== false));
  return e;
}

async function pedir(ruta, datos) {
  let r;
  try {
    r = await fetch("/api/" + ruta, datos ? { method: "POST", body: JSON.stringify(datos) } : {});
  } catch {
    throw { error: "cortado" };
  }
  const cuerpo = r.headers.get("Content-Type")?.includes("json") ? await r.json() : {};
  if (!r.ok) throw cuerpo.error ? cuerpo : { error: "inesperado", detalle: r.status };
  return cuerpo;
}

/** Hace algo y muestra qué salió mal, si salió mal. */
const hacer = (ruta, datos = {}, alFinal) => async () => {
  try {
    const r = await pedir(ruta, datos);
    await alFinal?.(r);
    await actualizar();
  } catch (e) {
    if (!e.error) throw e;
    decir(t("x_" + e.error, e), true);
  }
};

function decir(texto, malo = false) {
  const a = h("p.aviso", { class: "aviso" + (malo ? " malo" : "") }, texto);
  const lugar = $("#avisos");
  lugar.append(a);
  lugar.hidePopover();
  lugar.showPopover();  // queda por encima de cualquier cuadro abierto
  setTimeout(() => { a.remove(); if (!lugar.children.length) lugar.hidePopover(); }, malo ? 9000 : 6000);
}

const regional = () => (D.ajustes.idioma === "es" ? "es-AR" : "en-US");
function tiempo(s) {
  const m = Math.floor(s / 60);
  return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m < 6000 && m % 60 ? ` ${m % 60} min` : ""}`;
}
function peso(b) {
  const [n, u] = b >= 2 ** 30 ? [b / 2 ** 30, "GB"] : b >= 1000 * 1024 ? [b / 2 ** 20, "MB"] : [Math.max(b / 1024, b ? 1 : 0), "KB"];
  return `${n.toLocaleString(regional(), { maximumFractionDigits: n < 10 && u !== "KB" ? 1 : 0 })} ${u}`;
}
function dia(seg) {
  if (!seg) return t("nunca");
  const f = new Date(seg * 1000), cero = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
  const n = Math.round((cero(new Date()) - cero(f)) / 864e5);
  return n <= 0 ? t("hoy") : n === 1 ? t("ayer") : n < 30 ? t("hace_dias", { n }) : f.toLocaleDateString(regional(), { day: "numeric", month: "short", year: "numeric" });
}
const fecha = (seg) => new Date(seg * 1000).toLocaleString(regional(), { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", hour12: D.ajustes.idioma === "en" });
const cuandoCopia = (seg) => `${dia(seg).replace(/^(Hoy|Ayer|Today|Yesterday|Hace)/, (p) => p.toLowerCase())}, ${new Date(seg * 1000).toLocaleTimeString(regional(), { hour: "2-digit", minute: "2-digit", hour12: D.ajustes.idioma === "en" })}`;
const arte = (j, tipo) => (j.arte[tipo] ? `/arte/${encodeURIComponent(j.id)}/${encodeURIComponent(j.arte[tipo])}` : null);
const buscable = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

function ordenados(lista) {
  const por = { ultima: (a, b) => (b.ultima || 0) - (a.ultima || 0), horas: (a, b) => b.total - a.total }[D.ajustes.orden];
  const nombre = (a, b) => a.nombre.localeCompare(b.nombre, undefined, { numeric: true });
  return [...lista].sort((a, b) => (por?.(a, b) || nombre(a, b)));
}
/** El juego que pinta la pantalla: el último que se tocó o, al abrir, el último jugado. */
const actual = () => D.juegos.find((j) => j.id === elegido) || ordenados(D.juegos.filter((j) => j.presente)).reduce((a, b) => ((b.ultima || 0) > (a?.ultima || 0) ? b : a || b), null);
const filtrados = () => D.juegos.filter((j) => buscable(j.nombre).includes(buscable(filtro)) && (!genero || j.generos?.includes(genero)));

/** El nombre de un género. Los que agregó la persona se muestran como los escribió. */
const nombreGenero = (g) => (GENEROS.includes(g) ? t("g_" + g) : g);
/** Los géneros que hay en la biblioteca, por nombre: [género, cuántos juegos]. */
function generosUsados() {
  const cuenta = new Map();
  for (const j of D.juegos) for (const g of j.generos || []) cuenta.set(g, (cuenta.get(g) || 0) + 1);
  return [...cuenta].sort((a, b) => nombreGenero(a[0]).localeCompare(nombreGenero(b[0])));
}

// ---- partes que se repiten

const boton = (texto, alTocar, clase = "", mas = {}) => h("button", { type: "button", class: clase, onclick: alTocar, ...mas }, texto);
const GENEROS = ["accion", "aventura", "rol", "jrpg", "fantasia", "cienciaficcion", "terror", "misterio", "disparos", "pelea", "sigilo", "supervivencia", "mundoabierto", "plataformas", "puzles", "estrategia", "turnos", "simulacion", "visual", "roguelike", "soulslike", "metroidvania", "ritmo", "cartas", "carreras", "deportes"];
const ICONOS = {
  biblioteca: "M4 3v14M8 3v14M12 3.500l4 13", partidas: "M5 2.500h7.500l3 3v12H5zM8 14.500v-2M10.250 14.500v-2M12.500 14.500v-2",
  ajustes: "M3 6h7M15 6h2M3 14h2M10 14h7M12.500 3.750a2.250 2.250 0 1 0 0 4.500a2.250 2.250 0 1 0 0-4.500M7.500 11.750a2.250 2.250 0 1 0 0 4.500a2.250 2.250 0 1 0 0-4.500",
  lista: "M3 3.500h4v13H3zM10.500 5H17M10.500 10H17M10.500 15H17", mural: "M3 3h3.500v6H3zM8.250 3h3.500v6h-3.500zM13.500 3H17v6h-3.500zM3 11h3.500v6H3zM8.250 11h3.500v6h-3.500zM13.500 11H17v6h-3.500z",
  estadisticas: "M3 17h14M5.500 14V9.500M10 14V4M14.500 14V7",
  reloj: "M10 3a7 7 0 1 0 0 14a7 7 0 1 0 0-14M10 6v4.250l2.750 1.750", vitrina: "M3 3h14v8.500H3zM3 14.500h3v2.500H3zM8.500 14.500h3v2.500h-3zM14 14.500h3v2.500h-3z", jugar: "M6 4l10 6-10 6z", volver: "M12 4l-6 6 6 6",
};
function icono(cual) {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS(s.namespaceURI, "path");
  s.setAttribute("viewBox", "0 0 20 20");
  s.setAttribute("aria-hidden", "true");
  if (cual === "jugar") s.setAttribute("class", "lleno");
  p.setAttribute("d", ICONOS[cual]);
  s.append(p);
  return s;
}
const varios = (j) => j.extra.discos?.length > 1;
const portada = (j) => h("span.portada", {}, arte(j, "portada") ? h("img", { src: arte(j, "portada"), alt: "", loading: "lazy" }) : h("span.sin-tapa", {}, j.nombre));

/** Los cinco lugares de la tarjeta de memoria: uno por versión guardada. */
const bloques = (cuantos, titulo) => h("span.bloques", { role: "img", "aria-label": titulo }, Array.from({ length: RANURAS }, (_, n) => h("i", { class: n < cuantos ? "lleno" : "" })));

function campoElegir(nombre, opciones, actual, alCambiar) {
  return h("select", { "aria-label": nombre, onchange: (e) => alCambiar(e.target.value) },
    opciones.map(([v, texto]) => h("option", { value: v, selected: v === String(actual) }, texto)));
}

// ---- estante

const buscador = () => h("input", { id: "filtro", type: "search", placeholder: t("filtrar"), "aria-label": t("filtrar"), value: filtro,
  oninput: (e) => { filtro = e.target.value; pintarTodo(); } });

/** Filtra la biblioteca por género. Si ningún juego tiene, no aparece. */
function elegirGenero() {
  const usados = generosUsados();
  if (genero && !usados.some(([g]) => g === genero)) genero = "";
  if (!usados.length) return null;
  const lista = campoElegir(t("g_filtrar"), [["", t("g_todos")], ...usados.map(([g, n]) => [g, `${nombreGenero(g)} (${n})`])], genero, (g) => { genero = g; pintarTodo(); });
  lista.id = "genero";
  return lista;
}

const elegirVista = () => h(".vistas", { role: "group", "aria-label": t("a_vista") }, VISTAS.map((v) => boton(icono(v), hacer("ajustes", { vista: v }, () => { if (vista.que === "juego" && v !== "lista") vista = { que: "biblioteca", id: null }; }), "",
  { title: t("vista_" + v), "aria-label": t("vista_" + v), "aria-pressed": String(D.ajustes.vista === v) })));

function pintarEstante() {
  const riel = D.ajustes.vista !== "lista", lista = ordenados(filtrados());
  const enlace = (que) => boton([icono(que), riel ? null : t(que)], () => ir(que), "enlace", { "data-que": que, title: riel ? t(que) : null, "aria-label": t(que) });
  const fila = (j) => h("li", {}, boton([portada(j), h("span.nombre", {}, j.nombre)], () => ir("juego", j.id), "fila" + (j.presente ? "" : " ausente"), { "data-id": j.id }));
  const grupo = (titulo, juegos) => juegos.length > 0 && h("section", {}, h("h2", {}, titulo), h("ul", {}, juegos.map(fila)));
  const arriba = $("#estante .lista")?.scrollTop || 0;
  $("#estante").className = riel ? "riel" : "";
  $("#estante").replaceChildren(
    h("header", {}, h("img", { src: "/web/icono.svg", alt: riel ? "MemoryCard" : "", width: 28, height: 28 }), riel ? "" : h("strong", {}, "MemoryCard")),
    h("nav", {}, enlace("biblioteca"), enlace("partidas"), enlace("estadisticas"), enlace("ajustes")),
    ...(riel ? [h("span.aire")] : [buscador(), elegirGenero() || "", h(".lista", {}, GRUPOS.map((g) => grupo(t("grupo_" + g), lista.filter((j) => j.presente && j.estado === g))),
      grupo(t("grupo_ausente"), lista.filter((j) => !j.presente)))]),
    h("footer", { hidden: true }), elegirVista());
  if (!riel) $("#estante .lista").scrollTop = arriba;
  marcarEstante();
  pintarPie();
}

/** Señala dónde se está sin rehacer el estante: si no, las tapas parpadean en cada clic. */
function marcarEstante() {
  for (const b of document.querySelectorAll("#estante [data-que], #estante [data-id]")) {
    const aca = b.dataset.id ? b.dataset.id === vista.id : b.dataset.que === (vista.que === "resumen" ? "estadisticas" : vista.que) && !vista.id;
    if (aca) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
  }
}

function pintarPie() {
  const pie = $("#estante footer");
  if (!pie) return;
  const { tarea, jugando } = D;
  pie.hidden = !tarea && !jugando;
  if (D.ajustes.vista !== "lista") pie.replaceChildren(h("span", {}, tarea ? t("t_" + tarea.que) : t("jugando")), tarea ? h("progress", { max: tarea.total || 1, value: tarea.total ? tarea.hechos : null }) : "");
  else if (tarea) pie.replaceChildren(h("span", {}, t("t_" + tarea.que)), h("progress", { max: tarea.total || 1, value: tarea.total ? tarea.hechos : null }));
  else if (jugando) pie.replaceChildren(h("span", {}, `${t("jugando")} ${jugando.nombre}`), h("span", {}, tiempo(jugando.abierto)));
}

// ---- pantallas

const PANTALLAS = {
  biblioteca() {
    if (!D.ajustes.carpeta && !D.juegos.length) {
      return h(".vacio", {}, h(".tarjeta-grande", {}, bloques(0, t("sin_copias"))), h("h1", {}, t("vacio_titulo")), h("p", {}, t("vacio_txt")),
        boton(t("elegir_carpeta"), hacer("carpeta"), "principal"));
    }
    const lista = ordenados(filtrados().filter((j) => j.presente)), modo = D.ajustes.vista, nada = lista.length || !(filtro || genero) ? null : h("p.nada", {}, t("nada"));
    const barra = h("header.barra", {}, modo === "lista" ? h("h1", {}, t("biblioteca")) : [buscador(), elegirGenero()], modo === "vitrina" ? null : h("span.dato", {}, lista.length === 1 ? t("un_juego") : t("n_juegos", { n: lista.length })),
        h("span.aire"), campoElegir(t("ordenar"), ["nombre", "ultima", "horas"].map((o) => [o, t("orden_" + o)]), D.ajustes.orden, (orden) => hacer("ajustes", { orden })()),
        boton(t("buscar_de_nuevo"), hacer("buscar"), "", { disabled: !!D.tarea }), boton(t("agregar"), hacer("agregar", {}, (r) => r.id && ir("juego", r.id))));
    if (modo === "vitrina" && lista.length) return vitrina(barra, lista);
    return h(".pagina", { class: "pagina" + (modo === "lista" ? "" : " mural") }, barra, nada, h("ul.grilla", {}, lista.map((j) => tapa(j, modo === "lista"))));
  },

  juego() {
    const j = D.juegos.find((x) => x.id === vista.id);
    if (!j) return PANTALLAS.biblioteca();
    const fondo = arte(j, "fondo");
    return h("article.juego", {},
      h(".heroe", {}, D.ajustes.vista === "lista" ? null : boton([icono("volver"), t("volver")], () => ir("biblioteca"), "volver"),
        fondo ? h("img.fondo", { src: fondo, alt: "" }) : portada(j),
        h("h1", {}, arte(j, "logo") ? h("img", { src: arte(j, "logo"), alt: j.nombre }) : j.nombre)),
      h(".mando", {}, jugar(j), horas(j), h("span.aire"), campoElegir(t("estado"), GRUPOS.map((g) => [String(g), t("estado_" + g)]), j.estado, (v) => hacer("juego", { id: j.id, estado: v === "null" ? null : v })()),
        boton(t("editar"), () => abrirEditor(j))),
      h(".cuerpo", {},
        h("section.sobre", {}, h("p", {}, resumen(j) || t("sin_descripcion")), j.estudio || j.anio ? h("p.dato", {}, [j.estudio, j.anio].filter(Boolean).join(", ")) : null,
          j.generos?.length ? h(".generos", {}, j.generos.map((g) => boton(nombreGenero(g), () => { genero = g; filtro = ""; pintarEstante(); ir("biblioteca"); }, "", { title: t("g_ver", { genero: nombreGenero(g) }) }))) : null,
          j.presente ? h(".botones", {}, boton(t("carpeta"), hacer("abrir", { id: j.id, que: "juego" }), "suave"), boton(t("borrar"), () => abrirBorrar(j), "suave", { disabled: !!D.tarea || !!D.jugando })) : null, historia(j)),
        tarjeta(j)));
  },

  partidas() {
    const lista = ordenados(D.juegos), copias = lista.reduce((n, j) => n + j.copias, 0), total = lista.reduce((n, j) => n + j.bytes, 0);
    const problema = (j) => (j.guardado.estado === "bien" ? null : h("span", { class: "marca " + j.guardado.estado }, t("v_" + j.guardado.estado)));
    return h(".pagina", {},
      h("header.barra", {}, h("h1", {}, t("p_titulo")), h("span.dato", {}, copias ? t("p_total", { n: copias, peso: peso(total) }) : ""), h("span.aire"),
        lista.some((j) => j.copias > RANURAS) ? boton(t("limpiar"), () => confirmar(t("limpiar"), [h("p", {}, t("limpiar_txt"))], t("a_papelera"), "limpiar", {}), "suave", { disabled: !!D.tarea }) : null,
        boton(t("copiar_todas"), hacer("copiar"), "principal", { disabled: !!D.tarea || !!D.jugando })),
      h("p.nota", {}, copias ? t("p_reglas") : t("p_ninguna"), " ", D.ajustes.destino ? h("span", {}, `${t("p_donde")} `, h("span.ruta", {}, D.ajustes.destino)) : null),
      h("table", {}, h("thead", {}, h("tr", {}, ["c_juego", "c_tarjeta", "c_copiada", "c_peso"].map((c) => h("th", { scope: "col" }, t(c))), h("th", {}))),
        h("tbody", {}, lista.map((j) => h("tr", {}, h("td", {}, boton([portada(j), h("span.nombre", {}, j.nombre)], () => ir("juego", j.id), "fila")),
          h("td", {}, bloques(j.copias, t("p_copias", { n: j.copias })), j.copias > RANURAS ? h("span.dato", {}, ` +${j.copias - RANURAS}`) : null),
          h("td", {}, j.copiado ? cuandoCopia(j.copiado) : j.extra.viejas?.length ? t("p_vieja", { cuando: dia(j.extra.viejas[0].cuando) }) : problema(j) || t("nunca"), j.copiado ? problema(j) : null),
          h("td", {}, j.bytes ? peso(j.bytes) : ""), h("td", {}, boton(t("copiar"), hacer("copiar", { id: j.id }), "suave", { disabled: !!D.tarea || !(j.presente || j.guardado.lugares.length), "aria-label": `${t("copiar")}: ${j.nombre}` })))))));
  },

  estadisticas: () => pantallaEstadisticas(),
  resumen: () => pantallaResumen(),

  ajustes() {
    const pestana = (cual) => h("button", { type: "button", role: "tab", id: "seccion-" + cual, name: "seccion-" + cual, "aria-controls": "panel", "aria-selected": String(cual === seccion),
      tabindex: cual === seccion ? 0 : -1, onclick: () => verSeccion(cual) }, t("sec_" + cual));
    return h(".pagina.angosta", {}, h("header.barra", {}, h("h1", {}, t("ajustes"))),
      h(".secciones", { role: "tablist", "aria-label": t("ajustes"), onkeydown: moverSeccion }, Object.keys(SECCIONES).map(pestana)),
      h("div", { role: "tabpanel", id: "panel", "aria-labelledby": "seccion-" + seccion }, SECCIONES[seccion]()));
  },
};

// ---- ajustes

/** Un renglón: a la izquierda qué es, a la derecha con qué se cambia y, si no entra ahí, abajo. El dibujo, si tiene, va adelante. */
const renglon = (titulo, detalle, control, abajo, dibujo) => h("section.ajuste", {}, dibujo, h(".que-es", {}, h("h2", {}, titulo), detalle), control, abajo && h(".abajo", {}, abajo));
const parrafo = (clave, datos) => h("p", {}, t(clave, datos));

/** Ajustes muestra un grupo por vez. */
const SECCIONES = {
  apariencia: () => [
    renglon(t("a_idioma"), null, opciones("idioma", [["en", "English"], ["es", "Español"]])),
    renglon(t("a_tema"), null, opciones("tema", ["sistema", "claro", "oscuro"].map((v) => [v, t("tema_" + v)]))),
    renglon(t("a_vista"), null, opciones("vista", VISTAS.map((v) => [v, t("vista_" + v)]))),
    renglon(t("a_color"), parrafo("a_color_txt"), null, elegirTema()),
    esEscena() || (conFondo() && /\.(gif|webp)$/.test(D.ajustes.fondo)) ? renglon(t("a_animar"), parrafo("a_animar_txt"), opciones("animar", ["frente", "siempre", "nunca"].map((v) => [v, t("animar_" + v)]))) : null,
    esEscena() && D.ajustes.animar !== "nunca" ? renglon(t("a_cuadros"), null, opciones("cuadros", ["ahorro", "normal", "alta"].map((v) => [v, t("cuadros_" + v)]))) : null],
  juegos: () => [
    renglon(t("a_carpeta"), [parrafo("a_carpeta_txt"), h("p.ruta", {}, D.ajustes.carpeta || "—")], boton(t("cambiar"), hacer("carpeta"))),
    renglon(t("a_segunda"), [parrafo("a_segunda_txt", { peso: peso(D.juegos.reduce((n, j) => n + j.ultima_copia, 0)) }), D.ajustes.segunda && !D.ajustes.segunda_esta ? parrafo("a_segunda_falta") : null,
      h("p.ruta", {}, D.ajustes.segunda || t("a_segunda_no"))], h(".botones", {}, D.ajustes.segunda ? boton(t("a_segunda_quitar"), hacer("segunda", { quitar: true }), "suave") : null,
      boton(t(D.ajustes.segunda ? "cambiar" : "elegir_segunda"), hacer("segunda"), "", { disabled: !!D.tarea })))],
  inicio: () => [encender("inicio"), encender("afuera"), renglon([t("a_acceso"), recomendado()], parrafo("a_acceso_txt"), botonAcceso())],
  acerca: () => [...elegirVersion(), renglon(t("a_contacto"), [parrafo("a_contacto_txt"), h("p.credito", {}, t("a_credito"))], contacto(), null, h("img.firma", { src: "/web/saku-mochi.png", width: 48, height: 48, alt: t("a_firma") })),
    renglon(t("a_bienvenida"), null, boton(t("bv_ver"), () => { otraVez = true; pintarBienvenida(); }))],
};
let seccion = "apariencia";

function verSeccion(cual) {
  seccion = cual;
  pintarPantalla();
  $("#pantalla").scrollTop = 0;
  $("#seccion-" + cual).focus({ preventScroll: true });
}

/** Con las flechas, Inicio y Fin se pasa de una pestaña a otra. */
function moverSeccion(e) {
  const todas = Object.keys(SECCIONES), n = todas.indexOf(seccion), a = { ArrowRight: n + 1, ArrowLeft: n - 1, Home: 0, End: -1 }[e.key];
  if (a === undefined) return;
  e.preventDefault();
  verSeccion(todas.at(a % todas.length));
}

/** Un grupo de opciones de Ajustes: se elige una y se guarda sola. */
const opciones = (clave, valores) => h(".opciones", { role: "radiogroup", "aria-label": t("a_" + clave) }, valores.map(([v, texto]) => h("label", {},
  h("input", { type: "radio", name: clave, value: v, checked: D.ajustes[clave] === v, onchange: hacer("ajustes", { [clave]: v }) }), h("span", {}, clave === "vista" ? icono(v) : "", texto))));

/** Una opción que se prende y se apaga. Si no se pudo guardar, la marca vuelve a su lugar. */
const marca = (clave, mas) => h("input", { type: "checkbox", name: clave, checked: D.ajustes[clave], ...mas, onchange: async ({ target }) => {
  await hacer("ajustes", { [clave]: target.checked })();
  target.checked = D.ajustes[clave];
} });

const encender = (clave) => renglon(h("label", { for: "llave-" + clave }, t("a_" + clave)), h("p", { id: "detalle-" + clave }, t(`a_${clave}_txt`)), marca(clave, { class: "llave", role: "switch", id: "llave-" + clave, "aria-describedby": "detalle-" + clave }));

/** La versión que se usa y, si hay una más nueva, el botón para instalarla ya. */
function elegirVersion() {
  const { version, version_lista: lista, de_git: git } = D.ajustes, novedades = boton(t("novedades"), hacer("contacto", { que: "novedades" }), "suave");
  const buscar = async (e) => {
    const b = e.currentTarget;
    b.disabled = true;
    b.textContent = t("buscando_version");
    await hacer("version", {}, (r) => r.lista || decir(t("m_al_dia")))();
    if (b.isConnected) { b.disabled = false; b.textContent = t("buscar_version"); }
  };
  if (git) return [renglon(t("version_actual", { version }), parrafo("a_de_git"), novedades)];
  return [encender("actualizar"),
    renglon(t("version_actual", { version }), lista ? parrafo("version_lista", { version: lista }) : null, h(".botones", {}, novedades,
      lista ? boton(t("reiniciar"), hacer("reiniciar", {}, () => new Promise(() => {})), "principal") : boton(t("buscar_version"), buscar)))];  // la ventana se cierra: no hay nada más que esperar
}

/** Las muestras de los temas y, debajo, lo que se puede ajustar del elegido. Los de un color son muchos: están detrás de un botón. */
let verColores = null;
function elegirTema() {
  const { color, fondo, tono } = D.ajustes, sinCambios = () => pintarPantalla();  // si se arrepiente en el cuadro de Windows, la marca vuelve a su lugar
  const muestra = (cual) => {
    const cuadro = h("span.cuadro", {}, cual === "fondo" && !fondo ? h("span.poner", {}, "+") : h("span.botoncito", {}, icono("jugar")));
    pintarMuestra(cuadro, cual).catch(() => { if (D.ajustes.personales.includes(cual)) cuadro.nextSibling.textContent = t("tema_malo", { archivo: cual + ".js" }); });
    return h("label.muestra", {}, h("input", { type: "radio", name: "color", value: cual, checked: color === cual,
      onchange: cual === "fondo" && !fondo ? hacer("fondo", {}, sinCambios) : hacer("ajustes", { color: cual }) }), cuadro, h("span", {}, D.ajustes.personales.includes(cual) ? cual : t("color_" + cual)));
  };
  const barra = h("input", { type: "range", name: "tono", min: 0, max: 359, value: tono, "aria-label": t("a_tono"),
    oninput: (e) => { D.ajustes.tono = +e.target.value; ambientar(actual()); pintarMuestra($('.muestra [value="propio"] + .cuadro'), "propio"); }, onchange: (e) => hacer("ajustes", { tono: +e.target.value })() });
  const lisos = Object.keys(TEMAS), guardados = h(".temas", { role: "radiogroup", "aria-label": t("a_colores"), id: "lisos" }), llave = boton("", () => { verColores = !verColores; mostrar(); }, "", { name: "lisos", "aria-controls": "lisos" });
  const mostrar = () => {
    guardados.hidden = !verColores;
    guardados.replaceChildren(...(verColores ? lisos.map(muestra) : []));
    llave.setAttribute("aria-expanded", String(verColores));
    llave.textContent = t(verColores ? "ocultar_colores" : "ver_colores", { n: lisos.length });
  };
  verColores ??= color in TEMAS;  // si el elegido es uno de esos, se ve apenas se entra
  mostrar();
  return [h(".temas", { role: "radiogroup", "aria-label": t("a_color") }, ["juego", "fondo", "propio"].map(muestra),
      h("h3", {}, t("a_animados")), [...ANIMADOS, ...D.ajustes.personales].map(muestra)),
    color === "propio" ? h("label.tono", {}, t("a_tono"), barra) : null,
    fondo && color === "fondo" ? h(".botones", {}, boton(t("fondo_cambiar"), hacer("fondo")), boton(t("fondo_quitar"), hacer("fondo", { quitar: true }), "suave")) : null,
    h("div", {}, llave), guardados];
}

const resumen = (j) => j[D.ajustes.idioma] || j.en || j.es;

/** El botón de jugar, o uno por disco. */
function jugar(j) {
  const uno = (texto, disco, puede) => boton([icono("jugar"), texto], hacer("jugar", { id: j.id, disco }), "jugar", { disabled: !puede || !!D.jugando });
  if (D.jugando?.id === j.id) return h(".jugar-lista", {}, uno(t(D.jugando.estado === "jugando" ? "jugando" : "abriendo"), 0, false));
  if (!j.presente) return h(".jugar-lista", {}, boton(t("no_instalado"), () => {}, "jugar", { disabled: true }));
  return h(".jugar-lista", {}, varios(j) ? j.extra.discos.map((_, n) => uno(t("jugar_disco", { n: n + 1 }), n, true)) : uno(t("jugar"), 0, true));
}

function horas(j) {
  const dato = (nombre, valor, titulo) => h("div", { title: titulo }, h("dt", {}, nombre), h("dd", {}, valor));
  if (!j.total && !j.veces) return j.presente ? h("p.dato", {}, t("sin_horas")) : null;
  return h("dl", {}, dato(t("tiempo"), tiempo(j.total), j.frente ? `${t("al_frente")}: ${tiempo(j.frente)}` : null),
    j.veces ? [dato(t("veces"), j.veces === 1 ? t("vez") : t("n_veces", { n: j.veces })), dato(t("ultima"), dia(j.ultima))] : null);
}

/** Una portada de la biblioteca: se abre al tocarla y se juega con el botón redondo. */
function tapa(j, conNombre) {
  const sello = j.guardado.estado === "nube" ? "nube" : j.copias ? "salvo" : null, dicho = sello && t("sello_" + sello);
  const datos = [h("span.nombre", {}, j.nombre), h("span.dato", {}, j.total ? tiempo(j.total) : "")];
  return h("li.tapa", {},
    boton([h("span.portada", {}, ...portada(j).childNodes, conNombre ? null : h("span.encima", {}, datos), j.nuevo ? h("span.nuevo", {}, t("nuevo")) : null,
      sello ? h("span", { class: "sello " + sello, title: dicho }, icono("partidas")) : null), conNombre ? h("span.pie", {}, h("span.nombre", {}, j.nombre), h("br"), datos[1]) : null],
    () => ir("juego", j.id), "abrir", { "data-id": j.id, "aria-label": [j.nombre, dicho].filter(Boolean).join(". ") }),
    varios(j) ? boton(icono("jugar"), () => ir("juego", j.id), "tocar", { title: t("elegir_disco"), "aria-label": `${t("elegir_disco")}: ${j.nombre}` })
      : boton(icono("jugar"), hacer("jugar", { id: j.id, disco: 0 }), "tocar", { title: t("jugar"), "aria-label": `${t("jugar")}: ${j.nombre}`, disabled: !!D.jugando }));
}

/** Un juego por vez, con su arte de punta a punta y los demás abajo. */
function vitrina(barra, lista) {
  const j = lista.find((x) => x.id === actual()?.id) || lista[0];
  rumbo = null;
  return h("article.vitrina", { onwheel: rodar }, escena(j), barra, h(".tira", { "aria-label": t("biblioteca"), role: "group", onscrollend: () => { rumbo = null; }, onpointerdown: agarrar, ondragstart: (e) => e.preventDefault() }, lista.map((x) =>
    boton(portada(x), () => (x.id === $(".tira [aria-current]")?.dataset.id ? ir("juego", x.id) : mostrar(x)), "", { "data-id": x.id, "aria-label": x.nombre, title: x.nombre, "aria-current": x.id === j.id ? "true" : null }))));
}

/** La rueda desliza la tira. Cada paso suma desde donde iba a parar: si no, al girar rápido se frena. */
let rumbo = null;
function rodar(e) {
  const tira = $(".tira"), todo = $("#pantalla");
  if (e.ctrlKey || Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
  if (!e.target.closest(".tira") && todo.scrollHeight > todo.clientHeight) return;  // ventana muy baja: la rueda sigue bajando la página
  e.preventDefault();
  envion = 0;
  rumbo = Math.max(0, Math.min(tira.scrollWidth - tira.clientWidth, (rumbo ?? tira.scrollLeft) + e.deltaY * (e.deltaMode ? 80 : 2)));
  tira.scrollTo({ left: rumbo });
}

/** Con el botón apretado la tira se arrastra y al soltarla sigue un poco. Si casi no se movió, es un clic en la portada. */
let envion = 0;
function agarrar(e) {
  const tira = e.currentTarget, x0 = e.clientX, desde = tira.scrollLeft;
  envion = 0;
  if (e.button || e.pointerType !== "mouse" || (e.target === tira && e.offsetY >= tira.clientHeight)) return;  // la barrita y el dedo ya andan solos
  let pasos = null;
  const mover = (m) => {
    if (!pasos && Math.abs(m.clientX - x0) < 6) return;
    if (!pasos) { pasos = []; rumbo = null; tira.setPointerCapture(m.pointerId); tira.classList.add("agarrada"); }
    pasos = [...pasos.filter((p) => m.timeStamp - p.t < 90), { t: m.timeStamp, x: m.clientX }];
    tira.scrollTo({ left: desde + x0 - m.clientX, behavior: "instant" });
  };
  const soltar = (s) => {
    tira.removeEventListener("pointermove", mover);
    for (const que of ["pointerup", "pointercancel"]) removeEventListener(que, soltar);
    if (!pasos) return;
    tira.classList.remove("agarrada");
    const frenar = (c) => { c.stopPropagation(); c.preventDefault(); };  // arrastrar no elige una portada
    tira.addEventListener("click", frenar, { capture: true, once: true });
    setTimeout(() => tira.removeEventListener("click", frenar, { capture: true }));
    const ultimos = pasos.filter((p) => s.timeStamp - p.t < 90), a = ultimos[0], b = ultimos.at(-1);
    if (ultimos.length > 1 && b.t > a.t && !matchMedia("(prefers-reduced-motion: reduce)").matches) seguir(tira, (a.x - b.x) / (b.t - a.t));
  };
  tira.addEventListener("pointermove", mover);
  for (const que of ["pointerup", "pointercancel"]) addEventListener(que, soltar);
}

/** El envión que le queda a la tira al soltarla: frena de a poco. */
function seguir(tira, velocidad) {
  let lugar = tira.scrollLeft, antes = performance.now();
  envion = velocidad;
  requestAnimationFrame(function paso(ahora) {
    if (Math.abs(envion) < .03 || !tira.isConnected) return;
    const ms = Math.max(0, ahora - antes);
    antes = ahora;
    lugar += envion * ms;
    envion *= Math.exp(-ms / 260);
    tira.scrollTo({ left: lugar, behavior: "instant" });
    requestAnimationFrame(paso);
  });
}

function escena(j) {
  const fondo = conFondo() ? null : arte(j, "fondo"), logo = arte(j, "logo");  // con imagen propia, que se vea esa
  return h(".escena", {}, fondo ? h("img.fondo", { src: fondo, alt: "" }) : arte(j, "portada") ? h("img.fondo-tapa", { src: arte(j, "portada"), alt: "" }) : null,
    h(".ficha", {}, h("h1", {}, logo ? h("img", { src: logo, alt: j.nombre }) : j.nombre), resumen(j) ? h("p.resumen", {}, resumen(j)) : null,
      h(".mando", {}, jugar(j), boton(t("ver_mas"), () => ir("juego", j.id)), horas(j))));
}

/** Cambia el juego de la vitrina sin rehacer la tira: si no, pierde el lugar y parpadea. */
function mostrar(j) {
  elegido = j.id;
  envion = 0;
  $(".escena").replaceWith(escena(j));
  for (const b of document.querySelectorAll(".tira button")) if (b.dataset.id === j.id) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
  acomodar();
  ambientar(j);
}
const acomodar = (behavior = "auto") => $(".tira [aria-current]")?.scrollIntoView({ block: "nearest", inline: "center", behavior });

document.addEventListener("keydown", (e) => {
  if ($("dialog[open]") || e.target.matches("input, select") || e.ctrlKey || e.altKey || e.metaKey) return;
  if (e.key === "Escape" && vista.que === "resumen") return ir("estadisticas");
  if (e.key === "Escape" && vista.que === "juego" && D.ajustes.vista !== "lista") return ir("biblioteca");
  const paso = { ArrowRight: 1, ArrowLeft: -1 }[e.key], tira = [...document.querySelectorAll(".tira button")];
  if (!paso || !tira.length) return;
  e.preventDefault();
  const b = tira[tira.findIndex((x) => x.hasAttribute("aria-current")) + paso];
  if (b) { mostrar(D.juegos.find((j) => j.id === b.dataset.id)); if (document.activeElement.closest(".tira")) b.focus({ preventScroll: true }); }
});

/** La tarjeta de memoria del juego: dice qué tan a salvo está la partida y qué se puede hacer. */
function tarjeta(j) {
  const g = j.guardado, zona = h("ol.ranuras", {}, Array.from({ length: RANURAS }, () => h("li", {}, t("libre"))));
  const viejas = h(".viejas");
  if (j.copias || j.extra.viejas?.length) {
    const fila = (c, cuando) => boton([h("b", {}, cuando), h("span", {}, peso(c.bytes))], () => abrirPoner(j, c), "", { disabled: !c.esta || !!D.tarea || !!D.jugando, title: t(c.esta ? "poner_esta" : "copia_no_esta") });
    pedir("copias?id=" + encodeURIComponent(j.id)).then((r) => {
      zona.replaceChildren(...Array.from({ length: Math.max(RANURAS, r.copias.length) }, (_, n) => (r.copias[n] ? h("li.lleno", {}, fila(r.copias[n], fecha(r.copias[n].cuando))) : h("li", {}, t("libre")))));
      if (r.viejas.length) viejas.replaceChildren(h("h3", {}, t("viejas")), h("ul.ranuras", {}, r.viejas.map((c) => h("li", {}, fila(c, dia(c.cuando))))));
    }).catch(() => {});
  }
  return h("section.tarjeta", { class: "tarjeta " + g.estado }, h(".etiqueta", {}, h("h2", {}, t("tarjeta")), h("p", {}, j.copiado ? t("ultima_copia", { cuando: cuandoCopia(j.copiado) }) : t("sin_copias"))),
    j.presente || j.copias ? zona : null, viejas, h("p.dicho", {}, t(j.presente ? "g_" + g.estado : "g_no_esta"), " ", j.copias || j.extra.viejas?.length ? t("toca_una") : ""),
    h(".acciones", {}, j.extra.puesta ? boton(t("deshacer"), () => abrirDeshacer(j), "", { disabled: !!D.tarea || !!D.jugando }) : null, g.estado === "no_se" ? null : boton(t("copiar"), hacer("copiar", { id: j.id }), "", { disabled: !!D.tarea || !!D.jugando }),
      j.copias ? boton(t("versiones"), hacer("abrir", { id: j.id, que: "copias" }), "suave") : null,
      g.estado === "no_se" ? boton(t("elegir_lugar"), hacer("lugar", { id: j.id })) : null,
      g.lugares.length ? boton(t("ver_partida"), hacer("abrir", { id: j.id, que: "partida" }), "suave") : null,
      j.lugares.length ? boton(t("usar_automatico"), hacer("lugar", { id: j.id, quitar: true }), "suave") : null));
}

/** Pregunta antes de tocar algo: dice qué va a pasar y recién ahí lo hace. */
function confirmar(titulo, parrafos, hecho, ruta, datos) {
  const d = $("#editar");
  d.replaceChildren(h("form", { onsubmit: (e) => { e.preventDefault(); hacer(ruta, datos, () => d.close())(); } }, h("h2", {}, titulo), parrafos,
    h("footer", {}, h("span.aire"), boton(t("cancelar"), () => d.close(), "suave"), h("button.principal", { type: "submit" }, hecho))));
  d.showModal();
}
async function abrirPoner(j, c) {
  try {
    const { lugares } = await pedir(`destino?id=${encodeURIComponent(j.id)}&cual=${c.cual}`);
    confirmar(t("poner_titulo"), [h("p", {}, t("poner_cual", { juego: j.nombre, cuando: c.cual[0] === "v" ? dia(c.cuando) : fecha(c.cuando), peso: peso(c.bytes) })), c.nota ? h("p", {}, c.nota) : null,
      h(".campo", {}, h("span.dato", {}, t("poner_va")), lugares.map((l) => h("span.ruta", {}, l.ruta))),
      lugares.some((l) => l.cambio) ? h("p", {}, t("poner_cambio")) : null, h("p", {}, t(lugares.some((l) => l.existe) ? "poner_hay" : "poner_no_hay"))].filter(Boolean), t("poner_esta"), "poner", { id: j.id, cual: c.cual });
  } catch (e) {
    if (!e.error) throw e;
    decir([t("x_" + e.error, e), c.nota].filter(Boolean).join(" "), true);
  }
}
/** Borrar un juego: muestra qué se va y si la partida está a salvo. Sin copia hay que marcar que se entendió. */
async function abrirBorrar(j) {
  try {
    const b = await pedir("borrado?id=" + encodeURIComponent(j.id)), titulo = t("borrar_titulo", { juego: j.nombre });
    const que = h(".campo", {}, h("span.dato", {}, t("borrar_que", { peso: peso(b.bytes) })), b.rutas.map((r) => h("span.ruta", {}, r)));
    if (b.papelera === "no_entra") return confirmar(titulo, [que, h("p", {}, t("borrar_grande"))], t("carpeta"), "abrir", { id: j.id, que: "juego" });
    const salvo = b.partida === "bien";
    confirmar(titulo, [que, h("p", {}, t(salvo ? "borrar_salvo" : "borrar_" + b.partida)), b.papelera === "justo" ? h("p", {}, t("borrar_justo")) : null, h("p", {}, t("borrar_queda")),
      salvo ? null : h("label.marcar", {}, h("input", { type: "checkbox", required: true }), h("span", {}, t("borrar_igual")))].filter(Boolean), t("a_papelera"), "borrar", { id: j.id, sin_copia: salvo ? null : b.partida });
  } catch (e) {
    if (!e.error) throw e;
    decir(t("x_" + e.error, e), true);
  }
}
const abrirDeshacer = (j) => confirmar(t("deshacer"), [h("p", {}, t("deshacer_txt", { juego: j.nombre, cuando: fecha(j.extra.puesta.cuando) }))], t("deshacer"), "deshacer", { id: j.id });

// ---- editar

function abrirEditor(j) {
  const d = $("#editar");
  let steam = j.steam;
  const nombre = h("input", { value: j.nombre, required: true, maxlength: 120 }), horas = h("input", { type: "number", min: 0, step: "0.1", value: Math.round(j.previas / 360) / 10 });
  const actual = h("span.dato", {}, steam ? t("e_actual", { n: steam }) : t("e_sin_ficha")), consulta = h("input", { type: "search", value: j.nombre, "aria-label": t("e_ficha") }), resultados = h("ul.resultados");
  const buscar = async () => {
    try {
      const lista = await pedir("steam?q=" + encodeURIComponent(consulta.value));
      resultados.replaceChildren(...(lista.length ? lista.map((r) => h("li", {}, h("span", {}, r.nombre), boton(r.steam === steam ? t("elegida") : t("usar"), (e) => {
        steam = r.steam; nombre.value = r.nombre; actual.textContent = t("e_actual", { n: steam });
        for (const b of resultados.querySelectorAll("button")) b.textContent = b === e.target ? t("elegida") : t("usar");
      }, "suave")))
        : [h("li", {}, t("e_nada"))]));
    } catch (e) { decir(t("x_" + e.error, e), true); }
  };
  // géneros: los de siempre más los que la persona ya haya inventado para otros juegos
  let tocados = false;
  const puestos = new Set(j.generos || []), sueltos = h(".generos"), otro = h("input", { maxlength: 30, placeholder: t("g_otro"), "aria-label": t("g_otro") });
  const pintarGeneros = () => sueltos.replaceChildren(...[...new Set([...GENEROS, ...generosUsados().map(([g]) => g), ...puestos])].map((g) => boton(nombreGenero(g), (e) => {
    if (!puestos.delete(g)) puestos.add(g);
    tocados = true;
    e.target.setAttribute("aria-pressed", String(puestos.has(g)));
  }, "", { "aria-pressed": String(puestos.has(g)) })));
  const sumar = () => {
    const nuevo = otro.value.trim().replace(/\s+/g, " ");
    if (!nuevo) return;
    puestos.add([...GENEROS, ...generosUsados().map(([g]) => g), ...puestos].find((g) => buscable(nombreGenero(g)) === buscable(nuevo)) || nuevo);
    [tocados, otro.value] = [true, ""];
    pintarGeneros();
  };
  otro.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); sumar(); } });
  pintarGeneros();
  const guardar = (e) => {
    e.preventDefault();
    sumar();
    hacer("juego", { id: j.id, nombre: nombre.value.trim(), steam, ...(tocados ? { generos: [...puestos] } : {}), previas: Math.round((parseFloat(horas.value) || 0) * 3600) }, () => { d.close(); decir(t("m_guardado")); })();
  };
  const campo = (texto, ...que) => h(".campo", {}, h("label", {}, texto, que[0]), que.slice(1));
  d.replaceChildren(h("form", { onsubmit: guardar }, h("h2", {}, t("e_titulo")), campo(t("e_nombre"), nombre), campo(t("e_horas"), horas),
    h(".campo", {}, h("span", {}, t("e_ficha"), " ", actual), h("small", {}, t("e_ficha_txt")),
      h("span.con-boton", {}, consulta, boton(t("e_buscar"), buscar)), resultados),
    h(".campo", {}, h("span", {}, t("g_titulo")), h("small", {}, t(j.steam ? "g_txt" : "g_txt_sin")), sueltos,
      h("span.con-boton", {}, otro, boton(t("g_agregar"), sumar), j.steam && j.extra.generos_a_mano ? boton(t("g_de_steam"), hacer("juego", { id: j.id, generos: null }, () => d.close()), "suave") : null)),
    h(".campo", {}, h("span", {}, t("e_programa")), h("span.con-boton", {}, h("span.ruta", {}, j.programa || "—"), boton(t("cambiar"), hacer("programa", { id: j.id }, () => d.close())))),
    h(".campo", {}, h("span", {}, t("e_imagenes")), h("span.botones", {}, ["fondo", "portada", "logo"].map((tipo) => boton(t("e_" + tipo), hacer("imagen", { id: j.id, tipo }), "suave")))),
    h("footer", {}, boton(t("e_ocultar"), hacer("juego", { id: j.id, oculto: 1 }, () => { d.close(); ir("biblioteca"); }), "suave"), h("span.aire"), boton(t("cancelar"), () => d.close(), "suave"),
      h("button.principal", { type: "submit" }, t("guardar")))));
  consulta.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); buscar(); } });
  d.showModal();
}

// ---- bienvenida

const contacto = () => h(".botones", {}, boton(t("github"), hacer("contacto", { que: "github" })), boton(t("reportar"), hacer("contacto", { que: "reporte" })));

/** El acceso directo con el logo: un .pyw muestra siempre el ícono de Python. */
const recomendado = () => h("span.recomendado", {}, t("recomendado"));
const botonAcceso = (...mas) => boton([t("acceso"), ...mas], hacer("acceso", {}, ({ puestos }) => decir(t(puestos.length > 1 ? "m_acceso" : "m_acceso_" + puestos[0]))));

/** Aparece sola la primera vez que se abre el programa. Después se puede volver a ver desde Ajustes. */
let otraVez = false;
function cerrarBienvenida() {
  if (D.ajustes.bienvenida) return hacer("bienvenida")();
  otraVez = false;
  pintarBienvenida();
}
/** Lo que viene activado se elige acá, antes de empezar. */
const casilla = (clave, texto) => h("label.marcar", {}, marca(clave), h("span", {}, texto));

function pintarBienvenida() {
  const d = $("#bienvenida"), foco = d.contains(document.activeElement) && document.activeElement.name;
  if (!D.ajustes.bienvenida && !otraVez) return d.open && d.close();
  const [tono, fuerza, colores] = TEMAS.medianoche;
  d.style.cssText = `--h: ${tono}; --c: ${fuerza}`;
  d.replaceChildren(manchas(pintura(colores), document.documentElement.dataset.tema === "claro"), h(".recibo", {},
    h(".saludo", {}, h("h1", {}, t("bv_titulo")), h("p.grande", {}, t("bv_gracias")), h("p.grande", {}, t("bv_para")),
      h("section", {}, h("h2", {}, t("bv_privado")), h("p", {}, t("bv_privado_txt"))),
      h("section", {}, h("h2", {}, t("bv_inicio")), casilla("inicio", t("bv_inicio_txt")), casilla("afuera", t("bv_afuera_txt")), h("p", {}, t("bv_cambiar"))),
      h(".botones", {}, h("button.principal", { type: "button", autofocus: true, onclick: cerrarBienvenida }, t(D.ajustes.bienvenida ? "bv_empezar" : "volver")), botonAcceso(recomendado())), h(".botones", {}, ...contacto().childNodes)),
    h(".lado", {}, opciones("idioma", [["en", "English"], ["es", "Español"]]), h(".tarjeta", {}, h("ul", {}, [["biblioteca", "juntos"], ["reloj", "horas"], ["partidas", "partidas"], ["vitrina", "temas"]].map(([dibujo, que]) =>
      h("li", {}, icono(dibujo), h("div", {}, h("h2", {}, t("bv_" + que)), h("p", {}, t(`bv_${que}_txt`))))))))));
  if (!d.open) d.showModal();
  else if (foco) d.querySelector(`[name="${foco}"]:is([type="checkbox"], :checked)`)?.focus();
}
$("#bienvenida").addEventListener("cancel", (e) => { e.preventDefault(); cerrarBienvenida(); });

// ---- marcha

function ir(que, id = null) {
  vista = { que, id };
  verColores = null;
  if (id) elegido = id;
  if (id && D.juegos.find((j) => j.id === id)?.nuevo) pedir("juego", { id, nuevo: 0 }).catch(() => {});
  marcarEstante();
  pintarPantalla();
  $("#pantalla").scrollTop = 0;
  $("#pantalla").focus({ preventScroll: true });
  if (que in E) cargarEstadisticas();
}

function pintarPantalla() {
  document.documentElement.dataset.que = vista.que;
  const corrida = $(".tira")?.scrollLeft;
  $("#pantalla").replaceChildren(PANTALLAS[vista.que]());
  if (corrida != null && $(".tira")) $(".tira").scrollTo({ left: corrida, behavior: "instant" }); else acomodar("instant");
  if ($("#pista")) $("#pista").hidden = true;
  ambientar((vista.que === "resumen" && deJuego(E.resumen?.juegos[0]?.id)) || actual());
}

/** Rehace todo sin sacar a nadie de la búsqueda mientras escribe. */
function pintarTodo() {
  const activo = document.activeElement, foco = activo?.id === "filtro", enGenero = activo?.id === "genero", ajuste = activo?.closest(".ajuste, .secciones") && activo.name;
  pintarEstante();
  if (vista.que === "biblioteca" || !(foco || enGenero)) pintarPantalla();
  if (enGenero) $("#genero")?.focus();
  if (foco && $("#filtro")) { $("#filtro").focus(); $("#filtro").setSelectionRange(filtro.length, filtro.length); }
  if (ajuste) $(`:is(.ajuste, .secciones) [name="${ajuste}"]${activo.type === "radio" ? ":checked" : ""}`)?.focus({ preventScroll: true });
}

/** Las portadas que se ven llevan un nombre: así el navegador sabe cuál es cuál antes y después del cambio. */
function nombrarTapas() {
  const lugar = new Map(D.juegos.map((j, n) => [j.id, n])), vistas = [...document.querySelectorAll("#pantalla [data-id] .portada")].filter((p) => {
    const r = p.getBoundingClientRect();
    return r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth;
  });
  for (const p of vistas) p.style.viewTransitionName = "tapa-" + lugar.get(p.closest("[data-id]").dataset.id);
  return vistas;
}

/** Cambia de vista sin saltos: la barra se achica o se estira y cada portada viaja a su lugar nuevo. */
let cambioDeVista = null;
function pintarConCambio() {
  const raiz = document.documentElement;
  if (!document.startViewTransition || document.hidden || matchMedia("(prefers-reduced-motion: reduce)").matches) return pintarYa();
  raiz.dataset.cambio = "";
  nombrarTapas();
  const este = cambioDeVista = document.startViewTransition(async () => {
    pintarYa();
    const listas = Promise.all(nombrarTapas().map((p) => p.querySelector("img")?.decode().catch(() => {})));
    await Promise.race([listas, new Promise((r) => setTimeout(r, 120))]);  // que ninguna portada llegue en blanco
  });
  este.ready.catch(() => {});  // se interrumpe si se cambia otra vez enseguida
  este.finished.finally(() => {
    if (este !== cambioDeVista) return;
    delete raiz.dataset.cambio;
    for (const p of document.querySelectorAll('[style*="view-transition-name"]')) p.style.viewTransitionName = "";
  });
}

function pintar() {
  const antes = document.documentElement.dataset.vista;
  if (antes && antes !== D.ajustes.vista) pintarConCambio(); else pintarYa();
}

function pintarYa() {
  const raiz = document.documentElement;
  raiz.lang = D.ajustes.idioma;
  raiz.dataset.vista = D.ajustes.vista;
  raiz.dataset.tema = D.ajustes.tema === "sistema" ? (matchMedia("(prefers-color-scheme: dark)").matches ? "oscuro" : "claro") : D.ajustes.tema;
  const arriba = $("#pantalla").scrollTop;
  pintarTodo();
  $("#pantalla").scrollTop = arriba;
  pintarBienvenida();
}

async function actualizar() {
  const nuevo = await pedir("todo"), firma = JSON.stringify([nuevo.juegos, nuevo.ajustes, !!nuevo.tarea, nuevo.jugando?.estado]);
  D = nuevo;
  if (firma !== antes) { antes = firma; pintar(); } else pintarPie();
}

function contar(a) {
  if (a.clase === "busqueda") return decir(a.nuevos > 1 ? t("m_busqueda", { n: a.nuevos }) : t("m_busqueda_" + a.nuevos));
  if (["sin_arranque", "arranque_frenado", "sin_red", "no_actualizo"].includes(a.clase)) return decir(t("m_" + a.clase), true);
  if (["puesta", "deshecha", "borrado", "limpio", "segunda_lista", "version_lista", "actualizado"].includes(a.clase)) return decir(t("m_" + a.clase, a));
  if (a.clase === "sesion" && vista.que in E) cargarEstadisticas();
  if (a.clase === "sesion") return decir(t("m_sesion", { juego: a.juego, tiempo: tiempo(a.abierto), como: t("m_" + a.como) }), !["nueva", "igual"].includes(a.como));
  if (a.clase === "no_abrio") return decir(t("m_no_abrio", a), true);
  if (a.clase === "copia_uno") return decir(`${a.juego}: ${t("m_" + a.como)}`, !["nueva", "igual"].includes(a.como));
  if (a.clase === "copia_todas") {
    const { nueva = 0, igual = 0, no_se = 0, ...mal } = a.cuenta, n = Object.values(mal).reduce((x, y) => x + y, 0);
    return decir([t("m_todas", { nuevas: nueva, iguales: igual }), no_se && t("m_todas_no_se", { n: no_se }), n && t("m_todas_falta", { n })].filter(Boolean).join(" "), n > 0);
  }
  decir(t("x_" + a.clase, a), true);
}

async function latir() {
  let espera = 1500;
  try {
    const e = await pedir("estado?desde=" + ultimoAviso), habia = !!D.tarea, cambio = habia !== !!e.tarea || D.jugando?.estado !== e.jugando?.estado || D.juegos.some((j) => j.guardado.estado === "mirando");
    D = { ...D, tarea: e.tarea, jugando: e.jugando };
    for (const a of e.avisos) { ultimoAviso = a.n; contar(a); }
    if (cambio || e.avisos.length || (e.tarea?.que === "imagenes")) await actualizar(); else pintarPie();
  } catch (e) {
    if (!e.error) throw e;
    if (!$(".cortado")) document.body.append(h(".cortado", {}, t("x_" + e.error, e)));
    espera = 4000;
  }
  setTimeout(latir, espera);
}

matchMedia("(prefers-color-scheme: dark)").addEventListener("change", pintar);
actualizar().then(() => { ultimoAviso = D.visto; return latir(); }, (e) => decir(t("x_" + (e.error || "inesperado"), e), true));
