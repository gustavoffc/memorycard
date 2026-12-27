"use strict";
// Lo que pinta la ventana: el arte del juego elegido, un tema preparado, un color propio o una imagen de la persona.
let ambiente = "";

/** Temas preparados: tono e intensidad de los botones, y las manchas del fondo (tono, intensidad, luz). */
const TEMAS = {
  grafito: [275, 0, [[275, 0, .3], [275, 0, .62], [275, 0, .2], [275, 0, .45]]],
  medianoche: [262, .13, [[262, .15, .3], [292, .17, .45], [235, .13, .25], [215, .12, .6]]],
  oceano: [215, .12, [[225, .13, .35], [195, .12, .65], [245, .13, .25], [175, .11, .5]]],
  hielo: [200, .09, [[210, .07, .6], [190, .08, .85], [235, .09, .45], [205, .06, .7]]],
  bosque: [148, .13, [[150, .11, .3], [125, .14, .6], [170, .1, .3], [100, .11, .45]]],
  retro: [122, .145, [[128, .13, .45], [115, .16, .75], [140, .1, .25], [108, .13, .55]]],
  oro: [85, .13, [[75, .11, .4], [90, .15, .8], [55, .11, .3], [80, .1, .5]]],
  lava: [35, .155, [[25, .16, .3], [50, .18, .72], [15, .19, .45], [30, .1, .15]]],
  atardecer: [48, .14, [[20, .17, .5], [60, .16, .78], [325, .16, .4], [285, .14, .3]]],
  sakura: [355, .115, [[355, .11, .6], [15, .1, .82], [330, .13, .45], [345, .08, .7]]],
  neon: [335, .155, [[295, .2, .32], [345, .24, .6], [205, .15, .65], [275, .2, .35]]],
  uva: [305, .15, [[305, .17, .35], [325, .17, .55], [280, .16, .3], [300, .1, .6]]],
};
/** Los temas animados que vienen con el programa: uno por archivo en web/temas. */
const ANIMADOS = ["torii", "luna", "ciudad", "reino"];

/** Lo que comparten las escenas para dibujar. */
const trazos = {
  azar: (semilla) => () => ((semilla = (semilla * 16807) % 2147483647) - 1) / 2147483646,  // siempre sale igual: la escena no cambia al reabrir
  lienzo: (w, h) => Object.assign(document.createElement("canvas"), { width: Math.max(1, Math.round(w)), height: Math.max(1, Math.round(h)) }),
  circulo(x, a, b, radio) { x.beginPath(); x.arc(a, b, Math.max(0, radio), 0, 7); x.fill(); },
  degradar(x, a, b, w, h, colores, donde) {
    const g = x.createLinearGradient(0, b, 0, b + h);
    colores.forEach((color, n) => g.addColorStop(donde[n], color));
    x.fillStyle = g;
    x.fillRect(a, b, w, h);
  },
  /** Una luz suave para repetir muchas veces. El color va como "255,180,90". */
  brillo(rgb, lado = 64) {
    const l = trazos.lienzo(lado, lado), x = l.getContext("2d"), m = lado / 2, g = x.createRadialGradient(m, m, 0, m, m, m);
    g.addColorStop(0, `rgba(${rgb},.8)`); g.addColorStop(.35, `rgba(${rgb},.28)`); g.addColorStop(1, `rgba(${rgb},0)`);
    x.fillStyle = g;
    x.fillRect(0, 0, lado, lado);
    return l;
  },
};

/** También se pueden sumar propios, uno por archivo en datos/temas. Cada archivo llama a sumarTema con:
 *  nombre {es, en} (solo los propios), tono(claro) → [tono, intensidad], pintar(contexto, ancho, alto, claro) y animar(lugar, claro) → {capas, arriba, cuadros, cuadro}: `arriba` va por encima del velo y cuadro(segundos) dibuja un instante. */
const ESCENAS = {}, pedidos = {};
function sumarTema(id, tema) { ESCENAS[id] = tema; }
const traerTema = (id) => (pedidos[id] ??= new Promise((bien, mal) => {
  const s = document.createElement("script");
  s.src = `${ANIMADOS.includes(id) ? "/web" : ""}/temas/${id}.js`;
  s.onload = () => (ESCENAS[id] ? bien(ESCENAS[id]) : mal(new Error(id)));
  s.onerror = mal;
  document.head.append(s);
}));
let animacion = null;  // recibe true o false: moverse o quedarse quieta

