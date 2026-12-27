"use strict";
// Estadísticas y resúmenes. Las cuentas las hace memcard/estadisticas.py: acá solo se dibujan.

/** Lo elegido en cada pantalla y lo último que respondió el programa. */
const E = { estadisticas: null, resumen: null, por: "dia", cuando: "", largo: "anio", cuandoResumen: "", tabla: false, todos: false, pedido: null };
const NIVELES = 4;

/** Trae los datos y repinta. Mientras tanto queda lo anterior, más tenue, para que nada salte. */
async function cargarEstadisticas(cambio = {}) {
  Object.assign(E, cambio);
  const que = vista.que, foco = document.activeElement?.dataset?.foco, pedido = (E.pedido = {}), arriba = $("#pantalla").scrollTop;
  $("#pantalla").firstElementChild?.classList.add("cargando");
  try {
    const r = await pedir(que === "resumen" ? `resumen?largo=${E.largo}${E.cuandoResumen && `&cuando=${E.cuandoResumen}`}` : `estadisticas?por=${E.por}${E.cuando && `&cuando=${E.cuando}`}`);
    if (E.pedido !== pedido || vista.que !== que) return;
    E[que] = r;
  } catch (e) {
    if (!e.error) throw e;
    decir(t("x_" + e.error, e), true);
  }
  pintarPantalla();
  $("#pantalla").scrollTop = arriba;
  if (foco) ($(`[data-foco="${foco}"]:not(:disabled)`) || $("[data-foco]:checked"))?.focus({ preventScroll: true });
}

// ---- nombres

const local = (clave) => { const [a, m = 1, d = 1] = clave.split("-").map(Number); return new Date(a, m - 1, d); };
const enLetras = (d, como) => d.toLocaleDateString(regional(), como);
const mayuscula = (s) => s[0].toUpperCase() + s.slice(1);
const nombreDe = { dia: (c) => mayuscula(enLetras(local(c), { weekday: "long", day: "numeric", month: "long", year: "numeric" })), mes: (c) => mayuscula(enLetras(local(c), { month: "long", year: "numeric" })), anio: (c) => c };
const diaDeSemana = (n, largo = "long") => enLetras(new Date(2024, 0, 1 + n), { weekday: largo });  // el 1/1/2024 fue lunes
const franja = (n) => t("franja", { a: n, b: (n + 1) % 24 });
function nombrePeriodo(r) {
  if (r.por === "semana") return new Intl.DateTimeFormat(regional(), { day: "numeric", month: "long", year: "numeric" }).formatRange(local(r.desde), local(r.hasta));
  return r.por === "anio" ? t("s_siempre") : nombreDe[r.por === "dia" ? "mes" : "anio"](r.clave);
}
const veces = (n) => (n === 1 ? t("vez") : t("n_veces", { n }));
const deJuego = (id) => D.juegos.find((j) => j.id === id);

// ---- la etiqueta que aparece al pasar por una marca

function pista(marca, valor, ...renglones) {
  const mostrar = () => {
    const p = $("#pista") || document.body.appendChild(h("div", { id: "pista", "aria-hidden": "true" })), m = marca.getBoundingClientRect(), b = (marca.querySelector("i") || marca).getBoundingClientRect();
    p.replaceChildren(h("strong", {}, valor), ...renglones.filter(Boolean).map((r) => h("span", {}, r)));
    p.hidden = false;
    const ancho = p.offsetWidth, alto = p.offsetHeight, y = Math.min(b.top, m.bottom) - alto - 8;
    p.style.left = Math.max(8, Math.min(innerWidth - ancho - 8, m.left + m.width / 2 - ancho / 2)) + "px";
    p.style.top = (y < 8 ? b.bottom + 8 : y) + "px";
  };
  const sacar = () => $("#pista") && ($("#pista").hidden = true);
  for (const [cuando, que] of [["pointerenter", mostrar], ["focus", mostrar], ["pointerleave", sacar], ["blur", sacar], ["click", sacar]]) marca.addEventListener(cuando, que);
  marca.setAttribute("aria-label", [valor, ...renglones.filter(Boolean)].join(", "));
  return marca;
}

