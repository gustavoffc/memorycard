"use strict";
// Fantasía medieval: un castillo en el risco, islas que flotan, un dragón que patrulla y un campamento con su fogata.
{
  const { azar, lienzo, brillo, degradar, circulo } = trazos;
  const NOCHE = { cielo: ["#0a1330", "#17305a", "#3c6680", "#e2a765"], luna: ["#fdf3d6", "#e4cfa6"], luna2: "#c98d86", halo: "255,222,160", estrella: "235,240,255", montes: ["#35566f", "#254058", "#182c42"], nieve: "rgba(214,228,236,.5)", piedra: ["#33415a", "#1d2740"], techo: ["#7c3440", "#4b2032"], ventana: "#ffce78",
    cerro: ["#17303a", "#10232c", "#0a161d"], pino: ["#12272f", "#0b1a21"], agua: "200,230,240", isla: ["#3a4a55", "#1e2a38"], pasto: "#33594f", bandera: "#d8504a", dragon: ["#141a2c", "#3a2438"], fuego: "255,160,70", llama: ["#fff0b0", "#ffb648", "#f2643a"], acero: "#c9d6e0", chispa: "255,196,110", cuero: "#5b3a2c" };
  const DIA = { cielo: ["#8fc4e8", "#bfe0ee", "#eef0d8", "#ffe2b0"], luna: ["#fffdf0", "#fff3cf"], luna2: "#f6e3dc", halo: "255,250,220", estrella: "255,255,255", montes: ["#b5d0da", "#97bcc6", "#7aa6a8"], nieve: "rgba(255,255,255,.85)", piedra: ["#e6dccb", "#b9ab9c"], techo: ["#d9705f", "#b04f4b"], ventana: "#8a6a5a",
    cerro: ["#8fbf8a", "#74a975", "#5b9163"], pino: ["#5f9670", "#467b5b"], agua: "255,255,255", isla: ["#c5b7a4", "#96887c"], pasto: "#8fc47e", bandera: "#e2574e", dragon: ["#7a4a5c", "#b0656a"], fuego: "255,180,90", llama: ["#fff6cf", "#ffc65a", "#f5814a"], acero: "#eef4f7", chispa: "255,215,130", cuero: "#8d6448" };
  const CASTILLO = [.77, .675], LUNA = [.575, .235], FOGATA = [.44, .865];

  function sierra(x, w, h, base, alto, semilla, color, nieve) {
    const r = azar(semilla), N = 13, p = Array.from({ length: N + 1 }, (_, n) => [((n + (r() - .5) * .75) / N) * w * 1.16 - w * .08, h * (base - (n % 2 ? alto * (.38 + r() * .72) : alto * r() * .34))]);
    x.fillStyle = color;
    x.beginPath(); x.moveTo(-w * .1, h);
    p.forEach(([a, b]) => x.lineTo(a, b));
    x.lineTo(w * 1.1, h); x.fill();
    if (!nieve) return;
    x.fillStyle = nieve;
    for (let n = 1; n < N; n += 2) {
      const [a, b] = p[n], lado = (q, k) => [a + (q[0] - a) * k, b + (q[1] - b) * k];
      x.beginPath(); x.moveTo(a, b); x.lineTo(...lado(p[n + 1], .34)); x.lineTo(...lado(p[n + 1], .2).map((v, i) => v + (i ? 0 : -w * .008))); x.lineTo(a, b + h * .055); x.lineTo(...lado(p[n - 1], .22).map((v, i) => v + (i ? h * .008 : w * .006))); x.lineTo(...lado(p[n - 1], .32)); x.fill();
    }
  }

  function loma(x, w, h, base, alto, ondas, fase, color) {
    x.fillStyle = color;
    x.beginPath(); x.moveTo(0, h);
    for (let a = 0; a <= 70; a++) x.lineTo((a / 70) * w, h * (base - alto * (Math.sin((a / 70) * ondas + fase) * .65 + Math.sin((a / 70) * ondas * 2.6 + fase * 2) * .2)));
    x.lineTo(w, h); x.fill();
  }

  function pino(x, a, b, t, color) {
    x.fillStyle = color;
    x.fillRect(a - t * .035, b - t * .16, t * .07, t * .18);
    for (let n = 0; n < 4; n++) { const y = b - t * (.1 + n * .2), l = t * (.27 - n * .055); x.beginPath(); x.moveTo(a - l, y); x.quadraticCurveTo(a - l * .3, y - t * .1, a, y - t * .33); x.quadraticCurveTo(a + l * .3, y - t * .1, a + l, y); x.quadraticCurveTo(a, y - t * .045, a - l, y); x.fill(); }
  }

  /** Una torre con almenas o con techo en punta. `t` es la medida del castillo. */
  function torre(x, a, b, ancho, alto, c, techo, t) {
    const g = x.createLinearGradient(a - ancho / 2, 0, a + ancho / 2, 0);
    g.addColorStop(0, c.piedra[0]); g.addColorStop(1, c.piedra[1]);
    x.fillStyle = g;
    x.fillRect(a - ancho / 2, b - alto, ancho, alto);
    x.fillRect(a - ancho * .62, b - alto - t * .012, ancho * 1.24, t * .03);
    if (techo) {
      const k = x.createLinearGradient(a - ancho * .7, 0, a + ancho * .7, 0);
      k.addColorStop(0, c.techo[0]); k.addColorStop(1, c.techo[1]);
      x.fillStyle = k;
      x.beginPath(); x.moveTo(a - ancho * .74, b - alto - t * .01); x.quadraticCurveTo(a - ancho * .2, b - alto - ancho * techo * .5, a, b - alto - ancho * techo); x.quadraticCurveTo(a + ancho * .2, b - alto - ancho * techo * .5, a + ancho * .74, b - alto - t * .01); x.fill();
    } else for (let n = 0; n < 4; n++) x.fillRect(a - ancho * .62 + (n * ancho * 1.24) / 3.5, b - alto - t * .038, ancho * .2, t * .03);
    x.fillStyle = c.ventana;
    for (let n = 0; n < Math.floor(alto / (t * .11)); n++) if ((n * 7 + Math.round(a)) % 3) { x.beginPath(); x.roundRect(a - t * .0065, b - alto + t * (.045 + n * .1), t * .013, t * .028, t * .006); x.fill(); }
  }
  // [corrido, abajo, ancho, alto, techo]
  const TORRES = [[-.2, .02, .055, .17, 2.3], [.2, .03, .06, .14, 2.2], [-.115, 0, .07, .215, 0], [.12, 0, .062, .25, 2.5], [.035, -.02, .085, .32, 2.2], [-.04, 0, .055, .185, 2.3], [.06, .02, .17, .125, 0], [-.07, .03, .14, .085, 0]];
  const PUNTAS = TORRES.filter((t) => t[4]).map(([a, b, ancho, alto, techo]) => [a, b - alto - ancho * techo]);

  function isla(x, a, b, t, c, semilla) {
    const r = azar(semilla), g = x.createLinearGradient(0, b, 0, b + t * .8);
    g.addColorStop(0, c.isla[0]); g.addColorStop(1, c.isla[1]);
    x.fillStyle = g;
    x.beginPath(); x.moveTo(a - t, b);
    [[-.8, .22], [-.55, .28], [-.4, .52], [-.16, .6], [0, .86], [.16, .55], [.42, .46], [.6, .24], [.86, .17], [1, 0]].forEach(([p, q]) => x.lineTo(a + p * t, b + q * t));
    x.fill();
    x.fillStyle = c.pasto;
    x.beginPath(); x.moveTo(a - t * 1.04, b + t * .05); x.quadraticCurveTo(a - t * .7, b - t * .16, a - t * .1, b - t * .13); x.quadraticCurveTo(a + t * .7, b - t * .16, a + t * 1.04, b + t * .04); x.quadraticCurveTo(a, b + t * .14, a - t * 1.04, b + t * .05); x.fill();
    for (let n = 0; n < 7; n++) pino(x, a + (n / 6 - .55) * t * 1.35, b - t * .07, t * (.36 + r() * .34), c.pino[n % 2]);
  }
  const ISLAS = [[.35, .33, .062, 3], [.45, .16, .034, 9], [.94, .3, .044, 6]];

  function fondo(x, w, h, c) {
    const r = azar(19), [ca, cb] = [w * CASTILLO[0], h * CASTILLO[1]];
    degradar(x, 0, 0, w, h * .72, c.cielo, [0, .36, .7, 1]);
    for (let n = 0; n < 150; n++) { const k = r(); x.fillStyle = `rgba(${c.estrella},${(.2 + r() * .7) * (1 - k)})`; circulo(x, r() * w, k * h * .5, h * (.0007 + r() * .0014)); }
    x.drawImage(brillo(c.halo, 256), w * LUNA[0] - h * .42, h * LUNA[1] - h * .42, h * .84, h * .84);
    const g = x.createLinearGradient(w * LUNA[0] - h * .12, h * .12, w * LUNA[0] + h * .1, h * .36);
    g.addColorStop(0, c.luna[0]); g.addColorStop(1, c.luna[1]);
    x.fillStyle = g;
    circulo(x, w * LUNA[0], h * LUNA[1], h * .125);
    x.fillStyle = "rgba(120,90,70,.13)";
    for (const [a, b, t] of [[-.045, -.03, .026], [.035, .02, .034], [-.02, .055, .018], [.05, -.055, .014]]) circulo(x, w * LUNA[0] + a * h, h * LUNA[1] + b * h, t * h);
    x.fillStyle = c.luna2;
    circulo(x, w * LUNA[0] + h * .2, h * .1, h * .03);
    sierra(x, w, h, .66, .24, 5, c.montes[0], c.nieve);
    sierra(x, w, h, .7, .17, 12, c.montes[1], null);
    const n = x.createLinearGradient(0, h * .5, 0, h * .74);
    n.addColorStop(0, `rgba(${c.halo},0)`); n.addColorStop(1, `rgba(${c.halo},.2)`);
    x.fillStyle = n;
    x.fillRect(0, h * .5, w, h * .5);
    for (const [a, b, t, s] of ISLAS) isla(x, a * w, b * h, t * h * 1.5, c, s);
    // el risco y el castillo
    x.fillStyle = c.montes[2];
    x.beginPath(); x.moveTo(ca - h * .4, h * .9);
    [[-.31, .1], [-.27, .02], [-.24, .03], [.25, .035], [.29, .06], [.33, .16], [.42, .25]].forEach(([a, b]) => x.lineTo(ca + a * h, cb + b * h));
    x.fill();
    for (const [a, b, ancho, alto, techo] of TORRES) torre(x, ca + a * h, cb + (b + .035) * h, ancho * h, alto * h, c, techo, h);
    x.fillStyle = c.piedra[1];
    x.beginPath(); x.roundRect(ca + .035 * h, cb - .02 * h, .05 * h, .075 * h, [h * .025, h * .025, 0, 0]); x.fill();
    x.fillStyle = c.ventana;
    x.globalAlpha = .5;
    x.beginPath(); x.roundRect(ca + .042 * h, cb - .01 * h, .036 * h, .065 * h, [h * .018, h * .018, 0, 0]); x.fill();
    x.globalAlpha = 1;
    loma(x, w, h, .765, .03, 5, .4, c.cerro[0]);
    for (let k = 0; k < 40; k++) { const a = r(); if (Math.abs(a - .44) > .06) pino(x, a * w, h * (.785 + r() * .035), h * (.055 + r() * .05), c.pino[0]); }
    loma(x, w, h, .85, .025, 4, 2.4, c.cerro[1]);
    for (let k = 0; k < 17; k++) { const a = k / 16; if (Math.abs(a - .44) > .13) pino(x, a * w + (r() - .5) * w * .03, h * (.9 + r() * .05), h * (.13 + r() * .1), c.pino[1]); }
    loma(x, w, h, .925, .014, 5, 1.1, c.cerro[2]);
    campamento(x, w * FOGATA[0], h * (FOGATA[1] + .045), h, c);
  }

  /** La espada clavada, el escudo apoyado y los leños. */
  function campamento(x, a, b, h, c) {
    x.save();
    x.translate(a + h * .115, b);
    x.rotate(.1);
    const g = x.createLinearGradient(-h * .009, 0, h * .009, 0);
    g.addColorStop(0, c.acero); g.addColorStop(.5, "#fff"); g.addColorStop(.52, c.piedra[1]); g.addColorStop(1, c.acero);
    x.fillStyle = g;
    x.fillRect(-h * .008, -h * .125, h * .016, h * .13);
    x.fillStyle = c.llama[1];
    x.beginPath(); x.roundRect(-h * .034, -h * .137, h * .068, h * .013, h * .006); x.fill();
    circulo(x, 0, -h * .183, h * .0085);
    x.fillStyle = c.cuero;
    x.fillRect(-h * .0055, -h * .178, h * .011, h * .042);
    x.restore();
    x.save();
    x.translate(a - h * .115, b - h * .002);
    x.rotate(-.2);
    x.fillStyle = c.acero;
    x.beginPath(); x.moveTo(-h * .04, -h * .098); x.quadraticCurveTo(0, -h * .114, h * .04, -h * .098); x.quadraticCurveTo(h * .044, -h * .03, 0, 0); x.quadraticCurveTo(-h * .044, -h * .03, -h * .04, -h * .098); x.fill();
    x.fillStyle = c.bandera;
    x.beginPath(); x.moveTo(-h * .032, -h * .091); x.quadraticCurveTo(0, -h * .104, h * .032, -h * .091); x.quadraticCurveTo(h * .035, -h * .032, 0, -h * .01); x.quadraticCurveTo(-h * .035, -h * .032, -h * .032, -h * .091); x.fill();
    x.fillStyle = c.llama[1];
    x.beginPath(); for (let n = 0; n < 8; n++) { const d = n % 2 ? h * .007 : h * .024, q = (n * Math.PI) / 4 - Math.PI / 2; x.lineTo(Math.cos(q) * d, -h * .06 + Math.sin(q) * d); } x.fill();
    x.restore();
    x.strokeStyle = c.cuero;
    x.lineCap = "round";
    x.lineWidth = h * .014;
    for (const [p, q, d, e] of [[-.04, .002, .034, -.012], [.04, .002, -.034, -.012], [-.028, -.004, .03, .004]]) { x.beginPath(); x.moveTo(a + p * h, b + q * h); x.lineTo(a + d * h, b + e * h); x.stroke(); }
  }

  function fuego(x, a, b, h, s, c) {
    c.llama.slice().reverse().forEach((color, n) => {
      const t = h * (.034 - n * .0095), alto = h * (.098 - n * .029) * (1 + Math.sin(s * 9 + n * 2) * .07 + Math.sin(s * 14.3 + n) * .05), punta = Math.sin(s * 6 + n) * t * .4;
      x.fillStyle = color;
      x.beginPath(); x.moveTo(a - t, b); x.bezierCurveTo(a - t * 1.35, b - alto * .45, a - t * .2 + punta * .4, b - alto * .55, a + punta, b - alto); x.bezierCurveTo(a + t * .35 + punta * .3, b - alto * .6, a + t * 1.35, b - alto * .4, a + t, b); x.quadraticCurveTo(a, b + t * .4, a - t, b); x.fill();
    });
  }

  /** El dragón, mirando a la derecha. `t` es su largo. */
  function dragon(x, a, b, t, s, sentido, c, inclinado) {
    const ala = Math.sin(s * 2.6), sube = ala * .5 + .12, onda = (u) => Math.sin(s * 2.6 - u * 3.2) * .03 * u;
    x.save();
    x.translate(a, b - ala * t * .025);
    x.scale(sentido * t, t);
    x.rotate(inclinado);
    const membrana = (atras) => {
      x.save();
      x.translate(atras ? .06 : .02, -.035);
      const y = (v) => -v * (sube + (atras ? .1 : 0)) * 1.15, codo = [-.05, y(.42)], punta = [-.32, y(1) + .02 - Math.abs(ala) * .03];
      x.fillStyle = atras ? c.dragon[0] : c.dragon[1];
      x.beginPath(); x.moveTo(.08, 0); x.quadraticCurveTo(.09, y(.34), codo[0] + .04, codo[1]); x.quadraticCurveTo(-.1, y(.95), ...punta);
      x.quadraticCurveTo(-.27, y(.66), -.31, y(.44)); x.quadraticCurveTo(-.23, y(.42), -.25, y(.2) + .01); x.quadraticCurveTo(-.15, y(.2), -.14, .03); x.fill();
      x.strokeStyle = c.dragon[0];
      x.lineWidth = .012;
      x.beginPath(); x.moveTo(.06, 0); x.lineTo(...codo); x.lineTo(...punta); x.moveTo(...codo); x.lineTo(-.31, y(.44)); x.moveTo(...codo); x.lineTo(-.25, y(.2) + .01); x.stroke();
      x.restore();
    };
    membrana(true);
    x.fillStyle = c.dragon[0];
    x.beginPath();  // cuello y cabeza, lomo, cola y panza
    x.moveTo(.47, -.085); x.quadraticCurveTo(.42, -.125, .37, -.12); x.lineTo(.3, -.155); x.lineTo(.335, -.11); x.quadraticCurveTo(.27, -.1, .22, -.06); x.quadraticCurveTo(.12, -.065, 0, -.05);
    x.quadraticCurveTo(-.2, -.04, -.36, .01 + onda(.7)); x.quadraticCurveTo(-.5, .03 + onda(1), -.6, -.03 + onda(1.5));
    x.lineTo(-.67, -.075 + onda(1.6)); x.lineTo(-.645, .0 + onda(1.6)); x.lineTo(-.7, .035 + onda(1.6)); x.lineTo(-.6, .015 + onda(1.5));
    x.quadraticCurveTo(-.45, .085 + onda(1), -.3, .06 + onda(.6)); x.quadraticCurveTo(-.1, .07, .04, .055); x.quadraticCurveTo(.18, .05, .27, -.035); x.quadraticCurveTo(.32, -.075, .37, -.07); x.lineTo(.46, -.062); x.lineTo(.41, -.078); x.fill();
    x.beginPath(); x.moveTo(-.08, .05); x.quadraticCurveTo(-.16, .13, -.25, .1); x.lineTo(-.17, .09); x.lineTo(-.19, .05); x.fill();
    membrana(false);
    x.restore();
  }

  function banderas(x, w, h, s, c) {
    x.lineWidth = Math.max(1, h * .0018);
    PUNTAS.forEach(([a, b], n) => {
      const px = w * CASTILLO[0] + a * h, py = h * CASTILLO[1] + (b + .035) * h, l = h * .032;
      x.strokeStyle = c.piedra[1];
      x.beginPath(); x.moveTo(px, py + 2); x.lineTo(px, py - h * .035); x.stroke();
      x.fillStyle = c.bandera;
      x.beginPath(); x.moveTo(px, py - h * .035);
      for (let k = 1; k <= 6; k++) x.lineTo(px - (l * k) / 6, py - h * .034 + Math.sin(s * 5 - k * .9 + n) * h * .0024 * (k / 3) + h * .0011 * k);
      x.lineTo(px, py - h * .015); x.fill();
    });
  }

  function cascadas(x, w, h, s, c) {
    for (const [a, b, t] of ISLAS) {
      const px = a * w + t * h * .95, py = b * h + t * h * .05, largo = h * t * 3.1, ancho = t * h * .13, g = x.createLinearGradient(0, py, 0, py + largo);
      g.addColorStop(0, `rgba(${c.agua},.75)`); g.addColorStop(1, `rgba(${c.agua},0)`);
      x.fillStyle = g;
      x.fillRect(px - ancho / 2, py, ancho, largo);
      x.fillStyle = `rgba(${c.agua},.6)`;
      for (let n = 0; n < 6; n++) { const k = (s * .5 + n / 6) % 1; x.globalAlpha = 1 - k; x.fillRect(px - ancho / 2 + ((n * 37) % 10) / 10 * ancho * .8, py + k * largo, ancho * .16, largo * .1); }
      x.globalAlpha = 1;
    }
  }

  function pintar(x, w, h, claro) {
    const c = claro ? DIA : NOCHE;
    fondo(x, w, h, c);
    cascadas(x, w, h, 20, c);
    banderas(x, w, h, 20, c);
    dragon(x, w * .5, h * .42, h * .3, 20.35, 1, c, -.12);
    x.drawImage(brillo(c.fuego, 128), w * FOGATA[0] - h * .2, h * FOGATA[1] - h * .19, h * .4, h * .4);
    fuego(x, w * FOGATA[0], h * (FOGATA[1] + .04), h, 20, c);
  }

  function animar(lugar, claro) {
    const w = innerWidth, h = innerHeight, dpr = Math.min(devicePixelRatio, 1.5), c = claro ? DIA : NOCHE, r = azar(61);
    const fijo = lienzo(w * dpr, h * dpr), vivo = lienzo(w, h), muestra = lienzo(96, 64), f = fijo.getContext("2d"), x = vivo.getContext("2d");
    pintar(muestra.getContext("2d"), 96, 64, claro);
    f.scale(dpr, dpr);
    fondo(f, w, h, c);
    const resplandor = brillo(c.fuego, 128), bicho = brillo(c.chispa), [fa, fb] = [w * FOGATA[0], h * (FOGATA[1] + .04)];
    const brasas = Array.from({ length: 26 }, () => ({ f: r(), v: .12 + r() * .16, a: (r() - .5) * h * .05, g: r() * 7, t: h * (.0016 + r() * .0026) }));
    const bichos = Array.from({ length: 24 }, () => ({ x: r() * w, y: h * (.78 + r() * .2), f: r() * 7, t: h * (.007 + r() * .01) }));

    function cuadro(s) {
      x.clearRect(0, 0, w, h);
      cascadas(x, w, h, s, c);
      banderas(x, w, h, s, c);
      // va y vuelve: de cerca hacia la derecha, de lejos hacia la izquierda
      const vuelta = (s / 34) % 1, ida = vuelta < .5, k = (vuelta % .5) * 2, a = ida ? w * (-.15 + k * 1.3) : w * (1.1 - k * 1.2), alto = ida ? .47 - Math.sin(k * Math.PI) * .2 : .3 + Math.sin(k * Math.PI * 2) * .06;
      dragon(x, a, h * alto, h * (ida ? .36 : .17), s, ida ? 1 : -1, c, ida ? -Math.cos(k * Math.PI) * .22 : 0);
      const luz = .82 + Math.sin(s * 7) * .07 + Math.sin(s * 11.7) * .05, radio = h * .24 * luz;
      x.globalAlpha = luz * .8;
      x.drawImage(resplandor, fa - radio, fb - h * .04 - radio, radio * 2, radio * 2);
      x.globalAlpha = 1;
      fuego(x, fa, fb, h, s, c);
      x.fillStyle = `rgb(${c.chispa})`;
      for (const p of brasas) { const q = (p.f + s * p.v) % 1; x.globalAlpha = (1 - q) * .95; circulo(x, fa + p.a * (1 + q * 2) + Math.sin(s * 1.7 + p.g) * h * .012 * q, fb - h * .04 - q * h * .3, p.t * (1 - q * .5)); }
      for (const p of bichos) { x.globalAlpha = Math.max(0, Math.sin(s * .8 + p.f)) * .85; x.drawImage(bicho, p.x + Math.sin(s * .4 + p.f) * h * .04 - p.t, p.y + Math.cos(s * .5 + p.f) * h * .014 - p.t, p.t * 2, p.t * 2); }
      x.globalAlpha = 1;
    }
    return { capas: [fijo], arriba: [vivo], cuadros: [muestra], cuadro };
  }

  sumarTema("reino", { tono: (claro) => (claro ? [155, .11] : [78, .12]), pintar, animar });
}