const CUADROS = { ahorro: 15, normal: 30, alta: 60 };
/** Como pidió la persona: siempre, solo con la ventana al frente, o nunca. */
function seMueve() {
  const { animar } = D.ajustes;
  if (animar === "siempre") return !document.hidden;
  return animar === "frente" && !document.hidden && document.hasFocus() && !matchMedia("(prefers-reduced-motion: reduce)").matches;
}
const acomodarAnimacion = () => animacion?.(seMueve());
for (const [quien, que] of [[window, "focus"], [window, "blur"], [document, "visibilitychange"]]) quien.addEventListener(que, acomodarAnimacion);

/** Una escena dibujada: sigue desde donde quedó y respeta los cuadros por segundo elegidos. */
function moverEscena(cuadro) {
  let anda = false, antes = 0, tiempo = 20;
  cuadro(tiempo);
  const latido = (ms) => {
    if (!anda) return;
    requestAnimationFrame(latido);
    const paso = 1000 / CUADROS[D.ajustes.cuadros];
    if (antes && ms - antes < paso - 2) return;
    if (antes) tiempo += Math.min(ms - antes, 200) / 1000;
    antes = ms;
    cuadro(tiempo);
  };
  return (si) => {
    if (si === anda) return;
    [anda, antes] = [si, 0];
    if (si) requestAnimationFrame(latido);
  };
}