/** Con el teclado se entra una vez al gráfico y se recorre con las flechas. */
function recorrible(caja, marcas) {
  marcas.forEach((m, n) => { m.tabIndex = n ? -1 : 0; });
  caja.addEventListener("keydown", (e) => {
    const paso = { ArrowRight: 1, ArrowLeft: -1 }[e.key], n = marcas.indexOf(document.activeElement), m = paso && marcas[n + paso];
    if (!m) return;
    e.preventDefault();
    marcas[n].tabIndex = -1;
    m.tabIndex = 0;
    m.focus();
  });
  return caja;
}

// ---- dibujos

/** Cada cuánto va una línea, para que haya cuatro como mucho y con números redondos. */
function escala(mayor) {
  const paso = [5, 10, 15, 30, 60, 120, 300, 600, 1200, 3000, 6000, 12000, 30000, 60000].map((m) => m * 60).find((p) => mayor / p <= 4) || mayor;
  return { paso, tope: Math.max(Math.ceil(mayor / paso), 1) * paso };
}

/** Columnas de tiempo. Cada dato: {s, corto, valor?, renglones, alTocar}. Solo la más alta lleva su número. */
function columnas(titulo, datos, alto = 200) {
  const mayor = Math.max(...datos.map((d) => d.s)), { paso, tope } = escala(mayor), cual = datos.findIndex((d) => d.s === mayor);
  const lado = (n) => (n < datos.length * .08 ? "izq" : n >= datos.length * .92 ? "der" : "");
  const marcas = datos.map((d, n) => pista(h(d.alTocar ? "button.columna" : "div.columna", d.alTocar ? { type: "button", onclick: d.alTocar } : { role: "img" },
    h("i", { style: `height: ${(d.s / tope) * 100}%` }, n === cual && mayor ? h("b", { class: lado(n) }, tiempo(d.s)) : null)), tiempo(d.s), ...d.renglones));
  return h("figure.grafico", { "aria-label": titulo, role: "group", style: `--alto-grafico: ${alto}px; --cuantas: ${datos.length}` },
    h(".rejilla", { "aria-hidden": "true" }, Array.from({ length: tope / paso + 1 }, (_, n) => h("span", { style: `bottom: ${((n * paso) / tope) * 100}%` }, n ? tiempo(n * paso) : "0"))),
    recorrible(h(".columnas", {}, marcas), marcas), h(".pie-columnas", { "aria-hidden": "true" }, datos.map((d) => h("span", {}, d.corto))));
}

const tablaDe = (cabeza, datos, conVeces) => h("table.numeros", {}, h("thead", {}, h("tr", {}, [cabeza, t("tiempo"), conVeces && t("veces")].filter(Boolean).map((c) => h("th", { scope: "col" }, c)))),
  h("tbody", {}, datos.filter((d) => d.s || d.veces).map((d) => h("tr", {}, h("td", {}, d.nombre), h("td", {}, tiempo(d.s)), conVeces ? h("td", {}, d.veces) : null))));

/** Los datos del gráfico principal: tocar un año abre sus meses y tocar un mes abre sus días. */
function datosDe(r, tocables = true) {
  const tipo = r.por === "semana" ? "dia" : r.por, sigue = { mes: "dia", anio: "mes" }[tipo];
  return r.columnas.map((c) => ({ ...c, nombre: nombreDe[tipo](c.clave),
    corto: r.por === "semana" ? enLetras(local(c.clave), { weekday: "short", day: "numeric" }) : tipo === "dia" ? (+c.clave.slice(8) % 5 === 0 || c.clave.endsWith("-01") ? String(+c.clave.slice(8)) : "") : tipo === "mes" ? enLetras(local(c.clave), { month: "short" }) : c.clave,
    renglones: [nombreDe[tipo](c.clave), c.veces ? veces(c.veces) : null, ...c.juegos.map((j) => deJuego(j.id) && `${deJuego(j.id).nombre}: ${tiempo(j.s)}`)],
    alTocar: tocables && sigue && c.s ? () => cargarEstadisticas({ por: sigue, cuando: c.clave }) : null }));
}
const porHora = (r) => r.horas.map((s, n) => ({ s, nombre: mayuscula(franja(n)), corto: n % 6 ? "" : `${n} h`, renglones: [mayuscula(franja(n))] }));
const porSemana = (r) => r.semana.map((s, n) => ({ s, nombre: mayuscula(diaDeSemana(n)), corto: diaDeSemana(n, "short"), renglones: [mayuscula(diaDeSemana(n))] }));
const mayorDe = (lista) => lista.indexOf(Math.max(...lista));

