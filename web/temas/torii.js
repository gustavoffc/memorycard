"use strict";
// Atardecer japonés: un torii en el mar, faroles que flotan, una rama de cerezo y olas dibujadas como en los grabados antiguos.
{
  const { azar, lienzo, brillo, degradar, circulo } = trazos;
  const NOCHE = { cielo: ["#12102e", "#34194d", "#8a2f56", "#ef7d52"], sol: ["#ffe3ad", "#ff8450"], halo: "255,140,90", monte: ["#40234f", "#2a1840"], nieve: "#e6b3bd", lejos: "#54294f",
    mar: ["#b34f55", "#4c2350", "#17112f"], brilloMar: "255,190,130", torii: ["#d8343a", "#8c1a2e"], negro: "#1d0d1c", soga: "#e9cf9d", rama: "#22101f", flor: ["#e88aa8", "#f7b3c6", "#ffd6df"], corazon: "#c2456d",
    farol: "255,184,92", papel: "#ffe2a6", ola: ["#33204f", "#231845", "#171136"], linea: "rgba(240,176,176,.42)", ave: "#2a1236" };
  const DIA = { cielo: ["#bfe0ea", "#dcecea", "#fbead6", "#ffd9c4"], sol: ["#ff8f73", "#f2604f"], halo: "255,190,160", monte: ["#a9c3d6", "#93b0c8"], nieve: "#ffffff", lejos: "#c3d5de",
    mar: ["#d5e8e6", "#a5cfd6", "#7fb5c4"], brilloMar: "255,255,255", torii: ["#e4483f", "#b52f33"], negro: "#4a3038", soga: "#f6e6c0", rama: "#6d4a4c", flor: ["#f29bb5", "#f9bfce", "#ffe0e7"], corazon: "#d9587f",
    farol: "255,170,90", papel: "#fff0cd", ola: ["#8fc3cf", "#74aebf", "#5d9ab0"], linea: "rgba(255,255,255,.7)", ave: "#7d6f86" };
  const SOL = [.7, .43], MAR = .62;

  /** El torii, de pie y con la base en el borde de abajo del lienzo. */
  function puerta(alto, c) {
    const l = lienzo(alto * 1.5, alto), x = l.getContext("2d"), k = alto, m = k * .75;
    const rojo = x.createLinearGradient(0, 0, l.width, 0);
    rojo.addColorStop(0, c.torii[1]); rojo.addColorStop(.35, c.torii[0]); rojo.addColorStop(1, c.torii[1]);
    const forma = (color, ...puntos) => { x.fillStyle = color; x.beginPath(); puntos.forEach(([a, b], n) => x[n ? "lineTo" : "moveTo"](m + a * k, b * k)); x.fill(); };
    for (const s of [-1, 1]) {
      forma(rojo, [s * .43, 1], [s * .35, .12], [s * .29, .12], [s * .355, 1]);
      forma(c.negro, [s * .445, 1], [s * .435, .9], [s * .34, .9], [s * .345, 1]);
    }
    x.fillStyle = rojo;
    x.fillRect(m - .5 * k, .3 * k, k, .065 * k);
    x.fillRect(m - .035 * k, .16 * k, .07 * k, .15 * k);
    for (const [alto2, grosor, ancho, color] of [[.165, .055, .56, rojo], [.105, .06, .66, c.negro]]) {
      x.fillStyle = color;
      x.beginPath();
      x.moveTo(m - ancho * k, (alto2 - .075) * k);
      x.quadraticCurveTo(m, (alto2 + .035) * k, m + ancho * k, (alto2 - .075) * k);
      x.lineTo(m + (ancho - .03) * k, (alto2 + grosor - .06) * k);
      x.quadraticCurveTo(m, (alto2 + grosor + .02) * k, m - (ancho - .03) * k, (alto2 + grosor - .06) * k);
      x.fill();
    }
    // la soga con sus papeles en zigzag
    x.strokeStyle = c.soga;
    x.lineWidth = .022 * k;
    x.beginPath(); x.moveTo(m - .32 * k, .37 * k); x.quadraticCurveTo(m, .47 * k, m + .32 * k, .37 * k); x.stroke();
    x.fillStyle = c.papel;
    for (const a of [-.2, -.07, .07, .2]) {
      const b = .425 - a * a * 1.2;
      x.beginPath();
      [[0, 0], [.03, 0], [.045, .04], [.02, .04], [.035, .085], [.01, .085], [.02, .13], [-.012, .07], [.01, .07], [-.008, .028], [.012, .028]].forEach(([p, q], n) => x[n ? "lineTo" : "moveTo"](m + (a + p) * k, (b + q) * k));
      x.fill();
    }
    return l;
  }

  function flor(x, a, b, t, giro, c) {
    x.save();
    x.translate(a, b);
    x.rotate(giro);
    for (let n = 0; n < 5; n++) {
      x.rotate(1.2566);
      x.fillStyle = n % 2 ? c.flor[1] : c.flor[2];
      x.beginPath(); x.moveTo(0, 0); x.bezierCurveTo(-t * .62, -t * .5, -t * .4, -t * 1.05, 0, -t * .84); x.bezierCurveTo(t * .4, -t * 1.05, t * .62, -t * .5, 0, 0); x.fill();
    }
    x.fillStyle = c.corazon;
    circulo(x, 0, 0, t * .17);
    x.restore();
  }

  /** La rama que entra desde arriba a la derecha. El origen es la esquina. */
  function rama(h, c) {
    const l = lienzo(h * .95, h * .5), x = l.getContext("2d"), r = azar(5), W = l.width, puntas = [];
    x.strokeStyle = c.rama;
    x.lineCap = "round";
    const crecer = (a, b, ang, largo, grosor, nivel) => {
      const d = a + Math.cos(ang) * largo, e = b + Math.sin(ang) * largo;
      x.lineWidth = grosor;
      x.beginPath(); x.moveTo(a, b); x.quadraticCurveTo((a + d) / 2 + (r() - .5) * largo * .2, (b + e) / 2 + (r() - .5) * largo * .3, d, e); x.stroke();
      if (nivel < 4) puntas.push([d, e], [(a + d) / 2, (b + e) / 2 - h * .012]);
      if (nivel) { crecer(d, e, ang + .12 - r() * .3, largo * .8, grosor * .7, nivel - 1); crecer(d, e, ang + (r() < .5 ? -1 : 1) * (.45 + r() * .4), largo * .62, grosor * .5, nivel - 1); }
    };
    crecer(W + h * .02, h * .02, Math.PI - .28, h * .2, h * .02, 4);
    for (const [a, b] of puntas) for (let n = 0; n < 2; n++) flor(x, a + (r() - .5) * h * .055, b + (r() - .5) * h * .05, h * (.012 + r() * .009), r() * 6, c);
    return l;
  }

  /** Una fila de olas en abanico, con dibujo de más a los costados para poder correrla. */
  function olas(w, radio, color, c) {
    const paso = radio * 1.72, l = lienzo(w + paso * 4, radio * 3.2), x = l.getContext("2d");
    x.strokeStyle = c.linea;
    for (let fila = 0; fila < 4; fila++) for (let a = -1; a * paso < l.width + paso; a++) {
      const cx = a * paso + (fila % 2 ? paso / 2 : 0), cy = radio * (1.05 + fila * .55);
      x.fillStyle = color;
      circulo(x, cx, cy, radio);
      for (const k of [.96, .7, .44, .19]) { x.lineWidth = radio * (k > .9 ? .055 : .035); x.beginPath(); x.arc(cx, cy, radio * k, Math.PI, 0); x.stroke(); }
    }
    return l;
  }

  function fondo(x, w, h, c) {
    const [sx, sy, sr] = [w * SOL[0], h * SOL[1], h * .19], mar = h * MAR, r = azar(8);
    degradar(x, 0, 0, w, mar, c.cielo, [0, .38, .72, 1]);
    x.fillStyle = `rgba(${c.halo},.10)`;
    for (const k of [3.1, 2.3, 1.65]) circulo(x, sx, sy, sr * k);
    const g = x.createLinearGradient(0, sy - sr, 0, sy + sr);
    g.addColorStop(0, c.sol[0]); g.addColorStop(1, c.sol[1]);
    x.fillStyle = g;
    circulo(x, sx, sy, sr);
    // nubes finas y planas, como franjas de papel
    for (const [a, b, largo, fuerza] of [[.62, .35, .3, .2], [.8, .47, .26, .24], [.3, .22, .34, .13], [.12, .33, .22, .12], [.5, .13, .2, .09]]) {
      x.fillStyle = `rgba(${c.halo},${fuerza})`;
      x.beginPath(); x.roundRect(w * a - w * largo / 2, h * b, w * largo, h * .012, h); x.roundRect(w * a - w * largo * .28, h * (b + .018), w * largo * .7, h * .009, h); x.fill();
    }
    // el monte con nieve
    const mx = w * .33, cima = h * .24, ancho = h * .72, m = x.createLinearGradient(0, cima, 0, mar);
    const falda = (s, k) => [mx + s * ancho * k ** 1.55 + s * h * .035, cima + (mar - cima) * k];
    m.addColorStop(0, c.monte[0]); m.addColorStop(1, c.monte[1]);
    x.fillStyle = m;
    x.beginPath(); x.moveTo(...falda(-1, 1));
    for (let k = 1; k >= 0; k -= .05) x.lineTo(...falda(-1, k));
    x.lineTo(mx, cima + h * .008);
    for (let k = 0; k <= 1.001; k += .05) x.lineTo(...falda(1, k));
    x.fill();
    x.fillStyle = c.nieve;
    x.beginPath(); x.moveTo(...falda(-1, .3));
    for (let k = .3; k >= -.001; k -= .05) x.lineTo(...falda(-1, Math.max(0, k)));
    x.lineTo(mx, cima + h * .008);
    for (let k = 0; k <= .31; k += .05) x.lineTo(...falda(1, k));
    [[.75, .2], [.5, .33], [.25, .19], [0, .38], [-.3, .21], [-.55, .34], [-.8, .22]].forEach(([a, k]) => x.lineTo(mx + a * h * .14, cima + (mar - cima) * k));
    x.fill();
    x.fillStyle = c.lejos;
    x.beginPath(); x.moveTo(0, mar);
    for (let a = 0; a <= 60; a++) x.lineTo((a / 60) * w, mar - h * (.028 + Math.sin(a * .33 + 1) * .014 + Math.sin(a * .81) * .009) * (a > 24 && a < 52 ? .55 : 1));
    x.lineTo(w, mar); x.fill();
    degradar(x, 0, mar, w, h - mar, c.mar, [0, .4, 1]);
    x.fillStyle = `rgba(${c.brilloMar},.16)`;
    for (let n = 0; n < 60; n++) { const k = r(), a = r() * w; x.fillRect(a, mar + k * k * (h - mar) * .7 + 2, w * (.012 + r() * .05) * (.4 + k), Math.max(1, h * .0016)); }
  }

  function pintar(x, w, h, claro) {
    const c = claro ? DIA : NOCHE, k = h * .46, p = puerta(k, c), rm = rama(h, c);
    fondo(x, w, h, c);
    x.drawImage(p, w * SOL[0] - p.width / 2, h * .75 - k);
    x.save(); x.globalAlpha = .4; x.translate(0, h * 1.5); x.scale(1, -1); x.drawImage(p, w * SOL[0] - p.width / 2, h * .75 - k); x.restore();
    [[.9, .07, 0], [.96, .085, 1], [1.03, .1, 2]].forEach(([b, radio, n]) => x.drawImage(olas(w, h * radio, c.ola[n], c), -h * .1 * n, h * (b - radio)));
    x.drawImage(rm, w - rm.width, 0);
  }

  function animar(lugar, claro) {
    const w = innerWidth, h = innerHeight, dpr = Math.min(devicePixelRatio, 1.5), c = claro ? DIA : NOCHE, r = azar(31), k = h * .46, base = h * .75, sx = w * SOL[0], mar = h * MAR;
    const fijo = lienzo(w * dpr, h * dpr), vivo = lienzo(w, h), muestra = lienzo(96, 64), f = fijo.getContext("2d"), x = vivo.getContext("2d");
    pintar(muestra.getContext("2d"), 96, 64, claro);
    f.scale(dpr, dpr);
    fondo(f, w, h, c);
    const p = puerta(k, c), rm = rama(h, c), luz = brillo(c.farol), filas = [[.9, .07], [.96, .085], [1.03, .1]].map(([b, radio], n) => ({ l: olas(w, h * radio, c.ola[n], c), y: h * (b - radio), n, radio: h * radio }));
    const petalos = Array.from({ length: 46 }, () => ({ x: r(), y: r(), v: .022 + r() * .03, t: h * (.006 + r() * .008), f: r() * 7, c: c.flor[Math.floor(r() * 3)] }));
    const faroles = [[.44, .72, .8], [.55, .815, 1.25], [.86, .74, .9], [.93, .82, 1.3], [.34, .785, 1.05], [.6, .69, .62], [.79, .84, 1.15]].map(([a, b, t]) => ({ x: a * w, y: b * h, t: t * h * .032, f: r() * 7 }));
    const destellos = Array.from({ length: 44 }, () => ({ k: r(), a: (r() - .5) * 2, f: r() * 7, v: .8 + r() * 1.6 }));

    function cuadro(s) {
      x.clearRect(0, 0, w, h);
      // el camino de luz del sol
      x.fillStyle = `rgba(${c.brilloMar},1)`;
      for (const d of destellos) {
        const b = mar + 3 + d.k * h * .27, ancho = h * (.03 + d.k * .1);
        x.globalAlpha = Math.max(0, Math.sin(s * d.v + d.f)) * .5;
        x.fillRect(sx + d.a * h * (.12 + d.k * .1) - ancho / 2, b, ancho, Math.max(1.2, h * .0026));
      }
      // garzas a lo lejos
      x.strokeStyle = c.ave;
      x.lineWidth = Math.max(1.2, h * .0026);
      x.globalAlpha = .85;
      for (let n = 0; n < 5; n++) {
        const a = ((s * .011 + .2 + n * .021) % 1.25 - .1) * w, b = h * (.2 + Math.abs(n - 2) * .018 + Math.sin(s * .4 + n) * .004), ala = Math.sin(s * 3.2 + n * 1.1) * h * .011, t = h * .015;
        x.beginPath(); x.moveTo(a - t, b - ala); x.quadraticCurveTo(a - t * .4, b - ala * .9 - t * .15, a, b); x.quadraticCurveTo(a + t * .4, b - ala * .9 - t * .15, a + t, b - ala); x.stroke();
      }
      // el reflejo del torii, cortado en tiras que se mueven con el agua
      const alto = Math.round(k * .42);
      for (let b = 0; b < alto; b += 3) {
        x.globalAlpha = .46 * (1 - b / alto);
        x.drawImage(p, 0, p.height - (b / .62) - 5, p.width, 5, sx - p.width / 2 + Math.sin(s * 1.5 + b * .16) * (1 + b * .035), base + b, p.width, 3.2);
      }
      x.globalAlpha = 1;
      x.drawImage(p, sx - p.width / 2, base - k);
      for (const l of faroles) {
        const a = l.x + Math.sin(s * .22 + l.f) * w * .012, b = l.y + Math.sin(s * .9 + l.f) * h * .004, t = l.t, fuerza = .85 + Math.sin(s * 5 + l.f * 3) * .05 + Math.sin(s * 2.1 + l.f) * .08;
        x.globalAlpha = fuerza;
        x.drawImage(luz, a - t * 2.6, b - t * 3, t * 5.2, t * 5.2);
        x.globalAlpha = fuerza * .4;
        x.drawImage(luz, a - t * .8, b + t * .1, t * 1.6, t * 3.4);
        x.globalAlpha = 1;
        x.fillStyle = c.negro;
        x.fillRect(a - t * .62, b - t * .06, t * 1.24, t * .14);
        x.fillStyle = c.papel;
        x.beginPath(); x.moveTo(a - t * .42, b - t * .06); x.lineTo(a - t * .5, b - t); x.lineTo(a + t * .5, b - t); x.lineTo(a + t * .42, b - t * .06); x.fill();
        x.fillStyle = `rgba(${c.farol},.75)`;
        x.fillRect(a - t * .03, b - t, t * .06, t * .94);
        x.fillRect(a - t * .48, b - t * .56, t * .96, t * .05);
      }
      for (const o of filas) x.drawImage(o.l, -o.radio * 1.72 + Math.sin(s * (.34 + o.n * .07) + o.n * 2) * o.radio * .8, o.y + Math.sin(s * .8 + o.n * 1.7) * h * .006);
      x.save();
      x.translate(w, 0);
      x.rotate(Math.sin(s * .5) * .012);
      x.drawImage(rm, -rm.width, 0);
      x.restore();
      for (const q of petalos) {
        const b = ((q.y + s * q.v) % 1.1) - .05, a = (((q.x - s * q.v * .9 + Math.sin(s * .7 + q.f) * .012) % 1.1) + 1.1) % 1.1 - .05;
        x.save();
        x.translate(a * w, b * h);
        x.rotate(s * .8 + q.f);
        x.scale(1, .35 + Math.abs(Math.sin(s * 1.5 + q.f)) * .65);
        x.fillStyle = q.c;
        x.beginPath(); x.moveTo(0, -q.t); x.bezierCurveTo(q.t, -q.t * .8, q.t * .8, q.t * .7, 0, q.t); x.bezierCurveTo(-q.t * .8, q.t * .7, -q.t, -q.t * .8, 0, -q.t); x.fill();
        x.restore();
      }
    }
    return { capas: [fijo], arriba: [vivo], cuadros: [muestra], cuadro };
  }

  sumarTema("torii", { tono: (claro) => (claro ? [25, .15] : [38, .145]), pintar, animar });
}