/** Un GIF o WebP: quieto se ve su primer cuadro y el archivo animado ni se carga. */
function moverImagen(quieta, url) {
  let img = null;
  const mostrar = (si) => { quieta.hidden = si; if (img) img.hidden = !si; };
  return (si) => {
    if (si && !img) {
      img = Object.assign(new Image(), { className: "foto", alt: "", hidden: true, onload: () => mostrar(seMueve()), src: url });
      quieta.after(img);
    } else if (!si || img?.complete) mostrar(si);
  };
}
const temaPropio = (h) => [h, .145, [[h, .15, .35], [(h + 30) % 360, .15, .62], [(h + 325) % 360, .14, .35], [(h + 12) % 360, .11, .5]]];
const lineal = (v) => ((v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);

/** Achica la imagen a unos pocos puntos, recortada para llenar el lugar. `lado`: 0.5 deja el centro; 1, la derecha. */
function achicar(img, ancho, alto, lado = .5) {
  const c = document.createElement("canvas"), x = c.getContext("2d", { willReadFrequently: true });
  c.width = ancho;
  c.height = alto;
  const [iw, il] = [img.naturalWidth || img.displayWidth || img.width, img.naturalHeight || img.displayHeight || img.height];
  const k = Math.max(ancho / iw, alto / il), w = iw * k, l = il * k;
  x.imageSmoothingQuality = "high";
  x.drawImage(img, (ancho - w) * lado, (alto - l) / 2, w, l);
  return [c, x, x.getImageData(0, 0, ancho, alto)];
}

/** Tono e intensidad que más se ven. Un arte casi sin color da intensidad 0: botones blancos o negros. */
function tonoDe(img, ...recorte) {
  const { data } = achicar(img, ...(recorte.length ? recorte : [40, 60, 1]))[2], gajos = Array.from({ length: 24 }, () => [0, 0, 0, 0]);
  for (let i = 0; i < data.length; i += 4) {
    const [r, g, b] = [lineal(data[i]), lineal(data[i + 1]), lineal(data[i + 2])];
    const l = Math.cbrt(.4122 * r + .5363 * g + .0515 * b), m = Math.cbrt(.2119 * r + .6807 * g + .1074 * b), s = Math.cbrt(.0883 * r + .2817 * g + .63 * b);
    const luz = .2105 * l + .7936 * m - .0041 * s, A = 1.978 * l - 2.4286 * m + .4506 * s, B = .0259 * l + .7828 * m - .8087 * s, C = Math.hypot(A, B);
    if (C < .035 || luz < .2 || luz > .96) continue;
    const q = gajos[Math.floor(((Math.atan2(B, A) / Math.PI + 1) / 2) * 24) % 24], p = C ** 1.5;
    q[0] += p; q[1] += A * p; q[2] += B * p; q[3] += 1;
  }
  const junto = gajos.map((_, n) => [0, 1, 2, 3].map((k) => gajos[(n + 23) % 24][k] + gajos[n][k] + gajos[(n + 1) % 24][k]));
  const [p, A, B, puntos] = junto.reduce((a, b) => (b[0] > a[0] ? b : a));
  if (puntos < 48) return { h: 275, c: 0 };
  return { h: Math.round((Math.atan2(B, A) * 180) / Math.PI + 360) % 360, c: Math.min(.155, Math.max(.085, Math.hypot(A, B) / p)) };
}

/** Lleva la luz de cada punto a un rango fijo del tema: así el texto se lee con cualquier arte. */
function tenir(img, claro) {
  const [c, x, puntos] = achicar(img, 24, 16), { data } = puntos, [desde, hasta, color] = claro ? [206, 250, .6] : [10, 78, .85];
  for (let i = 0; i < data.length; i += 4) {
    const luz = .299 * data[i] + .587 * data[i + 1] + .114 * data[i + 2], nueva = desde + (hasta - desde) * (luz / 255);
    const punto = [0, 1, 2].map((k) => Math.max(0, nueva + (data[i + k] - luz) * color));
    const brillo = .2126 * lineal(punto[0]) + .7152 * lineal(punto[1]) + .0722 * lineal(punto[2]), k = claro ? 1 : Math.min(1, (.04 / brillo) ** .45);
    for (let n = 0; n < 3; n++) data[i + n] = punto[n] * k;
  }
  x.putImageData(puntos, 0, 0);
  return c;
}

function manchas(img, claro) {
  // El desenfoque se dibuja una sola vez y en chico: hecho con CSS, a tamaño de ventana, ocupa mucha memoria de video.
  const suave = document.createElement("canvas"), y = suave.getContext("2d");
  suave.width = 192;
  suave.height = 128;
  y.filter = "blur(9px)";
  y.imageSmoothingQuality = "high";
  y.drawImage(tenir(img, claro), -24, -16, 240, 160);
  return suave;
}

async function cargar(url) {
  const i = new Image();
  i.src = url;
  await i.decode();
  return i;
}

/** Dibuja las manchas de un tema preparado. */
function pintura(colores) {
  const c = document.createElement("canvas"), x = c.getContext("2d"), color = ([h, i, luz], fuerza = 1) => `oklch(${luz} ${i} ${h} / ${fuerza})`;
  c.width = 24;
  c.height = 16;
  x.fillStyle = color(colores[0]);
  x.fillRect(0, 0, 24, 16);
  [[21, 1, 13], [2, 15, 12], [17, 16, 9]].forEach(([a, b, radio], n) => {
    const g = x.createRadialGradient(a, b, 0, a, b, radio);
    g.addColorStop(0, color(colores[n + 1]));
    g.addColorStop(1, color(colores[n + 1], 0));
    x.fillStyle = g;
    x.fillRect(0, 0, 24, 16);
  });
  return c;
}

/** La imagen de la persona: algunos cuadros para medirla y lo que se va a mostrar. */
async function abrirFondo(url) {
  const datos = await (await fetch(url)).arrayBuffer(), punto = url.split(".").pop();
  const lector = new ImageDecoder({ data: datos, type: "image/" + (punto === "jpg" ? "jpeg" : punto) });
  await lector.tracks.ready;  // recién ahí se sabe cuántos cuadros tiene
  await lector.completed;
  const n = lector.tracks.selectedTrack.frameCount, cuantos = Math.min(n, 6), cuadros = [];
  for (let k = 0; k < cuantos; k++) {
    const { image } = await lector.decode({ frameIndex: Math.floor((k * n) / cuantos) });
    if (!k) {  // una foto enorme se achica a 1920 × 1080: lo demás solo ocuparía memoria
      const escala = Math.min(1, Math.max(1920 / image.displayWidth, 1080 / image.displayHeight));
      cuadros.push(achicar(image, Math.round(image.displayWidth * escala), Math.round(image.displayHeight * escala))[0]);
    } else cuadros.push(achicar(image, 48, 32)[0]);
    image.close();
  }
  lector.close();
  return { cuadros, capa: cuadros[0], mover: n > 1 ? moverImagen(cuadros[0], url) : null };
}

/** Cuánto hay que tapar la imagen para que el texto se lea en casi todos sus puntos. */
function cuantoVelo(cuadros, claro, velo = .3) {
  const puntos = cuadros.map((c) => achicar(c, 48, 32)[2].data), base = claro ? 238 : 14;
  for (; velo < .92; velo += .02) {
    let mal = 0;
    for (const d of puntos) {
      for (let i = 0; i < d.length; i += 4) {
        const [r, g, b] = [0, 1, 2].map((k) => lineal(d[i + k] * (1 - velo) + base * velo)), Y = .2126 * r + .7152 * g + .0722 * b;
        if (claro ? Y < .35 : Y > .082) mal++;
      }
    }
    if (mal <= puntos.length * 48 * 32 * .01) break;
  }
  return velo;
}

const esEscena = (color = D.ajustes.color) => ANIMADOS.includes(color) || D.ajustes.personales.includes(color);
/** Atrás hay algo para mirar (una imagen o una escena) y no solo manchas de color. */
const conFondo = () => esEscena() || (D.ajustes.color === "fondo" && !!D.ajustes.fondo);
const urlFondo = () => "/arte/_fondo/" + encodeURIComponent(D.ajustes.fondo);

/** Lo que pinta un juego: su arte atrás y el color que más se ve en su portada. */
async function delJuego(j) {
  const tapa = j && arte(j, "portada"), url = (j && arte(j, "fondo")) || tapa;
  if (!url) return {};
  const [fondo, portada] = await Promise.all([cargar(url), cargar(tapa || url)]);
  return { arte: fondo, ...[tonoDe(portada), tonoDe(fondo)].reduce((a, b) => (a.c ? a : b)) };
}

const preparado = () => TEMAS[D.ajustes.color] || (D.ajustes.color === "propio" ? temaPropio(D.ajustes.tono) : null);

async function ambientar(j) {
  const raiz = document.documentElement, claro = raiz.dataset.tema === "claro", tema = preparado();
  const firma = [raiz.dataset.tema, esEscena() ? [D.ajustes.color, innerWidth, innerHeight] : conFondo() ? D.ajustes.fondo : tema || (j ? [j.id, j.arte.portada, j.arte.fondo] : "")].join(" ");
  acomodarAnimacion();
  if (firma === ambiente) return;
  ambiente = firma;
  let listo = {}, capas = [], mover = null;
  try {
    if (conFondo()) {
      const personal = esEscena() && (await traerTema(D.ajustes.color)), escena = personal && personal.animar(document.querySelector("#ambiente"), claro);
      const { cuadros, capa, mover: imagen } = escena || (await abrirFondo(urlFondo()));
      mover = escena ? moverEscena(escena.cuadro) : imagen;
      const velo = document.createElement("div");
      velo.className = escena ? "velo tapa-todo" : "velo";
      if (capa) capa.className = "foto";
      raiz.style.setProperty("--velo", cuantoVelo(cuadros, claro, escena ? 0 : .3).toFixed(2));
      const [h, c] = personal ? personal.tono(claro) : [];
      [listo, capas] = [personal ? { h, c } : tonoDe(cuadros[0], 60, 40), [...(escena ? escena.capas : [capa]), velo, ...(escena?.arriba || [])]];
    } else if (tema) {
      [listo, capas] = [{ h: tema[0], c: tema[1] }, [manchas(pintura(tema[2]), claro)]];
    } else {
      listo = await delJuego(j);
      capas = listo.arte ? [manchas(listo.arte, claro)] : [];
    }
  } catch { /* sin imagen queda el color de siempre */ }
  if (firma !== ambiente) return;  // ya se eligió otra cosa
  animacion?.(false);
  animacion = mover;
  raiz.dataset.color = conFondo() && capas.length ? "fondo" : "manchas";
  for (const [nombre, valor] of [["--h", listo.h], ["--c", listo.c]]) if (valor == null) raiz.style.removeProperty(nombre); else raiz.style.setProperty(nombre, valor);
  const lugar = document.querySelector("#ambiente"), viejas = [...lugar.children];
  lugar.append(...capas);
  acomodarAnimacion();
  setTimeout(() => viejas.forEach((v) => v.remove()), capas.length ? 500 : 0);
}
let espera;
addEventListener("resize", () => { clearTimeout(espera); espera = setTimeout(() => esEscena() && ambientar(actual()), 250); });

// ---- las muestras de Ajustes

/** Pinta el cuadrito de un tema con lo mismo que pintaría la ventana. */
async function pintarMuestra(cuadro, cual) {
  const claro = document.documentElement.dataset.tema === "claro";
  let h, c, capa;
  if (cual === "fondo") {
    if (!D.ajustes.fondo) return;
    const mini = await createImageBitmap(await (await fetch(urlFondo())).blob(), { resizeWidth: 320, resizeQuality: "medium" });
    ({ h, c } = tonoDe(mini, 60, 40));
    capa = achicar(mini, 320, 200)[0];
  } else if (esEscena(cual)) {
    const tema = await traerTema(cual);
    [h, c] = tema.tono(claro);
    capa = document.createElement("canvas");
    capa.width = 320;
    capa.height = 200;
    tema.pintar(capa.getContext("2d"), 320, 200, claro);
    if (tema.nombre) cuadro.nextSibling.textContent = tema.nombre[D.ajustes.idioma];
  } else if (cual === "juego") {
    const listo = await delJuego(actual());
    if (!listo.arte) return;
    ({ h, c } = listo);
    capa = tenir(listo.arte, claro);
  } else {
    const [th, tc, colores] = TEMAS[cual] || temaPropio(D.ajustes.tono);
    [h, c, capa] = [th, tc, tenir(pintura(colores), claro)];
  }
  cuadro.style.setProperty("--h", h);
  cuadro.style.setProperty("--c", c);
  cuadro.querySelector("canvas")?.remove();
  cuadro.prepend(capa);
}