// ---- controles

/** Una fila con el tipo de período y las flechas para ir y volver. Vale para todo lo que hay debajo. */
function elegirPeriodo(r, clave, valores, alElegir, alMover, ...mas) {
  const flecha = (hacia, a) => h("button.flecha", { type: "button", class: `flecha ${hacia}`, "data-foco": hacia, disabled: !a, title: t("s_" + hacia), "aria-label": t("s_" + hacia), onclick: () => alMover(a) }, icono("volver"));
  return h(".periodo", {}, h(".opciones", { role: "radiogroup", "aria-label": t("s_periodo") }, valores.map((v) => h("label", {}, h("input", { type: "radio", name: clave, value: v, "data-foco": v, checked: E[clave] === v, onchange: () => alElegir(v) }), h("span", {}, t(`s_${clave}_${v}`))))),
    r.por === "anio" ? null : h(".mover", {}, flecha("antes", r.antes), h("strong", { "aria-live": "polite" }, nombrePeriodo(r)), flecha("despues", r.despues)), h("span.aire"), mas);
}
const cifra = (nombre, valor, detalle) => h("div", {}, h("dt", {}, nombre), h("dd", {}, valor, detalle ? h("small", {}, detalle) : null));

/** Los juegos del período, del más jugado al menos jugado. */
function ranking(juegos) {
  const mayor = juegos[0]?.s || 1;
  return h("ol.ranking", {}, juegos.map((x) => {
    const j = deJuego(x.id);
    return j && h("li", {}, boton([portada(j), h("span.nombre", {}, j.nombre), h("span.barra-juego", {}, h("i", { style: `width: ${(x.s / mayor) * 100}%` })), h("span.cuanto", {}, tiempo(x.s)), h("span.dato", {}, veces(x.veces))], () => ir("juego", j.id), ""));
  }));
}

function sinSesiones(previas) {
  return h(".vacio", {}, h(".tarjeta-grande", {}, bloques(0, t("s_vacio"))), h("h1", {}, t("s_vacio")), h("p", {}, t("s_vacio_txt")), previas ? h("p", {}, t("s_previas", { tiempo: tiempo(previas) })) : null,
    boton(t("s_ir"), () => ir("biblioteca"), "principal"));
}

// ---- pantalla de estadísticas

function pantallaEstadisticas() {
  const r = E.estadisticas;
  if (!r) return h(".pagina");
  if (!r.hay) return sinSesiones(r.previas);
  const datos = datosDe(r), larga = r.larga && deJuego(r.larga.juego), juegos = E.todos ? r.juegos : r.juegos.slice(0, 8);
  const mes = Date.now() / 1000 - 30 * 86400, quietos = D.juegos.filter((j) => j.presente && j.ultima && j.ultima < mes).sort((a, b) => a.ultima - b.ultima).slice(0, 6);
  const tipo = { dia: "s_dia", mes: "s_mes", anio: "s_anio" }[r.por];
  const horario = (titulo, frase, filas, alto) => h("section", {}, h("h2", {}, titulo), h("p.dato", {}, frase), E.tabla ? tablaDe(titulo, filas) : columnas(titulo, filas, alto));
  return h(".pagina.estadisticas", {},
    h("header.barra", {}, h("h1", {}, t("estadisticas")), h("span.aire"), boton(t("s_resumen"), () => ir("resumen"), "principal")),
    elegirPeriodo(r, "por", ["dia", "mes", "anio"], (por) => cargarEstadisticas({ por, cuando: "", todos: false }), (cuando) => cargarEstadisticas({ cuando, todos: false }),
      r.total ? boton(t(E.tabla ? "s_grafico" : "s_tabla"), () => { E.tabla = !E.tabla; pintarPantalla(); $('[data-foco="tabla"]').focus(); }, "suave", { "data-foco": "tabla" }) : null),
    !r.total ? h("p.nada", {}, t("s_nada")) : [
      h("dl.cifras", {}, cifra(t("s_total"), tiempo(r.total)), cifra(t("s_veces"), r.veces), cifra(t("s_dias"), r.dias), cifra(t("s_promedio"), tiempo(r.promedio)),
        larga ? cifra(t("s_larga"), tiempo(r.larga.s), larga.nombre) : null, r.racha ? cifra(t("s_racha"), r.racha === 1 ? t("s_un_dia") : t("s_n_dias", { n: r.racha })) : null),
      E.tabla ? h("section.lamina", {}, tablaDe(t(tipo), datos, true)) : datos.length > 1 ? h("section.lamina", {}, h("h2", {}, t(tipo + "_titulo")), columnas(t(tipo + "_titulo"), datos, 220)) : null,
      h(".dos", {}, h("section", {}, h("h2", {}, t("s_juegos")), ranking(juegos), r.juegos.length > juegos.length ? boton(t("s_todos", { n: r.juegos.length }), () => { E.todos = true; pintarPantalla(); }, "suave") : null),
        h(".apilado", {}, horario(t("s_horario"), t("s_horario_txt", { franja: franja(mayorDe(r.horas)) }), porHora(r), 110),
          horario(t("s_semana"), t("s_semana_txt", { dia: diaDeSemana(mayorDe(r.semana)) }), porSemana(r), 110)))],
    r.por === "anio" && r.previas ? h("p.nota", {}, t("s_previas", { tiempo: tiempo(r.previas) })) : null,
    quietos.length ? h("section.quietos", {}, h("h2", {}, t("s_quietos")), h("ul", {}, quietos.map((j) => h("li", {}, boton([portada(j), h("span", {}, h("span.nombre", {}, j.nombre), h("span.dato", {}, dia(j.ultima)))], () => ir("juego", j.id)))))) : null);
}

