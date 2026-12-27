"use strict";
// Ciudad cyberpunk bajo la lluvia: carteles de neón, un tren elevado, autos que vuelan y una ballena de holograma entre las torres.
{
  const { azar, lienzo, brillo, degradar, circulo } = trazos;
  const NOCHE = { cielo: ["#070616", "#170d38", "#4a1468", "#d12e78"], sol: ["#ff5e8a", "#ffb45e"], halo: "255,70,140", torres: ["#3a1758", "#22103f", "#120a28"], filo: "rgba(120,220,255,.16)", ventanas: ["#ffd48a", "#7fe9ff", "#ff7ac0"], prende: .34,
    neon: ["#ff3d8b", "#25e6ff", "#ffe14d", "#a56bff", "#3dffb0"], holo: "110,236,255", lluvia: "rgba(170,215,255,.34)", piso: "#0a0718", viga: "#0d0820", vagon: "#1d1236", luzTren: "#ffe3a8", niebla: "209,46,120", reflejo: .5 };
  const DIA = { cielo: ["#b9cdf2", "#d9c9f3", "#ffcfe0", "#ffe6cf"], sol: ["#fff3df", "#ffd9c4"], halo: "255,240,230", torres: ["#d3c3e8", "#b9acd9", "#9c93c6"], filo: "rgba(255,255,255,.5)", ventanas: ["#fff6de", "#dff7ff", "#ffe3f1"], prende: .4,
    neon: ["#ff5f9f", "#22bfe0", "#f5b52e", "#9268ef", "#23c08c"], holo: "50,150,215", lluvia: "rgba(110,120,180,.24)", piso: "#8c86b8", viga: "#8a82b6", vagon: "#f3ecfb", luzTren: "#7a6fb0", niebla: "255,214,226", reflejo: .35 };
  const PISO = .84, VIA = .655;

  function torre(x, a, b, ancho, alto, color, c, r, detalle) {
    x.fillStyle = color;
    x.fillRect(a, b - alto, ancho, alto);
    const corona = r();
    if (corona < .3) x.fillRect(a + ancho * .2, b - alto - ancho * .25, ancho * .6, ancho * .26);
    else if (corona < .55) { x.beginPath(); x.moveTo(a, b - alto + 1); x.lineTo(a + ancho, b - alto - ancho * .45); x.lineTo(a + ancho, b - alto + 1); x.fill(); }
    if (corona > .4 && corona < .8) x.fillRect(a + ancho * .48, b - alto - ancho * .8, Math.max(1.5, ancho * .03), ancho * .85);
    x.fillStyle = c.filo;
    x.fillRect(a, b - alto, Math.max(1, ancho * .02), alto);
    const paso = detalle * 1.9, filas = Math.floor(alto / paso), cols = Math.max(2, Math.floor((ancho - detalle) / (detalle * 1.7)));
    for (let f = 1; f < filas; f++) {
      if (r() < .16) continue;
      const color2 = c.ventanas[r() < .62 ? 0 : r() < .6 ? 1 : 2];
      for (let k = 0; k < cols; k++) if (r() < c.prende) { x.globalAlpha = .28 + r() * .62; x.fillStyle = color2; x.fillRect(a + detalle * .7 + k * detalle * 1.7, b - alto + f * paso, detalle, detalle * .85); }
    }
    x.globalAlpha = 1;
  }

  /** Un cartel vertical u horizontal, con su resplandor. */
  function cartel(texto, color, t, acostado) {
    const letras = [...texto], largo = acostado ? 0 : letras.length * t * 1.12 + t * .7, l = lienzo(t * 5.5 + (acostado ? texto.length * t * .8 : 0), (acostado ? t * 1.7 : largo) + t * 4), x = l.getContext("2d");
    const w = acostado ? l.width - t * 4 : t * 1.6, h = l.height - t * 4;
    x.translate(t * 2, t * 2);
    x.shadowColor = color;
    x.fillStyle = "rgba(10,6,26,.82)";
    x.beginPath(); x.roundRect(0, 0, w, h, t * .2); x.fill();
    x.strokeStyle = x.fillStyle = color;
    x.lineWidth = t * .09;
    x.textAlign = "center";
    x.textBaseline = "middle";
    x.font = `700 ${t}px "Yu Gothic UI", "MS Gothic", Bahnschrift, sans-serif`;
    for (const sombra of [t * 1.3, t * .4]) {
      x.shadowBlur = sombra;
      x.beginPath(); x.roundRect(t * .12, t * .12, w - t * .24, h - t * .24, t * .16); x.stroke();
      if (acostado) x.fillText(texto, w / 2, h * .53); else letras.forEach((s, n) => x.fillText(s, w / 2, t * (.95 + n * 1.12)));
    }
    x.shadowBlur = 0;
    x.fillStyle = "rgba(255,255,255,.62)";
    if (acostado) x.fillText(texto, w / 2, h * .53); else letras.forEach((s, n) => x.fillText(s, w / 2, t * (.95 + n * 1.12)));
    return l;
  }
  // [texto, x, y, tamaño, color, acostado]
  const CARTELES = [["ゲーム", .905, .2, .034, 0], ["ラーメン", .335, .27, .025, 2], ["夜光", .79, .4, .026, 1], ["PLAY", .845, .555, .026, 4, true], ["電脳", .455, .44, .021, 3], ["INSERT COIN", .37, .575, .017, 0, true], ["喫茶", .965, .46, .026, 2], ["24H", .07, .44, .03, 1, true], ["未来", .17, .22, .032, 0]];

  function fondo(x, w, h, c) {
    const r = azar(77), piso = h * PISO;
    degradar(x, 0, 0, w, piso, c.cielo, [0, .32, .66, 1]);
    x.drawImage(brillo(c.halo, 256), w * .6 - h * .6, h * .1, h * 1.2, h * 1.2);
    const g = x.createLinearGradient(0, h * .38, 0, h * .74);
    g.addColorStop(0, c.sol[1]); g.addColorStop(1, c.sol[0]);
    x.fillStyle = g;
    x.save();
    x.beginPath();
    for (let n = 0; n < 12; n++) x.rect(0, h * (.36 + n * .034), w, h * (.032 - n * .0021));  // el sol, cortado en franjas
    x.clip();
    circulo(x, w * .6, h * .57, h * .2);
    x.restore();
    [[.032, .2, .24, .0052], [.05, .2, .3, .0068], [.078, .26, .42, .0088]].forEach(([ancho, minimo, extra, detalle], capa) => {
      for (let a = -.02; a < 1.02;) {
        const an = ancho * (.7 + r() * .8), centro = Math.abs(a + an / 2 - .6), hueco = capa === 2 ? (centro < .3 ? .22 : 1) : capa === 1 ? Math.min(1, .5 + centro * 1.3) : 1;
        torre(x, a * w, piso, an * w, h * (minimo + r() * extra) * hueco, c.torres[capa], c, r, h * detalle);
        a += an + (capa === 2 ? r() * .012 : 0);
      }
      // cada cartel vertical cuelga de su propio edificio
      if (capa === 1) for (const [, a, b, t, , acostado] of CARTELES) if (!acostado) { const an = h * t * 3.1; torre(x, a * w - an * .28, piso, an, piso - h * (b - t * 1.6), c.torres[2], c, r, h * .0062); }
      const n = x.createLinearGradient(0, h * .45, 0, piso);
      n.addColorStop(0, `rgba(${c.niebla},0)`); n.addColorStop(1, `rgba(${c.niebla},${[.3, .22, .08][capa]})`);
      x.fillStyle = n;
      x.fillRect(0, h * .45, w, piso);
    });
    // la vía del tren
    x.fillStyle = c.viga;
    x.fillRect(0, h * VIA, w, h * .016);
    for (let a = .06; a < 1; a += .155) { x.fillRect(a * w, h * VIA, w * .009, piso - h * VIA); x.beginPath(); x.moveTo(a * w - w * .014, h * (VIA + .012)); x.lineTo(a * w + w * .023, h * (VIA + .012)); x.lineTo(a * w + w * .009, h * (VIA + .042)); x.lineTo(a * w, h * (VIA + .042)); x.fill(); }
  }

  /** El piso mojado: la ciudad dada vuelta, en tiras finas y borrosa. */
  function reflejar(x, origen, w, h, c) {
    const piso = h * PISO, alto = h - piso, k = origen.width / w;
    x.fillStyle = c.piso;
    x.fillRect(0, piso, w, alto);
    x.save();
    x.beginPath(); x.rect(0, piso, w, alto); x.clip();
    x.filter = `blur(${Math.max(1, h * .0035)}px)`;
    x.globalAlpha = c.reflejo;
    x.translate(0, piso * 2); x.scale(1, -1);
    x.drawImage(origen, 0, (piso - alto * 2.4) * k, w * k, alto * 2.4 * k, 0, piso - alto, w, alto);
    x.restore();
    const g = x.createLinearGradient(0, piso, 0, h);
    g.addColorStop(0, `rgba(${c.niebla},.28)`); g.addColorStop(.35, `rgba(${c.niebla},0)`);
    x.fillStyle = g;
    x.fillRect(0, piso, w, alto);
  }

  function ballena(x, w, h, s, c) {
    const L = h * .62, cx = w * (.55 + Math.sin(s * .07) * .07), cy = h * (.27 + Math.sin(s * .23) * .022), N = 34, frente = Math.cos(s * .07) >= 0 ? 1 : -1;
    const centro = (u) => [cx + frente * (.5 - u) * L, cy + Math.sin(s * .9 - u * 3.4) * h * .034 * u ** 1.4 + (u > .7 ? -(u - .7) * h * .08 : 0)];
    const radio = (u) => L * (u < .27 ? .15 * Math.sqrt(1 - ((.27 - u) / .27) ** 2.6) : .15 * (1 - (u - .27) / .73) ** 1.35 + .013);
    const linea = (k) => { for (let n = 0; n <= N; n++) { const u = n / N, [a, b] = centro(u); x[n ? "lineTo" : "moveTo"](a, b + radio(u) * k * (k > 0 ? 1.05 : .82)); } };
    const formas = () => {
      x.beginPath();
      linea(-1); linea(-.45); linea(1);
      // la boca y los surcos de la garganta
      const [ba, bb] = centro(.02), [ga, gb] = centro(.23);
      x.moveTo(ba, bb + L * .012); x.quadraticCurveTo(...[centro(.12)[0], centro(.12)[1] + L * .062], ga, gb + L * .03);
      for (const k of [.5, .66, .83]) for (let n = 3; n <= 19; n++) { const u = n / N, [a, b] = centro(u); x[n > 3 ? "lineTo" : "moveTo"](a, b + radio(u) * (k + (n > 14 ? (n - 14) * .03 : 0))); }
      for (let n = 11; n < N; n += 2) { const [a, b] = centro(n / N), t = radio(n / N); x.moveTo(a, b - t * .82); x.quadraticCurveTo(a + frente * t * .3, b, a, b + t * 1.05); }
      const [ca, cb] = centro(1), aleta = Math.sin(s * .9 - 4) * h * .02;
      x.moveTo(ca, cb - L * .012); x.bezierCurveTo(ca - frente * L * .05, cb - L * .03 + aleta, ca - frente * L * .06, cb - L * .12 + aleta, ca - frente * L * .17, cb - L * .135 + aleta); x.quadraticCurveTo(ca - frente * L * .11, cb - L * .05 + aleta, ca - frente * L * .085, cb + aleta * .5); x.quadraticCurveTo(ca - frente * L * .13, cb + L * .02 + aleta, ca - frente * L * .165, cb + L * .085 + aleta); x.bezierCurveTo(ca - frente * L * .07, cb + L * .085 + aleta, ca - frente * L * .05, cb + L * .03, ca, cb + L * .014);
      const [pa, pb] = centro(.34), remo = Math.sin(s * .8) * .35;
      const fin = [pa - frente * L * .2, pb + L * (.25 + remo * .12)];
      x.moveTo(pa + frente * L * .035, pb + L * .085); x.quadraticCurveTo(pa - frente * L * .02, pb + L * (.2 + remo * .08), ...fin); x.quadraticCurveTo(pa - frente * L * .13, pb + L * (.15 + remo * .05), pa - frente * L * .045, pb + L * .085);
      x.moveTo(pa, pb + L * .09); x.quadraticCurveTo(pa - frente * L * .06, pb + L * (.17 + remo * .07), ...fin);
      const [da, db] = centro(.68); x.moveTo(da + frente * L * .03, db - radio(.65) * .82); x.quadraticCurveTo(da - frente * L * .02, db - L * .085, da - frente * L * .045, db - L * .075); x.quadraticCurveTo(da - frente * L * .03, db - L * .05, da - frente * L * .035, db - radio(.71) * .82);
    };
    x.lineJoin = "round";
    for (const [grosor, fuerza] of [[h * .009, .1], [h * .0017, .62]]) { x.lineWidth = grosor; x.strokeStyle = `rgba(${c.holo},${fuerza * (.86 + Math.sin(s * 11) * .05 + Math.sin(s * 1.7) * .09)})`; formas(); x.stroke(); }
    x.fillStyle = `rgba(${c.holo},.09)`;
    x.beginPath(); linea(-1); for (let n = N; n >= 0; n--) { const [a, b] = centro(n / N); x.lineTo(a, b + radio(n / N) * 1.05); } x.fill();
    const [oa, ob] = centro(.215);
    x.fillStyle = `rgba(${c.holo},.95)`;
    circulo(x, oa, ob - L * .008, h * .005);
    for (let n = 0; n < 5; n++) { const k = (s * .16 + n / 5) % 1; x.globalAlpha = (1 - k) * .7; circulo(x, cx + frente * L * (.36 + Math.sin(n * 9 + s) * .02), cy - L * (.12 + k * .16), h * .0032 * (1 + k)); }
    x.globalAlpha = 1;
  }

  function pintar(x, w, h, claro) {
    const c = claro ? DIA : NOCHE, l = lienzo(w, h), y = l.getContext("2d");
    fondo(y, w, h, c);
    CARTELES.forEach(([texto, a, b, t, color, acostado]) => { const k = cartel(texto, c.neon[color], h * t, acostado); y.drawImage(k, a * w - k.width / 2, b * h - h * t * 2); });
    x.drawImage(l, 0, 0);
    ballena(x, w, h, 20, c);
    reflejar(x, l, w, h, c);
  }

  function animar(lugar, claro) {
    const w = innerWidth, h = innerHeight, dpr = Math.min(devicePixelRatio, 1.5), c = claro ? DIA : NOCHE, r = azar(53), piso = h * PISO, via = h * VIA;
    const fijo = lienzo(w * dpr, h * dpr), vivo = lienzo(w, h), muestra = lienzo(96, 64), f = fijo.getContext("2d"), x = vivo.getContext("2d");
    pintar(muestra.getContext("2d"), 96, 64, claro);
    f.scale(dpr, dpr);
    const limpio = lienzo(w, h), y = limpio.getContext("2d"), carteles = CARTELES.map(([texto, a, b, t, color, acostado], n) => ({ l: cartel(texto, c.neon[color], h * t, acostado), x: a * w, y: (b - t * 2) * h, n }));
    fondo(f, w, h, c);
    y.drawImage(fijo, 0, 0, w, h);
    for (const k of carteles) y.drawImage(k.l, k.x - k.l.width / 2, k.y);
    reflejar(f, limpio, w, h, c);
    const luces = [brillo("255,120,150"), brillo("150,235,255")], gotas = Array.from({ length: 150 }, () => ({ x: r() * 1.1, y: r(), v: .95 + r() * .7, t: h * (.014 + r() * .026) }));
    const autos = Array.from({ length: 9 }, (_, n) => ({ y: h * (.14 + r() * .36), v: (.02 + r() * .03) * (n % 2 ? 1 : -1), f: r(), t: h * (.006 + r() * .007) }));
    const ondas = Array.from({ length: 26 }, () => ({ x: r() * w, y: piso + (h - piso) * (.12 + r() * .84), f: r(), v: .7 + r() * .7 }));
    const vagon = h * .165, tren = lienzo(vagon * 5, h * .055), z = tren.getContext("2d");
    for (let n = 0; n < 5; n++) {
      z.fillStyle = c.vagon;
      z.beginPath(); z.roundRect(n * vagon + 1, 0, vagon - 3, tren.height, [n ? 4 : tren.height * .7, n === 4 ? tren.height * .7 : 4, 4, 4]); z.fill();
      z.fillStyle = c.luzTren;
      for (let k = 0; k < 6; k++) z.fillRect(n * vagon + vagon * (.13 + k * .13), tren.height * .22, vagon * .095, tren.height * .34);
      z.fillStyle = c.neon[1];
      z.fillRect(n * vagon + 3, tren.height * .74, vagon - 7, tren.height * .07);
    }

    function cuadro(s) {
      x.clearRect(0, 0, w, h);
      ballena(x, w, h, s, c);
      for (const a of autos) {
        const k = (((a.f + s * a.v) % 1.2) + 1.2) % 1.2 - .1, b = a.y + Math.sin(s * .6 + a.f * 9) * h * .006, atras = a.v > 0 ? -1 : 1;
        const g = x.createLinearGradient(k * w, 0, k * w + atras * a.t * 14, 0);
        g.addColorStop(0, `rgba(${a.v > 0 ? "255,120,150" : "150,235,255"},.6)`); g.addColorStop(1, "rgba(255,255,255,0)");
        x.fillStyle = g;
        x.fillRect(Math.min(k * w, k * w + atras * a.t * 14), b - a.t * .12, a.t * 14, a.t * .24);
        x.drawImage(luces[a.v > 0 ? 0 : 1], k * w - a.t * 1.6, b - a.t * 1.6, a.t * 3.2, a.t * 3.2);
        x.fillStyle = c.torres[2];
        x.beginPath(); x.ellipse(k * w, b, a.t * 1.25, a.t * .38, 0, 0, 7); x.fill();
      }
      for (const k of carteles) {  // dos fallan de vez en cuando, como todo cartel viejo
        const falla = k.n % 4 === 1 && Math.sin(s * 23 + k.n) * Math.sin(s * 3.1 + k.n) > .55;
        x.globalAlpha = falla ? .35 : .93 + Math.sin(s * 2 + k.n * 2) * .07;
        x.drawImage(k.l, k.x - k.l.width / 2, k.y);
      }
      x.globalAlpha = 1;
      const pasa = ((s + 3) % 22) / 9;
      if (pasa < 1) {
        const a = w * 1.05 - pasa * (w * 1.1 + tren.width);
        x.drawImage(tren, a, via - tren.height);
        x.globalAlpha = .22;
        x.save(); x.translate(0, piso * 2 - via + h * .03); x.scale(1, -.7); x.drawImage(tren, a, 0); x.restore();
        x.globalAlpha = 1;
      }
      x.strokeStyle = c.lluvia;
      x.lineWidth = Math.max(1, h * .0015);
      x.beginPath();
      for (const g of gotas) { const k = (g.y + s * g.v) % 1.05, a = (g.x - k * .09) * w, b = k * h; x.moveTo(a, b); x.lineTo(a - g.t * .16, b + g.t); }
      x.stroke();
      for (const o of ondas) { const k = (s * o.v + o.f) % 1; x.globalAlpha = (1 - k) * .8; x.beginPath(); x.ellipse(o.x, o.y, h * .017 * k, h * .005 * k, 0, 0, 7); x.stroke(); }
      x.globalAlpha = 1;
    }
    return { capas: [fijo], arriba: [vivo], cuadros: [muestra], cuadro };
  }

  sumarTema("ciudad", { tono: (claro) => (claro ? [335, .15] : [200, .125]), pintar, animar });
}
