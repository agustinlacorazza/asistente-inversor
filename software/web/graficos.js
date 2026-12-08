/* Gráficos SVG propios, sin librerías. Cada función dibuja dentro de un contenedor y agrega su globo. */
(function () {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const globo = () => document.getElementById("globo");

  function el(nombre, atributos, padre) {
    const nodo = document.createElementNS(NS, nombre);
    for (const k in atributos) nodo.setAttribute(k, atributos[k]);
    if (padre) padre.appendChild(nodo);
    return nodo;
  }
  function texto(padre, x, y, contenido, atributos) {
    const t = el("text", Object.assign({ x, y }, atributos), padre);
    t.textContent = contenido;
    return t;
  }
  function lienzo(caja, alto) {
    caja.textContent = "";
    caja.classList.add("grafico");
    const ancho = Math.max(280, caja.clientWidth || 600);
    return { svg: el("svg", { viewBox: `0 0 ${ancho} ${alto}`, height: alto, role: "img" }, caja), ancho };
  }
  function vacio(caja, mensaje) {
    caja.innerHTML = "";
    const d = document.createElement("div");
    d.className = "vacio";
    d.textContent = mensaje || "Sin datos todavía.";
    caja.appendChild(d);
  }
  function escalas(min, max, cuantas) {
    if (min === max) { min -= 1; max += 1; }
    const bruto = (max - min) / (cuantas || 4);
    const potencia = Math.pow(10, Math.floor(Math.log10(bruto)));
    const paso = [1, 2, 2.5, 5, 10].map(m => m * potencia).find(p => p >= bruto);
    const desde = Math.floor(min / paso) * paso;
    const hasta = Math.ceil(max / paso) * paso;
    const marcas = [];
    for (let v = desde; v <= hasta + paso / 2; v += paso) marcas.push(Math.abs(v) < paso / 1e6 ? 0 : v);
    return { desde, hasta, marcas };
  }
  function mostrar(evento, titulo, filas) {
    const g = globo();
    g.textContent = "";
    const b = document.createElement("b");
    b.textContent = titulo;
    g.appendChild(b);
    for (const f of filas) {
      const d = document.createElement("div");
      const n = document.createElement("span");
      if (f.color) { const i = document.createElement("i"); i.style.background = f.color; n.appendChild(i); }
      n.appendChild(document.createTextNode(f.nombre));
      const v = document.createElement("span");
      v.textContent = f.valor;
      d.append(n, v);
      g.appendChild(d);
    }
    g.hidden = false;
    const r = g.getBoundingClientRect();
    const x = evento.clientX + 14 + r.width > window.innerWidth ? evento.clientX - r.width - 14 : evento.clientX + 14;
    const y = Math.min(evento.clientY + 14, window.innerHeight - r.height - 8);
    g.style.left = `${Math.max(4, x)}px`;
    g.style.top = `${Math.max(4, y)}px`;
  }
  const ocultar = () => { globo().hidden = true; };
  function sobre(nodo, titulo, filas) {
    nodo.addEventListener("pointermove", e => mostrar(e, titulo, filas));
    nodo.addEventListener("pointerleave", ocultar);
  }
  const dia = s => Date.parse(s + "T00:00:00Z");
  const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  const mesCorto = ms => { const d = new Date(ms); return `${MESES[d.getUTCMonth()]} ${String(d.getUTCFullYear()).slice(2)}`; };
  const fechaLarga = ms => { const d = new Date(ms); return `${d.getUTCDate()} ${MESES[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };

  function ejeY(svg, esc, y, x0, x1, formato) {
    for (const v of esc.marcas) {
      el("line", { x1: x0, x2: x1, y1: y(v), y2: y(v), stroke: v === 0 ? "var(--base)" : "var(--grilla)", "stroke-width": 1 }, svg);
      texto(svg, x0 - 7, y(v) + 4, formato(v), { "text-anchor": "end" });
    }
  }

  /* series: [{nombre, color, puntos: [[fecha, valor]], punteada}] */
  function lineas(caja, { series, formato, alto = 240, marcadores = false }) {
    series = series.filter(s => s.puntos && s.puntos.length > 1);
    if (!series.length) return vacio(caja);
    const { svg, ancho } = lienzo(caja, alto);
    const todos = series.flatMap(s => s.puntos);
    const x0 = 58, x1 = ancho - 12, y0 = 8, y1 = alto - 22;
    const tMin = Math.min(...todos.map(p => dia(p[0]))), tMax = Math.max(...todos.map(p => dia(p[0])));
    const esc = escalas(Math.min(...todos.map(p => p[1])), Math.max(...todos.map(p => p[1])));
    const x = t => x0 + (x1 - x0) * (t - tMin) / (tMax - tMin || 1);
    const y = v => y1 - (y1 - y0) * (v - esc.desde) / (esc.hasta - esc.desde);
    ejeY(svg, esc, y, x0, x1, formato);
    const nMarcas = Math.max(2, Math.min(6, Math.floor((x1 - x0) / 110)));
    for (let i = 0; i < nMarcas; i++) {
      const t = tMin + (tMax - tMin) * i / (nMarcas - 1);
      texto(svg, x(t), alto - 6, mesCorto(t), { "text-anchor": i === 0 ? "start" : i === nMarcas - 1 ? "end" : "middle" });
    }
    for (const s of series) {
      el("path", {
        d: s.puntos.map((p, i) => `${i ? "L" : "M"}${x(dia(p[0])).toFixed(1)},${y(p[1]).toFixed(1)}`).join(""),
        fill: "none", stroke: s.color, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round",
        "stroke-dasharray": s.punteada ? "5 4" : "none"
      }, svg);
      if (marcadores) for (const p of s.puntos)
        el("circle", { cx: x(dia(p[0])), cy: y(p[1]), r: 4, fill: s.color, stroke: "var(--superficie)", "stroke-width": 2 }, svg);
    }
    const guia = el("line", { y1: y0, y2: y1, stroke: "var(--base)", "stroke-width": 1, visibility: "hidden" }, svg);
    const marcas = series.map(s => el("circle", { r: 4.5, fill: s.color, stroke: "var(--superficie)", "stroke-width": 2, visibility: "hidden" }, svg));
    const zona = el("rect", { x: x0, y: y0, width: x1 - x0, height: y1 - y0, fill: "transparent" }, svg);
    zona.addEventListener("pointermove", e => {
      const r = svg.getBoundingClientRect();
      const t = tMin + ((e.clientX - r.left) * ancho / r.width - x0) / (x1 - x0) * (tMax - tMin);
      let elegido = null;
      const filas = [];
      series.forEach((s, i) => {
        let mejor = s.puntos[0];
        for (const p of s.puntos) if (Math.abs(dia(p[0]) - t) < Math.abs(dia(mejor[0]) - t)) mejor = p;
        const cerca = Math.abs(dia(mejor[0]) - t) < Math.max(45 * 864e5, (tMax - tMin) / 8);
        marcas[i].setAttribute("visibility", cerca ? "visible" : "hidden");
        if (!cerca) return;
        marcas[i].setAttribute("cx", x(dia(mejor[0])));
        marcas[i].setAttribute("cy", y(mejor[1]));
        if (elegido === null) elegido = dia(mejor[0]);
        filas.push({ nombre: s.nombre, color: s.color, valor: formato(mejor[1], true) });
      });
      if (elegido === null) return ocultar();
      guia.setAttribute("x1", x(elegido));
      guia.setAttribute("x2", x(elegido));
      guia.setAttribute("visibility", "visible");
      mostrar(e, fechaLarga(elegido), filas);
    });
    zona.addEventListener("pointerleave", () => {
      guia.setAttribute("visibility", "hidden");
      marcas.forEach(m => m.setAttribute("visibility", "hidden"));
      ocultar();
    });
  }

  function barraRedondeada(svg, x, y, w, h, color, extremo) {
    const r = Math.min(4, Math.abs(w) / 2, h / 2);
    let d;
    if (extremo === "derecha") d = `M${x},${y}h${w - r}q${r},0 ${r},${r}v${h - 2 * r}q0,${r} ${-r},${r}h${-(w - r)}z`;
    else if (extremo === "izquierda") d = `M${x + w},${y}h${-(w - r)}q${-r},0 ${-r},${r}v${h - 2 * r}q0,${r} ${r},${r}h${w - r}z`;
    else if (extremo === "arriba") d = `M${x},${y + h}v${-(h - r)}q0,${-r} ${r},${-r}h${w - 2 * r}q${r},0 ${r},${r}v${h - r}z`;
    else if (extremo === "abajo") d = `M${x},${y}v${h - r}q0,${r} ${r},${r}h${w - 2 * r}q${r},0 ${r},${-r}v${-(h - r)}z`;
    else d = `M${x},${y}h${w}v${h}h${-w}z`;
    return el("path", { d, fill: color }, svg);
  }

  /* Barras horizontales ordenadas. filas: [{etiqueta, valor, detalle}] */
  function barras(caja, { filas, formato, color = "var(--s1)", colorNegativo = "var(--malo)" }) {
    if (!filas.length) return vacio(caja);
    const paso = 26, alto = filas.length * paso + 6;
    const { svg, ancho } = lienzo(caja, alto);
    const izquierda = Math.min(ancho * 0.42, 18 + 6.6 * Math.max(...filas.map(f => f.etiqueta.length)));
    const min = Math.min(0, ...filas.map(f => f.valor)), max = Math.max(0, ...filas.map(f => f.valor));
    const x0 = izquierda + (min < 0 ? 52 : 0), x1 = ancho - 58;
    const x = v => x0 + (x1 - x0) * (v - min) / (max - min || 1);
    filas.forEach((f, i) => {
      const y = i * paso + 4;
      const positivo = f.valor >= 0;
      const w = Math.max(1, Math.abs(x(f.valor) - x(0)));
      const barra = barraRedondeada(svg, positivo ? x(0) : x(0) - w, y, w, 16, positivo ? color : colorNegativo, positivo ? "derecha" : "izquierda");
      texto(svg, izquierda - 8, y + 12, f.etiqueta, { "text-anchor": "end" });
      texto(svg, positivo ? x(f.valor) + 6 : x(f.valor) - 6, y + 12, formato(f.valor), { "text-anchor": positivo ? "start" : "end", class: "fuerte" });
      const zona = el("rect", { x: 0, y: y - 4, width: ancho, height: paso, fill: "transparent" }, svg);
      sobre(zona, f.etiqueta, [{ nombre: f.detalle || "Valor", valor: formato(f.valor), color: positivo ? color : colorNegativo }]);
      zona.addEventListener("pointerenter", () => barra.setAttribute("opacity", .8));
      zona.addEventListener("pointerleave", () => barra.setAttribute("opacity", 1));
    });
    el("line", { x1: x(0), x2: x(0), y1: 0, y2: alto, stroke: "var(--base)" }, svg);
  }

  /* Columnas, opcionalmente apiladas. filas: [{etiqueta, partes: [valor]}]; series: [{nombre, color}] */
  function columnas(caja, { filas, series, formato, alto = 220 }) {
    if (!filas.length) return vacio(caja);
    const { svg, ancho } = lienzo(caja, alto);
    const x0 = 52, x1 = ancho - 8, y0 = 8, y1 = alto - 22;
    const totales = filas.map(f => f.partes.reduce((a, b) => a + b, 0));
    const esc = escalas(Math.min(0, ...totales), Math.max(0, ...totales));
    const y = v => y1 - (y1 - y0) * (v - esc.desde) / (esc.hasta - esc.desde);
    ejeY(svg, esc, y, x0, x1, formato);
    const paso = (x1 - x0) / filas.length;
    const grosor = Math.max(2, Math.min(24, paso - 2));
    const cada = Math.max(1, Math.ceil(filas.length / Math.max(1, Math.floor((x1 - x0) / 62))));
    filas.forEach((f, i) => {
      const x = x0 + i * paso + (paso - grosor) / 2;
      let base = 0;
      const ultima = f.partes.reduce((u, v, j) => (v ? j : u), 0);
      f.partes.forEach((v, j) => {
        if (!v) return;
        const arriba = y(Math.max(base, base + v)), abajo = y(Math.min(base, base + v));
        const hueco = base !== 0 ? 2 : 0;
        barraRedondeada(svg, x, arriba, grosor, Math.max(1, abajo - arriba - hueco), series[j].color, j === ultima ? (v >= 0 ? "arriba" : "abajo") : "");
        base += v;
      });
      if (i % cada === 0) texto(svg, x + grosor / 2, alto - 6, f.etiqueta, { "text-anchor": "middle" });
      const zona = el("rect", { x: x0 + i * paso, y: y0, width: paso, height: y1 - y0, fill: "transparent" }, svg);
      sobre(zona, f.titulo || f.etiqueta, series.map((s, j) => ({ nombre: s.nombre, color: s.color, valor: formato(f.partes[j] || 0, true) })));
    });
  }

  /* puntos: [{x, y, etiqueta, color, detalle: [{nombre, valor}]}] */
  function dispersion(caja, { puntos, formatoX, formatoY, tituloX, alto = 300 }) {
    if (!puntos.length) return vacio(caja);
    const { svg, ancho } = lienzo(caja, alto);
    const x0 = 52, x1 = ancho - 24, y0 = 12, y1 = alto - 36;
    const ex = escalas(0, Math.max(...puntos.map(p => p.x)), 6);
    const ey = escalas(Math.min(...puntos.map(p => p.y)) * 0.95, Math.max(...puntos.map(p => p.y)) * 1.03);
    const x = v => x0 + (x1 - x0) * (v - ex.desde) / (ex.hasta - ex.desde);
    const y = v => y1 - (y1 - y0) * (v - ey.desde) / (ey.hasta - ey.desde);
    ejeY(svg, ey, y, x0, x1, formatoY);
    for (const v of ex.marcas) texto(svg, x(v), y1 + 16, formatoX(v), { "text-anchor": "middle" });
    texto(svg, (x0 + x1) / 2, alto - 4, tituloX, { "text-anchor": "middle" });
    const ocupados = [];
    for (const p of [...puntos].sort((a, b) => b.y - a.y)) {
      const cx = x(p.x), cy = y(p.y);
      el("circle", { cx, cy, r: 5.5, fill: p.color, stroke: "var(--superficie)", "stroke-width": 2 }, svg);
      const opciones = [[9, 4, "start"], [-9, 4, "end"], [0, -10, "middle"], [0, 18, "middle"]];
      for (const [dx, dy, ancla] of opciones) {
        const w = p.etiqueta.length * 7;
        const izq = cx + dx - (ancla === "end" ? w : ancla === "middle" ? w / 2 : 0);
        const caja2 = [izq, cy + dy - 10, izq + w, cy + dy + 2];
        const choca = ocupados.some(o => caja2[0] < o[2] && caja2[2] > o[0] && caja2[1] < o[3] && caja2[3] > o[1])
          || puntos.some(q => q !== p && x(q.x) > caja2[0] - 5 && x(q.x) < caja2[2] + 5 && y(q.y) > caja2[1] - 4 && y(q.y) < caja2[3] + 4);
        if (!choca && caja2[2] <= ancho) {
          texto(svg, cx + dx, cy + dy, p.etiqueta, { "text-anchor": ancla, class: "fuerte" });
          ocupados.push(caja2);
          break;
        }
      }
      const zona = el("circle", { cx, cy, r: 13, fill: "transparent" }, svg);
      sobre(zona, p.etiqueta, p.detalle);
    }
  }

  /* Abanico de escenarios: banda 10-90, mediana y total aportado. */
  function abanico(caja, { meses, p10, p50, p90, aportado, formato, meta, alto = 300 }) {
    const { svg, ancho } = lienzo(caja, alto);
    const x0 = 62, x1 = ancho - 62, y0 = 10, y1 = alto - 24;
    const n = meses.length - 1;
    const esc = escalas(0, Math.max(p90[n], aportado[n], meta || 0));
    const x = i => x0 + (x1 - x0) * i / n;
    const y = v => y1 - (y1 - y0) * (v - esc.desde) / (esc.hasta - esc.desde);
    ejeY(svg, esc, y, x0, x1, formato);
    const anios = n / 12;
    const cada = Math.max(1, Math.ceil(anios / Math.max(2, Math.floor((x1 - x0) / 60))));
    for (let a = 0; a <= anios; a += cada) texto(svg, x(a * 12), alto - 6, a === 0 ? "hoy" : `${a} a`, { "text-anchor": "middle" });
    const camino = v => v.map((q, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(q).toFixed(1)}`).join("");
    el("path", { d: camino(p90) + p10.map((q, i) => [i, q]).reverse().map(([i, q]) => `L${x(i).toFixed(1)},${y(q).toFixed(1)}`).join("") + "Z", fill: "var(--s1)", opacity: .14 }, svg);
    el("path", { d: camino(aportado), fill: "none", stroke: "var(--suave)", "stroke-width": 2, "stroke-dasharray": "5 4" }, svg);
    el("path", { d: camino(p50), fill: "none", stroke: "var(--s1)", "stroke-width": 2, "stroke-linejoin": "round" }, svg);
    if (meta) {
      el("line", { x1: x0, x2: x1, y1: y(meta), y2: y(meta), stroke: "var(--s2)", "stroke-width": 2 }, svg);
      texto(svg, x0 + 6, y(meta) - 5, "meta", { class: "fuerte" });
    }
    const finales = [["90", p90[n]], ["medio", p50[n]], ["10", p10[n]]];
    let anterior = -99;
    for (const [, v] of finales) {
      const yy = Math.max(y(v) + 4, anterior + 13);
      texto(svg, x1 + 6, yy, formato(v), { class: "fuerte" });
      anterior = yy;
    }
    const guia = el("line", { y1: y0, y2: y1, stroke: "var(--base)", visibility: "hidden" }, svg);
    const zona = el("rect", { x: x0, y: y0, width: x1 - x0, height: y1 - y0, fill: "transparent" }, svg);
    zona.addEventListener("pointermove", e => {
      const r = svg.getBoundingClientRect();
      const i = Math.max(0, Math.min(n, Math.round(((e.clientX - r.left) * ancho / r.width - x0) / (x1 - x0) * n)));
      guia.setAttribute("x1", x(i));
      guia.setAttribute("x2", x(i));
      guia.setAttribute("visibility", "visible");
      mostrar(e, i ? `Mes ${i} (${(i / 12).toFixed(1).replace(".", ",")} años)` : "Hoy", [
        { nombre: "Escenario bueno", valor: formato(p90[i], true) },
        { nombre: "Escenario medio", valor: formato(p50[i], true), color: "var(--s1)" },
        { nombre: "Escenario malo", valor: formato(p10[i], true) },
        { nombre: "Aportado", valor: formato(aportado[i], true), color: "var(--suave)" }
      ]);
    });
    zona.addEventListener("pointerleave", () => { guia.setAttribute("visibility", "hidden"); ocultar(); });
  }

  function chispa(caja, puntos) {
    caja.textContent = "";
    if (!puntos || puntos.length < 2) return;
    const ancho = 200, alto = 36;
    const svg = el("svg", { viewBox: `0 0 ${ancho} ${alto}`, preserveAspectRatio: "none", height: alto, "aria-hidden": "true" }, caja);
    const v = puntos.map(p => p[1]);
    const min = Math.min(...v), max = Math.max(...v);
    const x = i => 2 + (ancho - 4) * i / (v.length - 1);
    const y = q => alto - 3 - (alto - 6) * (q - min) / (max - min || 1);
    el("path", { d: v.map((q, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(q).toFixed(1)}`).join(""), fill: "none", stroke: "var(--s1)", "stroke-width": 1.8, "vector-effect": "non-scaling-stroke" }, svg);
  }

  /* Posición horizontal del puntero en coordenadas del dibujo. */
  const enDibujo = (svg, e, ancho, alto) => {
    const r = svg.getBoundingClientRect();
    return [(e.clientX - r.left) * ancho / r.width, (e.clientY - r.top) * alto / r.height];
  };

  /* Frontera: rendimiento esperado contra pérdida en el peor 5%.
     puntos: [{x, y, detalle}] ordenados por x; elegido: {x, y, detalle}; referencias: [{x, y, etiqueta, detalle}] */
  function frontera(caja, { puntos, elegido, referencias, tope, formato, tituloX, alto = 300 }) {
    if (!puntos.length) return vacio(caja);
    const { svg, ancho } = lienzo(caja, alto);
    const x0 = 52, x1 = ancho - 20, y0 = 14, y1 = alto - 38;
    const todos = [...puntos, ...referencias, ...(elegido ? [elegido] : [])];
    const xs = todos.map(p => p.x).concat(tope === null || tope === undefined ? [] : [tope]);
    const ex = escalas(Math.min(...xs), Math.max(...xs), Math.max(2, Math.min(6, Math.floor(ancho / 110))));
    const ey = escalas(Math.min(...todos.map(p => p.y)), Math.max(...todos.map(p => p.y)));
    const x = v => x0 + (x1 - x0) * (v - ex.desde) / (ex.hasta - ex.desde);
    const y = v => y1 - (y1 - y0) * (v - ey.desde) / (ey.hasta - ey.desde);
    ejeY(svg, ey, y, x0, x1, formato);
    for (const v of ex.marcas) texto(svg, x(v), y1 + 16, formato(v), { "text-anchor": "middle" });
    texto(svg, (x0 + x1) / 2, alto - 4, tituloX, { "text-anchor": "middle" });
    if (tope !== null && tope !== undefined) {
      el("line", { x1: x(tope), x2: x(tope), y1: y0, y2: y1, stroke: "var(--suave)", "stroke-width": 1, "stroke-dasharray": "4 4" }, svg);
      texto(svg, x(tope), y0 - 3, "tope", { "text-anchor": x(tope) > x1 - 20 ? "end" : "middle" });
    }
    el("path", {
      d: puntos.map((p, i) => `${i ? "L" : "M"}${x(p.x).toFixed(1)},${y(p.y).toFixed(1)}`).join(""),
      fill: "none", stroke: "var(--s1)", "stroke-width": 2, "stroke-linejoin": "round"
    }, svg);
    for (const p of referencias) el("rect", { x: x(p.x) - 5, y: y(p.y) - 5, width: 10, height: 10, fill: "var(--superficie)", stroke: "var(--suave)", "stroke-width": 2 }, svg);
    if (elegido) el("circle", { cx: x(elegido.x), cy: y(elegido.y), r: 7, fill: "var(--s2)", stroke: "var(--superficie)", "stroke-width": 2 }, svg);
    for (const p of referencias) {  // los rótulos van encima, con borde del color del fondo
      const derecha = x(p.x) < x1 - 130;
      texto(svg, x(p.x) + (derecha ? 10 : -10), y(p.y) + 17, p.etiqueta, { "text-anchor": derecha ? "start" : "end", class: "halo" });
    }
    const marca = el("circle", { r: 4.5, fill: "var(--s1)", stroke: "var(--superficie)", "stroke-width": 2, visibility: "hidden" }, svg);
    const zona = el("rect", { x: x0, y: y0, width: x1 - x0, height: y1 - y0, fill: "transparent" }, svg);
    const candidatos = [...(elegido ? [elegido] : []), ...referencias, ...puntos];
    zona.addEventListener("pointermove", e => {
      const [px, py] = enDibujo(svg, e, ancho, alto);
      const distancia = p => (x(p.x) - px) ** 2 + (y(p.y) - py) ** 2;
      const p = candidatos.reduce((a, b) => (distancia(b) < distancia(a) ? b : a));
      marca.setAttribute("cx", x(p.x));
      marca.setAttribute("cy", y(p.y));
      marca.setAttribute("visibility", "visible");
      mostrar(e, p.etiqueta || "Reparto de la frontera", p.detalle);
    });
    zona.addEventListener("pointerleave", () => { marca.setAttribute("visibility", "hidden"); ocultar(); });
  }

  /* Abanico de un plan corto: valor de lo puesto, mes a mes. etiquetas: ["hoy", "1 mes", …] */
  function abanicoPlan(caja, { etiquetas, p10, p50, p90, base, formato, alto = 300 }) {
    const { svg, ancho } = lienzo(caja, alto);
    const x0 = 66, x1 = ancho - 70, y0 = 10, y1 = alto - 24;
    const n = etiquetas.length - 1;
    const esc = escalas(Math.min(base, ...p10), Math.max(base, ...p90));
    const x = i => x0 + (x1 - x0) * i / n;
    const y = v => y1 - (y1 - y0) * (v - esc.desde) / (esc.hasta - esc.desde);
    ejeY(svg, esc, y, x0, x1, formato);
    etiquetas.forEach((t, i) => texto(svg, x(i), alto - 6, t, { "text-anchor": "middle" }));
    const camino = v => v.map((q, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(q).toFixed(1)}`).join("");
    el("path", { d: camino(p90) + p10.map((q, i) => [i, q]).reverse().map(([i, q]) => `L${x(i).toFixed(1)},${y(q).toFixed(1)}`).join("") + "Z", fill: "var(--s1)", opacity: .14 }, svg);
    el("line", { x1: x0, x2: x1, y1: y(base), y2: y(base), stroke: "var(--suave)", "stroke-width": 2, "stroke-dasharray": "5 4" }, svg);
    el("path", { d: camino(p50), fill: "none", stroke: "var(--s1)", "stroke-width": 2, "stroke-linejoin": "round" }, svg);
    let anterior = -99;
    for (const v of [p90[n], p50[n], p10[n]]) {
      const yy = Math.max(y(v) + 4, anterior + 13);
      texto(svg, x1 + 6, yy, formato(v), { class: "fuerte" });
      anterior = yy;
    }
    const guia = el("line", { y1: y0, y2: y1, stroke: "var(--base)", visibility: "hidden" }, svg);
    const zona = el("rect", { x: x0, y: y0, width: x1 - x0, height: y1 - y0, fill: "transparent" }, svg);
    zona.addEventListener("pointermove", e => {
      const i = Math.max(0, Math.min(n, Math.round((enDibujo(svg, e, ancho, alto)[0] - x0) / (x1 - x0) * n)));
      guia.setAttribute("x1", x(i));
      guia.setAttribute("x2", x(i));
      guia.setAttribute("visibility", "visible");
      mostrar(e, etiquetas[i], [
        { nombre: "Bueno (1 de 10 queda arriba)", valor: formato(p90[i], true) },
        { nombre: "Medio", valor: formato(p50[i], true), color: "var(--s1)" },
        { nombre: "Malo (1 de 10 queda abajo)", valor: formato(p10[i], true) },
        { nombre: "Lo que pusiste", valor: formato(base, true), color: "var(--suave)" }
      ]);
    });
    zona.addEventListener("pointerleave", () => { guia.setAttribute("visibility", "hidden"); ocultar(); });
  }

  window.G = { lineas, barras, columnas, dispersion, abanico, chispa, vacio, ocultar, frontera, abanicoPlan };
})();