// ---- resúmenes

/** El calendario del período como los bloques de una tarjeta de memoria: cuanto más se jugó, más lleno. */
function calendario(r) {
  const mayor = Math.max(...Object.values(r.calendario)), hoy = new Date(), fin = local(r.hasta), dias = [];
  for (let d = local(r.desde); d <= fin; d = new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1)) dias.push(d);
  const clave = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`, corrido = (dias[0].getDay() + 6) % 7;
  const marcas = dias.map((d, n) => {
    const s = r.calendario[clave(d)] || 0, nivel = s ? Math.max(1, Math.ceil((s / mayor) * NIVELES)) : 0;
    const adentro = r.largo === "anio" ? null : [h("span", {}, r.largo === "semana" ? mayuscula(enLetras(d, { weekday: "long" })) : d.getDate()), s ? h("b", {}, tiempo(s)) : null];
    return pista(h("div", { role: "img", class: `bloque n${nivel}${d > hoy ? " futuro" : ""}`, style: n ? null : r.largo === "anio" ? `grid-row: ${corrido + 1}` : `grid-column: ${corrido + 1}` }, adentro), s ? tiempo(s) : t("s_sin_juego"), nombreDe.dia(clave(d)));
  });
  const meses = r.largo === "anio" ? h(".meses", { "aria-hidden": "true" }, Array.from({ length: 12 }, (_, m) => h("span", { style: `grid-column: ${Math.floor((dias.findIndex((d) => d.getMonth() === m) + corrido) / 7) + 1}` }, enLetras(new Date(2024, m, 1), { month: "short" })))) : null;
  const nombres = r.largo === "mes" ? h(".nombres", { "aria-hidden": "true" }, Array.from({ length: 7 }, (_, n) => h("span", {}, diaDeSemana(n, "short")))) : null;
  return h("section.lamina", {}, h("h2", {}, t("s_calendario")), h(".calendario", { class: `calendario de-${r.largo}`, style: `--semanas: ${Math.ceil((dias.length + corrido) / 7)}` }, meses, nombres, recorrible(h(".bloques-dias", { role: "group", "aria-label": t("s_calendario") }, marcas), marcas)),
    h(".leyenda", { "aria-hidden": "true" }, t("s_menos"), Array.from({ length: NIVELES + 1 }, (_, n) => h("i", { class: "bloque n" + n })), t("s_mas")));
}

function pantallaResumen() {
  const r = E.resumen;
  if (!r) return h(".pagina");
  if (!r.hay) return sinSesiones(0);
  const primero = deJuego(r.juegos[0]?.id), fondo = primero && arte(primero, "fondo"), titulo = t("s_resumen_de", { periodo: r.por === "semana" ? nombrePeriodo(r) : nombrePeriodo(r).toLowerCase() });
  const total = { semana: 7, mes: r.columnas.length, anio: (local(`${+r.clave + 1}`) - local(r.clave)) / 864e5 }[r.largo], mes = r.largo === "anio" && r.total ? r.columnas.reduce((a, b) => (b.s > a.s ? b : a)) : null;
  const n = (x) => (x === 1 ? t("s_un_dia") : t("s_n_dias", { n: x }));
  return h("article.resumen-periodo", {},
    h(".heroe", { class: "heroe" + (fondo ? "" : " sin-fondo") }, boton([icono("volver"), t("estadisticas")], () => ir("estadisticas"), "volver"), fondo ? h("img.fondo", { src: fondo, alt: "" }) : null, h("h1", {}, titulo)),
    h(".pagina.estadisticas", {},
      elegirPeriodo(r, "largo", ["semana", "mes", "anio"], (largo) => cargarEstadisticas({ largo, cuandoResumen: "" }), (cuandoResumen) => cargarEstadisticas({ cuandoResumen })),
      !r.total ? h("p.nada", {}, t("s_nada")) : [
        h("dl.cifras", {}, cifra(t("s_total"), tiempo(r.total), r.antes ? t("s_anterior_" + r.largo, { tiempo: tiempo(r.anterior) }) : null), cifra(t("s_veces"), r.veces),
          cifra(t("s_distintos"), r.juegos.length, r.estrenados ? t(r.estrenados === 1 ? "s_estrenado" : "s_estrenados", { n: r.estrenados }) : null), cifra(t("s_dias"), t("s_de", { n: r.dias, total }))),
        calendario(r),
        h("section", {}, h("h2", {}, t("s_mas_jugados")), h("ol.podio", {}, r.juegos.slice(0, 6).map((x) => deJuego(x.id)).filter(Boolean).map((j, k) => h("li", {}, boton([portada(j), h("strong", {}, j.nombre), h("span.dato", {}, `${tiempo(r.juegos.find((x) => x.id === j.id).s)}, ${veces(r.juegos.find((x) => x.id === j.id).veces)}`)], () => ir("juego", j.id)))))),
        h("section", {}, h("h2", {}, t("s_destacados")), h("dl.destacados", {},
          r.larga && deJuego(r.larga.juego) ? cifra(t("s_larga"), tiempo(r.larga.s), `${deJuego(r.larga.juego).nombre}, ${enLetras(new Date(r.larga.cuando * 1000), { day: "numeric", month: "long" })}`) : null,
          cifra(t("s_mejor_dia"), mayuscula(enLetras(local(r.mejor_dia.dia), { weekday: "long", day: "numeric", month: "long" })), tiempo(r.mejor_dia.s)),
          mes ? cifra(t("s_mejor_mes"), nombreDe.mes(mes.clave).split(" ")[0], tiempo(mes.s)) : null,
          cifra(t("s_racha_mayor"), n(r.racha_mayor)), cifra(t("s_promedio"), tiempo(r.promedio)),
          cifra(t("s_horario_mas"), mayuscula(franja(mayorDe(r.horas))), tiempo(Math.max(...r.horas))),
          r.largo === "semana" ? null : cifra(t("s_semana_mas"), mayuscula(diaDeSemana(mayorDe(r.semana))), tiempo(Math.max(...r.semana)))))]));
}

// ---- en la página de cada juego

function historia(j) {
  if (!j.veces) return null;
  const caja = h("section.historia", {}, h("h2", {}, t("s_actividad")));
  pedir("historia?id=" + encodeURIComponent(j.id)).then(({ historia: r }) => {
    if (!r) return;
    const datos = datosDe({ por: "mes", columnas: r.columnas }, false);
    caja.append(h("dl", {}, cifra(t("s_primera"), dia(r.primera)), cifra(t("s_promedio"), tiempo(r.promedio)), cifra(t("s_larga"), tiempo(r.larga.s), dia(r.larga.cuando))),
      ...(r.columnas.some((c) => c.s) ? [h("p.dato", {}, t("s_doce")), columnas(t("s_doce"), datos, 110)] : []), ...(j.previas ? [h("p.dato", {}, t("s_incluye", { tiempo: tiempo(j.previas) }))] : []));
  }).catch(() => {});
  return caja;
}
