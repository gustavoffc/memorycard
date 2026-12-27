"use strict";
// Noche de chica mágica: una luna con moño, dijes colgando, una cinta de satén, nubes de algodón y destellos.
{
  const { azar, lienzo, brillo, degradar, circulo } = trazos;
  const NOCHE = { cielo: ["#1b1142", "#4a2478", "#a5478f", "#f49bb0"], luna: ["#fff6d8", "#ffd79a"], sombra: "#f0a58f", halo: "255,214,190", cinta: ["#ff8fbb", "#ffd0e2", "#d9548f"], nubes: [["#8d5fb0", "#6a3f96"], ["#c37dba", "#96539f"], ["#f3a9c6", "#c873ab"]],
    dije: "#ffe9b0", corazon: "#ff7fae", gota: "#a8e4ff", hilo: "rgba(255,235,220,.55)", chispa: "255,245,225", estrella: "255,240,250" };
  const DIA = { cielo: ["#c3b3f0", "#e6c1ee", "#ffd0e0", "#fff0e2"], luna: ["#fffdf2", "#ffe9b8"], sombra: "#ffc9a8", halo: "255,255,245", cinta: ["#ff9cc4", "#ffe0ec", "#ea6fa2"], nubes: [["#ecd6f8", "#d9bdf0"], ["#fbe0f0", "#efc6e4"], ["#ffffff", "#ffdcea"]],
    dije: "#ffce6b", corazon: "#ff7fae", gota: "#8fd3f5", hilo: "rgba(190,120,170,.55)", chispa: "255,255,255", estrella: "255,255,255" };
  const LUNA = [.69, .36, .21];

  const estrella = (x, a, b, t, giro = 0, puntas = 5, hondo = .5) => {
    x.beginPath();
    for (let n = 0; n < puntas * 2; n++) { const g = giro - Math.PI / 2 + (n * Math.PI) / puntas, d = n % 2 ? t * hondo : t; x[n ? "lineTo" : "moveTo"](a + Math.cos(g) * d, b + Math.sin(g) * d); }
    x.closePath();
  };
  const corazon = (x, a, b, t) => { x.beginPath(); x.moveTo(a, b + t * .9); x.bezierCurveTo(a - t * 1.5, b - t * .1, a - t * .8, b - t * 1.1, a, b - t * .35); x.bezierCurveTo(a + t * .8, b - t * 1.1, a + t * 1.5, b - t * .1, a, b + t * .9); };
  const gota = (x, a, b, t) => { x.beginPath(); x.moveTo(a, b - t * 1.1); x.bezierCurveTo(a + t * .3, b - t * .4, a + t * .8, b, a + t * .7, b + t * .4); x.arc(a, b + t * .35, t * .7, .1, Math.PI - .1); x.bezierCurveTo(a - t * .8, b, a - t * .3, b - t * .4, a, b - t * 1.1); };

  /** Un destello de cuatro puntas, para repetir. */
  function destello(rgb) {
    const l = lienzo(64, 64), x = l.getContext("2d");
    x.drawImage(brillo(rgb), 14, 14, 36, 36);
    x.fillStyle = `rgb(${rgb})`;
    x.beginPath(); x.moveTo(32, 0); x.quadraticCurveTo(34, 30, 64, 32); x.quadraticCurveTo(34, 34, 32, 64); x.quadraticCurveTo(30, 34, 0, 32); x.quadraticCurveTo(30, 30, 32, 0); x.fill();
    return l;
  }

  function mono(x, a, b, t, c) {
    x.save();
    x.translate(a, b);
    x.rotate(-.25);
    for (const s of [-1, 1]) {
      x.save();
      x.scale(s, 1);
      x.fillStyle = c.cinta[2];
      x.beginPath(); x.moveTo(0, 0); x.bezierCurveTo(t * .3, t * .7, t * .35, t * 1.1, t * .72, t * 1.55); x.lineTo(t * .8, t * 1.2); x.lineTo(t * 1.08, t * 1.32); x.bezierCurveTo(t * .75, t * .85, t * .6, t * .4, t * .1, 0); x.fill();
      const g = x.createLinearGradient(0, 0, t * 1.2, 0);
      g.addColorStop(0, c.cinta[2]); g.addColorStop(.45, c.cinta[0]); g.addColorStop(.75, c.cinta[1]); g.addColorStop(1, c.cinta[0]);
      x.fillStyle = g;
      x.beginPath(); x.moveTo(0, 0); x.bezierCurveTo(t * .4, -t * .85, t * 1.25, -t * .95, t * 1.28, -t * .2); x.bezierCurveTo(t * 1.3, t * .5, t * .5, t * .45, 0, 0); x.fill();
      x.fillStyle = c.cinta[2];
      x.globalAlpha = .55;
      x.beginPath(); x.moveTo(t * .1, 0); x.quadraticCurveTo(t * .55, -t * .3, t * .95, -t * .25); x.quadraticCurveTo(t * .55, -t * .08, t * .1, 0); x.fill();
      x.restore();
    }
    x.fillStyle = c.cinta[0];
    x.beginPath(); x.roundRect(-t * .2, -t * .22, t * .4, t * .46, t * .15); x.fill();
    x.restore();
  }

  function luna(h, c) {
    const R = h * LUNA[2], l = lienzo(R * 2.6, R * 2.9), x = l.getContext("2d"), m = R * 1.3, g = x.createLinearGradient(m - R, m - R, m + R * .3, m + R);
    g.addColorStop(0, c.luna[0]); g.addColorStop(1, c.luna[1]);
    x.fillStyle = g;
    x.beginPath();  // dos arcos que se cruzan en las puntas
    x.arc(m, m, R, .9, .9 + Math.PI * 1.36, false);
    const [px, py] = [m + Math.cos(.9 + Math.PI * 1.36) * R, m + Math.sin(.9 + Math.PI * 1.36) * R], [qx, qy] = [m + Math.cos(.9) * R, m + Math.sin(.9) * R];
    x.bezierCurveTo(px - R * .95, py + R * .38, qx - R * 1.22, qy - R * .42, qx, qy);
    x.fill();
    x.save();
    x.clip();
    x.fillStyle = c.sombra;
    x.globalAlpha = .28;
    for (const [a, b, t] of [[-.72, .1, .13], [-.55, .48, .09], [-.8, -.3, .07], [-.38, .72, .12], [-.5, -.62, .08]]) circulo(x, m + a * R, m + b * R, t * R);
    x.restore();
    mono(x, m - R * .56, m + R * .82, R * .34, c);
    return l;
  }

  /** Una fila de nubes que se repite sin que se note la unión. */
  function nubes(w, h, colores, semilla, t) {
    const l = lienzo(w, h), x = l.getContext("2d"), r = azar(semilla), g = x.createLinearGradient(0, 0, 0, h), bolas = [];
    g.addColorStop(0, colores[0]); g.addColorStop(1, colores[1]);
    for (let a = 0; a < w; a += t * .62) bolas.push([a, h * .52 + Math.sin(a / w * Math.PI * 6 + semilla) * h * .16 + r() * h * .08, t * (.55 + r() * .5)]);
    x.fillStyle = g;
    x.fillRect(0, h * .56, w, h);
    for (const corrido of [-w, 0, w]) for (const [a, b, radio] of bolas) circulo(x, a + corrido, b, radio);
    // un borde de luz arriba de cada copo grande
    x.globalCompositeOperation = "source-atop";
    x.strokeStyle = "rgba(255,255,255,.34)";
    x.lineCap = "round";
    x.lineWidth = t * .07;
    for (const corrido of [-w, 0, w]) bolas.forEach(([a, b, radio], n) => { if (n % 3 === 0) { x.beginPath(); x.arc(a + corrido, b, radio * .8, Math.PI * 1.12, Math.PI * 1.5); x.stroke(); } });
    return l;
  }
  const FILAS = [[.72, .3, .075, 3, 5], [.8, .3, .09, 11, 9], [.89, .3, .11, 23, 15]];

  function fondo(x, w, h, c) {
    const r = azar(17);
    degradar(x, 0, 0, w, h, c.cielo, [0, .34, .68, 1]);
    for (let n = 0; n < 170; n++) { const k = r(); x.fillStyle = `rgba(${c.estrella},${(.2 + r() * .6) * (1 - k)})`; circulo(x, r() * w, k * h * .75, h * (.0008 + r() * .0016)); }
    const g = x.createRadialGradient(w * LUNA[0] - h * .05, h * LUNA[1], h * .1, w * LUNA[0] - h * .05, h * LUNA[1], h * .58);
    g.addColorStop(0, `rgba(${c.halo},.42)`); g.addColorStop(.45, `rgba(${c.halo},.14)`); g.addColorStop(1, `rgba(${c.halo},0)`);
    x.fillStyle = g;
    x.fillRect(0, 0, w, h);
  }

  /** La cinta que cruza el cielo. */
  function cinta(x, w, h, s, c) {
    const punto = (k) => [w * (k * 1.16 - .08), h * (.7 - k * .42 + Math.sin(k * 6.2 + s * .55) * .085 + Math.sin(k * 11 - s * .4) * .02)], ancho = (k) => h * .042 * (Math.cos(k * 9 + s * .7) * .8 + .1);
    const N = 90, tira = (k0, k1, arriba, abajo, color) => { x.fillStyle = color; x.beginPath(); const [a, b] = punto(k0), [d, e] = punto(k1), g0 = ancho(k0), g1 = ancho(k1); x.moveTo(a, b + g0 * arriba); x.lineTo(d + 1, e + g1 * arriba); x.lineTo(d + 1, e + g1 * abajo); x.lineTo(a, b + g0 * abajo); x.fill(); };
    for (let n = 0; n < N; n++) {
      const k = n / N, sig = (n + 1) / N, reves = ancho(k) < 0;
      tira(k, sig, -1, 1, reves ? c.cinta[2] : c.cinta[0]);
      if (!reves) tira(k, sig, -.55, -.1, c.cinta[1]);
    }
  }

  function dije(x, a, b, t, cual, c) {
    x.fillStyle = [c.dije, c.corazon, c.gota][cual];
    if (cual === 0) estrella(x, a, b, t * 1.15); else (cual === 1 ? corazon : gota)(x, a, b, t);
    x.fill();
    x.fillStyle = "rgba(255,255,255,.65)";
    circulo(x, a - t * .32, b - t * .18, t * .16);
  }
  // cuelgan de la luna y del borde de arriba: [x, desde, largo, tamaño, cuál]
  const DIJES = [[.6, 0, .13, .016, 0], [.52, 0, .23, .014, 2], [.45, 0, .1, .013, 1], [.38, 0, .19, .017, 0], [.31, 0, .085, .012, 2], [.87, 0, .16, .016, 1], [.94, 0, .27, .017, 0], [.8, 0, .07, .012, 2], [.655, .56, .13, .02, 0], [.69, .585, .07, .016, 1], [.725, .57, .17, .017, 2]];

  function colgar(x, w, h, s, c) {
    x.lineWidth = Math.max(1, h * .0014);
    for (const [a, desde, largo, t, cual] of DIJES) {
      const giro = Math.sin(s * .9 + a * 23) * .07, ax = desde ? w * LUNA[0] + (a - LUNA[0]) * h * 1.7 : a * w, ay = desde * h, bx = ax + Math.sin(giro) * largo * h, by = ay + Math.cos(giro) * largo * h;
      x.strokeStyle = c.hilo;
      x.beginPath(); x.moveTo(ax, ay); x.lineTo(bx, by); x.stroke();
      dije(x, bx, by + t * h * .8, t * h, cual, c);
    }
  }

  function pintar(x, w, h, claro) {
    const c = claro ? DIA : NOCHE, l = luna(h, c);
    fondo(x, w, h, c);
    cinta(x, w, h, 20, c);
    x.drawImage(l, w * LUNA[0] - l.width / 2, h * LUNA[1] - l.width / 2);
    colgar(x, w, h, 20, c);
    FILAS.forEach(([b, alto, t, semilla], n) => x.drawImage(nubes(w, h * alto, c.nubes[n], semilla, h * t), 0, h * (b - .1)));
  }

  function animar(lugar, claro) {
    const w = innerWidth, h = innerHeight, dpr = Math.min(devicePixelRatio, 1.5), c = claro ? DIA : NOCHE, r = azar(41);
    const fijo = lienzo(w * dpr, h * dpr), vivo = lienzo(w, h), muestra = lienzo(96, 64), f = fijo.getContext("2d"), x = vivo.getContext("2d");
    pintar(muestra.getContext("2d"), 96, 64, claro);
    f.scale(dpr, dpr);
    fondo(f, w, h, c);
    const l = luna(h, c), chispa = destello(c.chispa), filas = FILAS.map(([b, alto, t, semilla, v], n) => ({ l: nubes(w, h * alto, c.nubes[n], semilla, h * t), y: h * (b - .1), v, n }));
    const chispas = Array.from({ length: 34 }, () => ({ x: r() * w, y: r() * h * .74, t: h * (.012 + r() * .03), f: r() * 7, v: .5 + r() * .9 }));
    const globos = Array.from({ length: 15 }, () => ({ x: r() * w, y: r(), t: h * (.006 + r() * .011), f: r() * 7, v: .014 + r() * .02 }));

    function cuadro(s) {
      x.clearRect(0, 0, w, h);
      for (const p of chispas) {
        const luz = Math.max(0, Math.sin(s * p.v + p.f)) ** 3, t = p.t * (.5 + luz);
        if (luz > .02) { x.globalAlpha = luz; x.drawImage(chispa, p.x - t, p.y - t, t * 2, t * 2); }
      }
      x.globalAlpha = 1;
      cinta(x, w, h, s, c);
      // una estrella fugaz cada nueve segundos, con cola de destellos
      const paso = (s % 9) / 1.7;
      if (paso < 1.5) for (let n = 0; n < 16; n++) {
        const k = paso - n * .028;
        if (k < 0 || k > 1) continue;
        const a = w * (.2 + k * .62), b = h * (.06 + k * .34 + Math.sin(n * 5) * .004 * n), t = h * .022 * (1 - n / 17) * (n ? .8 : 1.7);
        x.globalAlpha = (1 - n / 16) * Math.min(1, (1 - k) * 5);
        x.drawImage(chispa, a - t, b - t, t * 2, t * 2);
      }
      x.globalAlpha = 1;
      x.drawImage(l, w * LUNA[0] - l.width / 2, h * LUNA[1] - l.width / 2 + Math.sin(s * .5) * h * .004);
      colgar(x, w, h, s, c);
      for (const p of globos) {
        const b = 1 - ((p.y + s * p.v) % 1.1);
        x.globalAlpha = Math.max(0, Math.min(.8, b * 3, (1 - b) * 4));
        x.fillStyle = c.corazon;
        corazon(x, p.x + Math.sin(s * .6 + p.f) * w * .012, b * h, p.t);
        x.fill();
      }
      x.globalAlpha = 1;
      for (const n of filas) { const a = (s * n.v) % w, b = n.y + Math.sin(s * .4 + n.n) * h * .005; x.drawImage(n.l, a - w, b); x.drawImage(n.l, a, b); }
    }
    return { capas: [fijo], arriba: [vivo], cuadros: [muestra], cuadro };
  }

  sumarTema("luna", { tono: (claro) => (claro ? [350, .15] : [350, .12]), pintar, animar });
}
