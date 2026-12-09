(function () {
  "use strict";

  /* ---------- utilidades ---------- */
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => [...(r || document).querySelectorAll(s)];
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const nf = (d) => new Intl.NumberFormat("es-AR", { minimumFractionDigits: d, maximumFractionDigits: d });
  const num = (x, d = 0) => x === null || x === undefined || Number.isNaN(x) ? "s/d" : nf(d).format(x);
  const pct = (x, signo = false, d = 1) => x === null || x === undefined ? "s/d" : `${signo && x > 0 ? "+" : ""}${num(x * 100, d)}%`;
  const pesos = x => x === null || x === undefined ? "s/d" : `$${num(x)}`;
  const usd = (x, d = 0) => x === null || x === undefined ? "s/d" : `US$${num(x, d)}`;
  const corto = (x) => Math.abs(x) >= 1e6 ? `${num(x / 1e6, Math.abs(x) >= 1e7 ? 0 : 1)} M` : Math.abs(x) >= 1e4 ? `${num(x / 1e3)} mil` : num(x, Math.abs(x) < 10 && x % 1 ? 1 : 0);
  const fecha = s => s ? s.slice(0, 10).split("-").reverse().join("/") : "s/d";
  const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
  const mesLargo = s => `${MESES[Number(s.slice(5, 7)) - 1]} de ${s.slice(0, 4)}`;

  const CLASES = {
    mercado_amplio: ["Mercado amplio", "var(--s1)", false], tecnologia_ia: ["Tecnología e IA", "var(--s2)", false],
    energia: ["Energía", "var(--s3)", false], refugio: ["Refugio", "var(--s4)", true],
    bonos_usd: ["Bonos en dólares", "var(--s5)", false], pesos: ["Pesos", "var(--s6)", false]
  };
  const punto = c => `<span class="punto" style="background:${CLASES[c] ? CLASES[c][1] : "var(--base)"}"></span>`;
  const chip = (clase, texto) => `<span class="chip ${clase}">${esc(texto)}</span>`;
  const SENALES = { mejora: ["bueno", "▲ mejora"], empeora: ["malo", "▼ empeora"], estable: ["", "● estable"] };
  const senal = s => s ? chip(SENALES[s][0], SENALES[s][1]) : `<span class="suave">—</span>`;

  let D = null;          // informe actual
  let vista = {};        // estado de la interfaz que sobrevive a un redibujo
  let pendientes = [];   // gráficos a dibujar cuando el HTML ya está en pantalla

  /* ---------- piezas ---------- */
  function tarjeta(titulo, cuerpo, fuente) {
    return `<section class="tarjeta"><header><h2>${esc(titulo)}</h2>${fuente ? `<span class="fuente">${esc(fuente)}</span>` : ""}</header>${cuerpo}</section>`;
  }
  function grafico(dibujar, clase = "") {
    const id = `g${pendientes.length}`;
    pendientes.push([id, dibujar]);
    return `<div id="${id}" class="${clase}"></div>`;
  }
  function leyenda(series, cuadro) {
    return `<div class="leyenda">${series.map(s => `<span><i class="${cuadro ? "cuadro" : ""}" style="background:${s.color}"></i>${esc(s.nombre)}</span>`).join("")}</div>`;
  }
  /* columnas: [{t: título, v: valor para ordenar, h: html de la celda, texto, largo, estilo}] */
  function tabla(id, columnas, filas) {
    const orden = vista[`orden:${id}`];
    let lista = filas;
    if (orden && columnas[orden.i]?.v) {
      const v = columnas[orden.i].v;
      lista = [...filas].sort((a, b) => {
        const x = v(a), y = v(b);
        if (x === null || x === undefined) return 1;
        if (y === null || y === undefined) return -1;
        return (typeof x === "string" ? x.localeCompare(y) : x - y) * orden.dir;
      });
    }
    const cab = columnas.map((c, i) => `<th class="${c.texto || c.largo ? "texto" : ""}" ${c.v ? `data-orden="${id}:${i}" tabindex="0"` : ""} ${orden && orden.i === i ? `aria-sort="${orden.dir > 0 ? "ascending" : "descending"}"` : ""}>${esc(c.t)}</th>`).join("");
    const cuerpo = lista.map(f => `<tr>${columnas.map(c => `<td class="${c.largo ? "largo" : c.texto ? "texto" : ""}" ${c.estilo ? `style="${c.estilo(f)}"` : ""}>${c.h(f)}</td>`).join("")}</tr>`).join("");
    return `<div class="tabla-caja"><table><thead><tr>${cab}</tr></thead><tbody>${cuerpo || `<tr><td colspan="${columnas.length}" class="texto suave">Sin datos.</td></tr>`}</tbody></table></div>`;
  }
  const calor = (campo, escala) => f => {
    const v = f[campo];
    if (v === null || v === undefined) return "";
    const fuerza = Math.round(Math.min(1, Math.abs(v) / escala) * 38);
    return `background:color-mix(in srgb, ${v >= 0 ? "var(--s1)" : "#ec4647"} ${fuerza}%, transparent)`;
  };

  function datosEnTabla(series, formato) {
    const fechas = [...new Set(series.flatMap(s => s.puntos.map(p => p[0])))].sort().reverse();
    const mapas = series.map(s => new Map(s.puntos));
    const filas = fechas.slice(0, 60);
    return `<details><summary>Ver tabla</summary><div class="tabla-caja"><table><thead><tr><th class="texto">Fecha</th>${series.map(s => `<th>${esc(s.nombre)}</th>`).join("")}</tr></thead><tbody>${filas.map(d => `<tr><td class="texto">${fecha(d)}</td>${mapas.map(m => `<td>${m.has(d) ? formato(m.get(d), true) : "—"}</td>`).join("")}</tr>`).join("")}</tbody></table></div></details>`;
  }

  /* Gráfico de líneas en tarjeta, con selector de plazo común a la página. */
  const PLAZOS = { "6m": 183, "1a": 366, "3a": 1097, "5a": 1830 };
  function tarjetaLineas(titulo, series, formato, fuente, { base100 = false, nota = "", alto } = {}) {
    const dias = PLAZOS[vista.plazo || "1a"];
    const desde = new Date(Date.parse(D.fecha) - dias * 864e5).toISOString().slice(0, 10);
    const listas = series.map(s => {
      let puntos = (D.series[s.clave] || []).filter(p => p[0] >= desde);
      if (base100 && puntos.length) { const inicio = puntos[0][1]; puntos = puntos.map(p => [p[0], p[1] / inicio * 100]); }
      return { ...s, puntos };
    });
    return tarjeta(titulo,
      (listas.length > 1 ? leyenda(listas) : "") +
      grafico(c => G.lineas(c, { series: listas, formato, alto })) +
      (nota ? `<p class="nota">${esc(nota)}</p>` : "") +
      datosEnTabla(listas, formato), fuente);
  }
  const selectorPlazo = () => `<div style="margin-bottom:12px"><span class="pestanas" role="group" aria-label="Plazo de los gráficos">${Object.keys(PLAZOS).map(p => `<button type="button" data-plazo="${p}" aria-pressed="${(vista.plazo || "1a") === p}">${p.replace("m", " meses").replace(/(\d)a/, "$1 año" + (p === "1a" ? "" : "s"))}</button>`).join("")}</span></div>`;

  function mosaico(f, serie) {
    const formatos = {
      pct100: v => `${num(v, 1)}%`, pesos: v => pesos(v), pb: v => num(v), usd: v => `US$${corto(v)}`,
      usd2: v => usd(v, 2), num: v => num(v, 1)
    };
    const cambio = v => v === null ? "s/d" : f.tipo === "rel" ? pct(v, true) : `${v > 0 ? "+" : ""}${num(v, f.formato === "pb" ? 0 : 1)}${f.formato === "pct100" ? " pp" : ""}`;
    let tono = "neutro";
    if (f.mejora && f.mes) tono = (f.mes > 0) === (f.mejora === "sube") ? "bueno" : "malo";
    const flecha = !f.mes ? "" : f.mes > 0 ? "▲ " : "▼ ";
    return `<div class="tarjeta mosaico"><div class="etiqueta">${esc(f.nombre)}</div><div class="valor">${formatos[f.formato](f.valor)}</div>
      <div class="delta ${tono}">${flecha}${cambio(f.mes)} en 1 mes</div><div class="delta neutro">${cambio(f.anio)} en 1 año · al ${fecha(f.fecha)}</div>
      ${serie ? grafico(c => G.chispa(c, (D.series[serie] || []).slice(-53))) : ""}</div>`;
  }
  const indicador = (region, clave) => D.tablero[region].find(f => f.clave === clave);
  function mosaicos(lista) {
    return `<div class="rejilla cuatro">${lista.map(([r, c, s]) => { const f = indicador(r, c); return f ? mosaico(f, s) : ""; }).join("")}</div>`;
  }

  function alertas() {
    let h = "";
    if (D.criticos.length) h += `<div class="alerta critica" role="alert"><b>✕ No se generó recomendación: faltan datos críticos.</b><ul>${D.criticos.map(a => `<li>${esc(a)}</li>`).join("")}</ul></div>`;
    if (D.avisos.length) h += `<div class="alerta"><b>⚠ ${D.avisos.length} aviso${D.avisos.length > 1 ? "s" : ""} sobre los datos</b><ul>${D.avisos.slice(0, 4).map(a => `<li>${esc(a)}</li>`).join("")}${D.avisos.length > 4 ? `<li><a href="#sistema">Ver todos</a></li>` : ""}</ul></div>`;
    return h;
  }
  const lista = items => items && items.length ? `<ul>${items.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : `<p class="suave">Nada para señalar.</p>`;
  const enlace = (u, titulo) => /^https?:\/\//i.test(u) ? `<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(titulo || u.replace(/^https?:\/\/(www\.)?/, "").slice(0, 70))}</a>` : esc(u);

  /* ---------- páginas ---------- */
  const planes = Planes.crear({
    esc, num, pct, fecha, mesLargo, tarjeta, tabla, grafico, leyenda, chip,
    datos: () => D, enviar: (ruta, cuerpo) => enviar(ruta, cuerpo), dibujar: () => dibujar(),
    seguir: (titulo, error) => seguir(titulo, error), despues: f => pendientes.push(["contenido", f])
  });

  function paginaMes() {
    const R = D.recomendacion;
    let h = alertas();
    if (D.perfil.es_ejemplo) h += `<div class="alerta"><b>Estás viendo un perfil de ejemplo.</b> El aporte y el reparto no son los tuyos: pon los tuyos en <code>software/datos/perfil_usuario.json</code> y vuelve a generar el informe (ver <a href="#sistema">Datos y perfil</a>).</div>`;
    const aprobada = D.aprobada ? chip("bueno", `✓ Aprobada el ${fecha(D.aprobada)}`) : `<button class="boton" type="button" id="aprobar">Marcar como revisada</button>`;
    const acciones = `${R.filas.length ? aprobada : ""}${D.archivos ? `<a class="boton" href="/informes/${esc(D.archivos)}.html" target="_blank">Informe para imprimir</a>` : ""}`;
    // Con los planes calculados, el inicio es interactivo; sin ellos, la vista fija del informe.
    if (planes.listo() && R.filas.length) h += planes.inicio(acciones);
    else h += vistaFija(R, acciones);

    h += tarjeta("En resumen", lista(D.resumen));
    h += mosaicos([["argentina", "ccl", "ccl"], ["argentina", "riesgo", "riesgo"], ["mundo", "sp500", "spy"], ["mundo", "wti", "wti"]]);

    if (D.ia && D.ia.texto) {
      const t = D.ia.texto;
      h += `<div class="rejilla dos">${tarjeta("Lectura de la IA", lista(t.resumen) + "<h3>Por qué esta cartera</h3>" + lista(t.por_que), [D.ia.proveedor, D.ia.modelo].filter(Boolean).join(" · "))}
        ${tarjeta("Qué vigilar", lista(t.que_vigilar) + (D.ia.objeciones.length ? "<h3>Objeciones del revisor de riesgo</h3>" + lista(D.ia.objeciones) : "") + (D.ia.fuentes.length ? `<h3>Fuentes consultadas</h3><ul>${D.ia.fuentes.map(u => `<li>${enlace(u, (D.ia.titulos || {})[u])}</li>`).join("")}</ul>` : ""), `Costo estimado ${usd(D.ia.costo, 2)}`)}</div>`;
    }
    if (R.filas.length) {
      h += `<div class="rejilla dos">${tarjeta("Por qué el plan de largo plazo", lista(R.explicacion))}${tarjeta("Riesgos del plan de largo plazo", lista(R.riesgos))}</div>`;
      h += `<div class="rejilla dos">${tarjeta("Cambios contra el mes anterior", lista(R.cambios))}${tarjeta("Límites que actuaron", lista(R.recortes))}</div>`;
    }
    return h;
  }

  function vistaFija(R, acciones) {
    let h = `<section class="tarjeta"><div class="heroe"><div><p class="suave">Tu aporte de ${mesLargo(D.fecha).split(" de ")[0]}</p><div class="cifra">${pesos(R.aporte)}</div>
      <p class="suave">≈ ${usd(R.aporte / D.ccl)} al CCL de ${pesos(D.ccl)}</p></div>
      <div class="acciones">${acciones}</div></div>`;
    if (R.filas.length) {
      const partes = R.clases.filter(c => c.peso > 0);
      h += `<div class="segmentada" role="img" aria-label="${esc(partes.map(c => `${c.nombre} ${num(c.peso)}%`).join(", "))}">${partes.map(c => `<span class="${CLASES[c.clase][2] ? "oscuro" : ""}" style="flex:${c.peso} 1 0;background:${CLASES[c.clase][1]}" data-globo="${esc(c.nombre)}|${num(c.peso, 1)}% (perfil ${num(c.estrategico)}%)">${c.peso >= 8 ? num(c.peso) + "%" : ""}</span>`).join("")}</div>`;
      h += leyenda(partes.map(c => ({ nombre: c.peso >= 8 ? c.nombre : `${c.nombre} ${num(c.peso)}%`, color: CLASES[c.clase][1] })), true);
    }
    h += `</section>`;

    if (R.filas.length) {
      const compra = Object.fromEntries(R.compras.map(c => [c.ticker, c]));
      h += tarjeta("Qué comprar este mes", tabla("compras", [
        { t: "Instrumento", texto: true, v: f => f.ticker, h: f => `${punto(f.clase)}<b>${f.ticker === "LIQUIDEZ" ? "Caución / money market" : esc(f.ticker)}</b>` },
        { t: "Peso", v: f => f.peso, h: f => `${num(f.peso, 1)}%` },
        { t: "Cantidad", h: f => compra[f.ticker]?.cantidad === null ? "—" : num(compra[f.ticker]?.cantidad) },
        { t: "Precio aprox.", h: f => compra[f.ticker]?.precio ? `$${num(compra[f.ticker].precio, 2)}` : "—" },
        { t: "Monto", v: f => compra[f.ticker]?.monto, h: f => pesos(compra[f.ticker]?.monto) },
        { t: "Motivo", largo: true, h: f => esc(f.motivo) + (compra[f.ticker]?.nota ? `<br><span class="delta malo">${esc(compra[f.ticker].nota)}</span>` : "") }
      ], R.filas) + `<p class="nota">Cantidades para CEDEARs en unidades; bonos y letras en nominales. Lo que sobra del redondeo queda en liquidez. Los precios son de referencia: confírmalos en tu broker antes de operar.</p>`, "Precios: data912, ArgentinaDatos");
    }

    if (R.filas.length && !planes.listo()) h += tarjeta("Planes a 3 y 6 meses", `${planes.motivo() ? `<div class="alerta">${esc(planes.motivo())}</div>` : ""}<p>Para ver distintos niveles de riesgo y plazos, y probar otros montos, arma los planes con los datos ya descargados. No tiene costo.</p>
      <p style="margin-top:12px"><button type="button" class="boton" id="generar-planes">Armar los planes</button></p>`);
    return h;
  }

  function narrativa(region) {
    const periodo = vista.periodo || "ultimo_mes";
    const s = D.situacion[region];
    const ia = D.ia?.texto;
    const textoIA = ia ? ia[`${region === "argentina" ? "argentina" : "mundo"}_${periodo === "ultimo_mes" ? "mes" : "anio"}`] : "";
    return `<section class="tarjeta"><header><h2>Qué pasó</h2><span class="pestanas">${[["ultimo_mes", "Último mes"], ["ultimo_anio", "Último año"]].map(([k, n]) => `<button type="button" data-periodo="${k}" aria-pressed="${periodo === k}">${n}</button>`).join("")}</span></header>
      ${s[periodo].map(p => `<p><b>${esc(p.titulo)}.</b> ${esc(p.texto)}</p>`).join("")}
      ${textoIA ? `<h3>Contexto (IA)</h3><p>${esc(textoIA)}</p>` : ""}</section>`;
  }
  function tablaSenales(region) {
    return tarjeta("Señales", tabla(`senales-${region}`, [
      { t: "Indicador", texto: true, h: f => esc(f.nombre) }, { t: "Valor", h: f => esc(f.valor) },
      { t: "1 mes", h: f => esc(f.mes) }, { t: "", h: f => senal(f.senal) },
      { t: "1 año", h: f => esc(f.anio) }, { t: "", h: f => senal(f.senal_anio) }
    ], D.situacion[region].senales) + `<p class="nota">“Mejora” o “empeora” solo aparece donde subir o bajar tiene una lectura clara.</p>`);
  }

  const fPesos = v => `$${corto(v)}`, fNum = v => corto(v), fPct = v => `${num(v, 1)}%`, fUsd = (v, d) => `US$${d ? num(v, 2) : corto(v)}`, fBase = (v, d) => num(v, d ? 1 : 0);

  function paginaArgentina() {
    let h = narrativa("argentina");
    h += mosaicos([["argentina", "inflacion", "inflacion"], ["argentina", "riesgo", "riesgo"], ["argentina", "reservas", "reservas"], ["argentina", "acciones", "argt"]]);
    h += selectorPlazo();
    h += tarjetaLineas("Dólar y banda cambiaria", [
      { clave: "ccl", nombre: "CCL", color: "var(--s1)" }, { clave: "mep", nombre: "MEP", color: "var(--s2)" },
      { clave: "oficial", nombre: "Oficial", color: "var(--s3)" }, { clave: "banda_superior", nombre: "Techo de la banda", color: "var(--suave)", punteada: true }
    ], fPesos, "ArgentinaDatos, BCRA", { alto: 280 });
    const inflacion = (D.series.inflacion || []).slice(-(vista.plazo === "5a" ? 60 : vista.plazo === "3a" ? 36 : 18));
    h += `<div class="rejilla dos">
      ${tarjetaLineas("Riesgo país (puntos)", [{ clave: "riesgo", nombre: "Riesgo país", color: "var(--s1)" }], fNum, "ArgentinaDatos")}
      ${tarjetaLineas("Reservas del BCRA (millones de US$)", [{ clave: "reservas", nombre: "Reservas", color: "var(--s1)" }], fNum, "BCRA")}
      ${tarjeta("Inflación mensual", grafico(c => G.columnas(c, { filas: inflacion.map(p => ({ etiqueta: `${p[0].slice(5, 7)}/${p[0].slice(2, 4)}`, titulo: mesLargo(p[0]), partes: [p[1]] })), series: [{ nombre: "Inflación", color: "var(--s1)" }], formato: fPct })), "BCRA / INDEC")}
      ${tarjetaLineas("Tasas en pesos (TNA)", [{ clave: "badlar", nombre: "BADLAR", color: "var(--s1)" }, { clave: "tamar", nombre: "TAMAR", color: "var(--s2)" }], fPct, "BCRA")}
    </div>`;
    h += tablaSenales("argentina");
    return h;
  }

  function paginaMundo() {
    let h = narrativa("mundo");
    h += mosaicos([["mundo", "sp500", "spy"], ["mundo", "nasdaq", "qqq"], ["mundo", "oro", "oro"], ["mundo", "t10", "t10"]]);
    h += selectorPlazo();
    h += `<div class="rejilla dos">
      ${tarjetaLineas("Bolsas (inicio = 100)", [{ clave: "spy", nombre: "S&P 500", color: "var(--s1)" }, { clave: "qqq", nombre: "Nasdaq 100", color: "var(--s2)" }, { clave: "iwm", nombre: "Empresas chicas", color: "var(--s3)" }, { clave: "eem", nombre: "Emergentes", color: "var(--s4)" }], fBase, "Yahoo", { base100: true })}
      ${tarjetaLineas("Tecnología e IA (inicio = 100)", [{ clave: "spy", nombre: "S&P 500", color: "var(--s1)" }, { clave: "smh", nombre: "Semiconductores", color: "var(--s2)" }, { clave: "botz", nombre: "Robótica e IA", color: "var(--s3)" }], fBase, "Yahoo", { base100: true })}
      ${tarjetaLineas("Petróleo (US$ por barril)", [{ clave: "brent", nombre: "Brent", color: "var(--s1)" }, { clave: "wti", nombre: "WTI", color: "var(--s2)" }], fUsd, "Yahoo")}
      ${tarjetaLineas("Energía y oro (inicio = 100)", [{ clave: "xle", nombre: "Acciones de energía", color: "var(--s1)" }, { clave: "oro", nombre: "Oro", color: "var(--s2)" }], fBase, "Yahoo", { base100: true })}
      ${tarjetaLineas("Tasas del Tesoro de EE.UU.", [{ clave: "t10", nombre: "10 años", color: "var(--s1)" }, { clave: "t3m", nombre: "3 meses", color: "var(--s2)" }], fPct, "Yahoo")}
      ${tarjetaLineas("Volatilidad (VIX)", [{ clave: "vix", nombre: "VIX", color: "var(--s1)" }], fNum, "Yahoo", { nota: "Por encima de 30 suele indicar miedo en el mercado." })}
    </div>`;
    h += tablaSenales("mundo");
    return h;
  }

  function paginaAcciones() {
    const temas = [...new Set(D.renta_variable.map(x => x.tema))];
    const tema = vista.tema || "";
    const filas = D.renta_variable.filter(x => !tema || x.tema === tema);
    const columnas = [
      { t: "Ticker", texto: true, v: f => f.ticker, h: f => `<b>${esc(f.ticker)}</b> <span class="suave">${esc(f.nombre)}</span>` },
      ...[["r1m", "1 mes", .12], ["r3m", "3 meses", .2], ["r6m", "6 meses", .3], ["r12m", "12 meses", .45], ["ytd", "En el año", .45]]
        .map(([c, t, e]) => ({ t, v: f => f[c], h: f => pct(f[c], true), estilo: calor(c, e) })),
      { t: "Volatilidad", v: f => f.vol, h: f => pct(f.vol, false, 0) },
      { t: "Desde máximo", v: f => f.desde_max, h: f => pct(f.desde_max, true) },
      { t: "Tendencia", v: f => f.tendencia ? 1 : 0, h: f => f.tendencia ? chip("bueno", "▲ alcista") : chip("malo", "▼ bajista") }
    ];
    let h = `<div style="margin-bottom:12px"><label class="campo" style="max-width:280px">Tema<select id="tema-accion"><option value="">Todos</option>${temas.map(t => `<option ${t === tema ? "selected" : ""}>${esc(t)}</option>`).join("")}</select></label></div>`;
    h += tarjeta("Índices, sectores y empresas (en dólares)", tabla("rv", [...columnas,
      { t: "CEDEAR", v: f => f.cedear, h: f => pesos(f.cedear) },
      { t: "Prima CCL", v: f => f.prima_ccl, h: f => pct(f.prima_ccl, true) }], filas)
      + `<p class="nota">Tendencia: precio sobre su promedio de 200 días. Prima CCL: cuánto más caro (o barato) es el dólar implícito del CEDEAR que el promedio del mercado; “s/d” si no operó lo suficiente en dólares.</p>`, "Yahoo, data912");
    h += tarjeta("Rendimiento a 12 meses", grafico(c => G.barras(c, { filas: filas.filter(f => f.r12m !== null).sort((a, b) => b.r12m - a.r12m).map(f => ({ etiqueta: f.ticker, valor: f.r12m, detalle: f.nombre })), formato: v => pct(v, true, 0) })));
    h += tarjeta("Acciones argentinas (medidas en dólares)", tabla("ar", [...columnas, { t: "Precio local", v: f => f.precio_ars, h: f => pesos(f.precio_ars) }], D.acciones_ar), "Yahoo, data912");
    return h;
  }

  function paginaBonos() {
    const bonos = D.bonos;
    const elegido = vista.bono || D.recomendacion.filas.find(f => f.clase === "bonos_usd")?.ticker || bonos[0]?.ticker;
    const monto = vista.montoBono ?? 1000;
    const series = [{ nombre: "Ley Nueva York (GD)", color: "var(--s1)" }, { nombre: "Ley argentina (AL, AE)", color: "var(--s2)" }];
    let h = tarjeta("Rendimiento contra plazo", leyenda(series, true) + grafico(c => G.dispersion(c, {
      puntos: bonos.map(b => ({ x: b.duracion, y: b.tir * 100, etiqueta: b.ticker, color: series[b.ley === "ny" ? 0 : 1].color,
        detalle: [{ nombre: "TIR", valor: pct(b.tir) }, { nombre: "Duración", valor: num(b.duracion, 1) }, { nombre: "Precio", valor: usd(b.precio, 2) }, { nombre: "Paridad", valor: pct(b.paridad, false, 0) }] })),
      formatoX: v => num(v), formatoY: v => `${num(v)}%`, tituloX: "Duración (años): cuanto mayor, más sensible el precio" })), "data912, cálculo propio");
    h += tarjeta("Bonos soberanos en dólares", tabla("bonos", [
      { t: "Bono", texto: true, v: b => b.ticker, h: b => `<b>${esc(b.ticker)}</b>${b.verificado ? "" : ` <span title="Cronograma sin verificar contra el prospecto">⚠</span>`}` },
      { t: "Ley", texto: true, v: b => b.ley, h: b => b.ley === "ny" ? "Nueva York" : "Argentina" },
      { t: "Precio", v: b => b.precio, h: b => usd(b.precio, 2) },
      { t: "TIR", v: b => b.tir, h: b => pct(b.tir) },
      { t: "Sobre Tesoro", v: b => b.spread, h: b => pct(b.spread) },
      { t: "Duración", v: b => b.duracion, h: b => num(b.duracion, 1) },
      { t: "Paridad", v: b => b.paridad, h: b => pct(b.paridad, false, 0) },
      { t: "Próximo pago", v: b => b.proximo_pago, h: b => fecha(b.proximo_pago) },
      { t: "Cobro por 100", v: b => b.proximo_monto, h: b => usd(b.proximo_monto, 2) }
    ], bonos) + `<p class="nota">TIR efectiva anual en dólares suponiendo que se cumplen todos los pagos. Precios y pagos por cada 100 nominales originales. ⚠: cronograma pendiente de verificar contra el prospecto.${D.bonos_sin_analizar.length ? ` Cotizan pero todavía no tienen cronograma cargado: ${esc(D.bonos_sin_analizar.join(", "))}.` : ""}</p>`);

    const pares = bonos.filter(b => b.ticker.startsWith("GD")).map(gd => {
      const local = bonos.find(b => b.ley !== "ny" && b.ticker.slice(2) === gd.ticker.slice(2));
      return local && { anio: `20${gd.ticker.slice(2)}`, local: local.ticker, ny: gd.ticker, prima: local.tir - gd.tir };
    }).filter(Boolean);
    const cambioPrecio = (b, delta) => -b.duracion * delta + 0.5 * b.convexidad * delta * delta;
    h += `<div class="rejilla dos">
      ${tarjeta("Cuánto más rinde la ley argentina", tabla("ley", [{ t: "Vence", texto: true, h: p => p.anio }, { t: "Par", texto: true, h: p => `${esc(p.local)} vs ${esc(p.ny)}` }, { t: "TIR de más", v: p => p.prima, h: p => pct(p.prima, true) }], pares) + `<p class="nota">Es el premio por aceptar tribunales argentinos en lugar de los de Nueva York.</p>`)}
      ${tarjeta("Si la TIR cambia, el precio se mueve", tabla("sensibilidad", [{ t: "Bono", texto: true, h: b => esc(b.ticker) }, ...[-0.03, -0.01, 0.01, 0.03].map(d => ({ t: `TIR ${d > 0 ? "+" : ""}${d * 100} pp`, v: b => cambioPrecio(b, d), h: b => pct(cambioPrecio(b, d), true) }))], bonos) + `<p class="nota">Cambio aproximado del precio (con duración y convexidad).</p>`)}
    </div>`;

    const bono = bonos.find(b => b.ticker === elegido);
    if (bono) {
      const flujos = D.flujos[elegido] || [];
      const nominales = monto / bono.precio * 100;
      const filas = flujos.map(f => ({ etiqueta: `${f.fecha.slice(5, 7)}/${f.fecha.slice(2, 4)}`, titulo: fecha(f.fecha), partes: [f.interes * nominales / 100, f.capital * nominales / 100] }));
      const total = filas.reduce((s, f) => s + f.partes[0] + f.partes[1], 0);
      const s2 = [{ nombre: "Interés", color: "var(--s1)" }, { nombre: "Devolución de capital", color: "var(--s3)" }];
      h += tarjeta("Cuánto cobrarías", `<div class="formulario" style="max-width:420px"><label class="campo">Bono<select id="bono">${bonos.map(b => `<option ${b.ticker === elegido ? "selected" : ""}>${esc(b.ticker)}</option>`).join("")}</select></label>
        <label class="campo">Inversión (US$)<input type="number" id="monto-bono" min="0" step="100" value="${esc(monto)}"></label></div>
        <p style="margin-top:12px">Con ${usd(monto)} comprarías unos <b>${num(nominales)}</b> nominales y cobrarías <b>${usd(total)}</b> en total hasta ${fecha(flujos.at(-1)?.fecha)}, si no hay incumplimiento.</p>`
        + leyenda(s2, true) + grafico(c => G.columnas(c, { filas, series: s2, formato: (v, d) => `US$${d ? num(v, 2) : corto(v)}` }))
        + `<details><summary>Ver tabla</summary>${tabla("flujos", [{ t: "Fecha", texto: true, h: f => f.titulo }, { t: "Interés", h: f => usd(f.partes[0], 2) }, { t: "Capital", h: f => usd(f.partes[1], 2) }], filas)}</details>`);
    }
    return h;
  }

  function paginaPesos() {
    const P = D.pesos;
    const aptas = P.letras;
    const series = [
      { nombre: "CCL de equilibrio", color: "var(--s1)", puntos: aptas.map(l => [l.vence, l.equilibrio]).filter(p => p[1]) },
      { nombre: "Techo de la banda", color: "var(--s2)", puntos: aptas.map(l => [l.vence, l.banda_al_vencimiento]).filter(p => p[1]) }
    ];
    let h = tarjeta("Letras y bonos a tasa fija", tabla("letras", [
      { t: "Especie", texto: true, v: l => l.ticker, h: l => `<b>${esc(l.ticker)}</b>` },
      { t: "Vence", v: l => l.vence, h: l => fecha(l.vence) }, { t: "Días", v: l => l.dias, h: l => num(l.dias) },
      { t: "Tasa mensual", v: l => l.tem, h: l => pct(l.tem, false, 2) }, { t: "TNA", v: l => l.tna, h: l => pct(l.tna) },
      { t: "Sobre inflación esperada", v: l => l.real, h: l => pct(l.real, true, 2), estilo: calor("real", .012) },
      { t: "CCL de equilibrio", v: l => l.equilibrio, h: l => pesos(l.equilibrio) },
      { t: "Operado", v: l => l.volumen, h: l => `$${corto(l.volumen)}` }
    ], P.letras) + `<p class="nota">Datos al ${fecha(P.datos_al)}. “Sobre inflación esperada” es por mes, contra el REM del BCRA. CCL de equilibrio: si el dólar al vencimiento queda por debajo, la letra le ganó a comprar dólares.</p>`, "ArgentinaDatos, BCRA");
    h += tarjeta("¿Cuánto puede subir el dólar antes de que convenga no estar en pesos?", leyenda(series) + grafico(c => G.lineas(c, { series, formato: fPesos, marcadores: true })) + datosEnTabla(series, fPesos), "Cálculo propio");
    const pf = P.plazo_fijo.map(p => ({ etiqueta: p.entidad.replace(/^BANCO (DE |DEL )?/i, "").slice(0, 28), valor: p.tna, detalle: p.entidad }));
    h += `<div class="rejilla dos">
      ${tarjeta("Caución en pesos", P.caucion.length ? tabla("caucion", [{ t: "Plazo", texto: true, h: c => `${num(c.dias)} día${c.dias > 1 ? "s" : ""}` }, { t: "TNA", h: c => pct(c.tna) }], P.caucion) + `<p class="nota">Foto del ${fecha(P.caucion_fecha)}.</p>` : `<p class="suave">Sin operaciones al momento de la descarga (mercado cerrado). Actualiza en un día hábil entre las 11 y las 17.</p>`, "BYMA")}
      ${tarjeta("Plazo fijo: mejores tasas (TNA)", grafico(c => G.barras(c, { filas: pf, formato: v => pct(v) })), "ArgentinaDatos")}
    </div>`;
    return h;
  }

  function paginaFondos() {
    const nombres = { mercadoDinero: "Money market (liquidez)", rentaFija: "Renta fija", rentaMixta: "Renta mixta", rentaVariable: "Renta variable (acciones)" };
    let h = "";
    for (const [categoria, titulo] of Object.entries(nombres)) {
      const filas = D.fondos.filter(f => f.categoria === categoria);
      if (!filas.length) continue;
      h += tarjeta(titulo, tabla(`fci-${categoria}`, [
        { t: "Fondo", texto: true, v: f => f.fondo, h: f => esc(f.fondo) },
        { t: "1 mes", v: f => f.r1m, h: f => pct(f.r1m, false, 2) }, { t: "3 meses", v: f => f.r3m, h: f => pct(f.r3m) },
        { t: "12 meses", v: f => f.r12m, h: f => pct(f.r12m) },
        { t: "Patrimonio", v: f => f.patrimonio, h: f => `$${corto(f.patrimonio)}` },
        { t: "Al", h: f => fecha(f.fecha) }
      ], filas), "CAFCI vía ArgentinaDatos");
    }
    return (h || tarjeta("Fondos", `<p class="suave">Sin datos de fondos todavía.</p>`)) + `<p class="nota">Rendimientos en pesos, de los fondos más grandes de cada categoría. La fuente tiene días incompletos: el período se ajusta a la fecha disponible más cercana. Rendimiento pasado no asegura rendimiento futuro.</p>`;
  }

  /* ---------- proyecciones ---------- */
  function simInicial() {
    if (!vista.sim) {
      const pesosClase = Object.fromEntries(Object.keys(CLASES).map(c => [c, Math.round(D.recomendacion.clases.find(x => x.clase === c)?.peso || 0)]));
      vista.sim = { aporte: Math.round(D.proyeccion?.aporte_usd || 300), inicial: 0, anios: 10, meta: "", prob_default: Math.round((D.supuestos?.prob_default || 0) * 100), pesos: pesosClase };
    }
    return vista.sim;
  }
  function paginaProyecciones() {
    if (!D.proyeccion) return tarjeta("Proyecciones", `<p class="suave">No hay proyección: el informe no pudo armar una cartera.</p>`);
    const s = simInicial();
    const campo = (k, t, paso) => `<label class="campo">${t}<input type="number" data-sim="${k}" min="0" step="${paso}" value="${esc(s[k])}"></label>`;
    let h = `<div class="alerta"><b>Escenarios, no promesas.</b> Se construyen repitiendo tramos de la historia y con supuestos propios; el futuro puede quedar fuera de la banda.</div>`;
    h += `<div class="rejilla dos">${tarjeta("Tu plan", `<div class="formulario">${campo("aporte", "Aporte mensual (US$)", 50)}${campo("inicial", "Capital inicial (US$)", 500)}${campo("anios", "Años", 1)}${campo("meta", "Meta (US$, opcional)", 1000)}${campo("prob_default", "Riesgo de reestructuración (% anual)", 1)}</div>`)}
      ${tarjeta("Reparto a simular", Object.entries(CLASES).map(([c, [n]]) => `<label class="deslizador"><span>${punto(c)}${n}</span><input type="range" min="0" max="100" step="1" data-peso="${c}" value="${s.pesos[c]}"><output>${s.pesos[c]}%</output></label>`).join("") + `<p class="nota" id="suma-pesos"></p><button type="button" class="boton" id="sim-reset">Volver a la cartera del mes</button>`)}</div>`;
    h += `<div id="sim-resultado"><div class="tarjeta vacio">Calculando…</div></div>`;
    pendientes.push(["sim-resultado", () => simular()]);
    return h;
  }
  let turnoSim = 0, esperaSim = null;
  async function simular() {
    const destino = $("#sim-resultado");
    if (!destino) return;
    const s = vista.sim;
    const suma = Object.values(s.pesos).reduce((a, b) => a + Number(b), 0);
    $("#suma-pesos").textContent = suma === 100 ? "Suma 100%." : `Suma ${num(suma)}%: se ajusta en proporción a 100%.`;
    const turno = ++turnoSim;
    let r;
    try { r = await enviar("/api/simular", s); } catch (e) { if (turno === turnoSim) G.vacio(destino, e.message); return; }
    if (turno !== turnoSim || !destino.isConnected) return;
    const f = (v, d) => `US$${d ? num(v) : corto(v)}`;
    const ultima = r.tabla.at(-1);
    destino.innerHTML = `<div class="rejilla cuatro">
        <div class="tarjeta mosaico"><div class="etiqueta">Escenario medio a ${s.anios} años</div><div class="valor">${usd(r.p50.at(-1))}</div><div class="delta neutro">aportando ${usd(r.aportado.at(-1))}</div></div>
        <div class="tarjeta mosaico"><div class="etiqueta">Entre escenario malo y bueno</div><div class="valor">${corto(r.p10.at(-1))} – ${corto(r.p90.at(-1))}</div><div class="delta neutro">US$, 8 de cada 10 casos</div></div>
        <div class="tarjeta mosaico"><div class="etiqueta">Probabilidad de terminar abajo de lo aportado</div><div class="valor">${pct(r.prob_perdida, false, 0)}</div></div>
        <div class="tarjeta mosaico"><div class="etiqueta">${r.prob_meta === null ? "Peor período de 12 meses (1 de cada 20)" : "Probabilidad de alcanzar la meta"}</div><div class="valor">${r.prob_meta === null ? pct(r.peor_anio) : pct(r.prob_meta, false, 0)}</div>${r.prob_meta !== null ? `<div class="delta neutro">peor período de 12 meses: ${pct(r.peor_anio)}</div>` : ""}</div>
      </div>
      <section class="tarjeta"><header><h2>Cómo puede crecer</h2><span class="fuente">Historia de mercado desde ${esc(r.historia_desde || "s/d")}</span></header>
        <div class="leyenda"><span><i style="background:var(--s1)"></i>Escenario medio</span><span><i class="cuadro" style="background:var(--s1);opacity:.3"></i>8 de cada 10 casos</span><span><i style="background:var(--suave)"></i>Aportado</span></div>
        <div id="sim-abanico"></div>
        ${ultima ? tabla("sim", [{ t: "Plazo", texto: true, h: x => `${x.anios} año${x.anios > 1 ? "s" : ""}` }, { t: "Aportado", h: x => usd(x.aportado) }, { t: "Malo (1 de 10)", h: x => usd(x.p10) }, { t: "Medio", h: x => usd(x.p50) }, { t: "Bueno (1 de 10)", h: x => usd(x.p90) }], r.tabla) : ""}
      </section>
      <div class="rejilla dos">
        <section class="tarjeta"><header><h2>Si se repitiera una crisis</h2></header><div id="sim-estres"></div><p class="nota">Acciones y oro: datos reales del período. Bonos argentinos y pesos: caídas supuestas, editables en tu perfil.</p></section>
        ${tarjeta("Supuestos", `<ul><li>Bonos: rinden ${pct(D.supuestos.tir_bonos)} anual en dólares; cada año hay ${num(s.prob_default)}% de probabilidad de reestructuración, recuperando ${pct(D.supuestos.recupero, false, 0)}.</li>
          <li>Pesos: ${pct(D.supuestos.tem, false, 2)} mensual. ${num(D.supuestos.escenarios_pesos["acompaña_inflacion"])}% de los años el dólar acompaña a la inflación, ${num(D.supuestos.escenarios_pesos["va_al_techo_de_banda"])}% va al techo de la banda y ${num(D.supuestos.escenarios_pesos["salto_cambiario"])}% salta ${pct(D.supuestos.salto, false, 0)}.</li>
          <li>Acciones y oro: bloques de 12 meses reales tomados al azar.</li><li>No incluye impuestos ni comisiones, y el aporte en dólares se supone constante.</li></ul>`)}
      </div>`;
    G.abanico($("#sim-abanico"), { meses: r.meses, p10: r.p10, p50: r.p50, p90: r.p90, aportado: r.aportado, formato: f, meta: Number(s.meta) || 0 });
    G.barras($("#sim-estres"), { filas: r.estres.map(e => ({ etiqueta: e.nombre, valor: e.resultado, detalle: `${e.desde} a ${e.hasta}` })), formato: v => pct(v, true) });
  }

  function paginaEstrategias() {
    const B = D.backtests;
    if (!B.estrategias.length) return tarjeta("Estrategias", `<p class="suave">${esc(B.nota || "Sin datos.")}</p>`);
    const colores = { estrategica_fija: "var(--s1)", tendencia: "var(--s2)", momentum_sectores: "var(--s3)", sp500: "var(--s4)" };
    const estados = { aprobada: ["bueno", "✓ aprobada"], desactivada: ["malo", "✕ desactivada"], referencia: ["", "referencia"] };
    let h = `<p class="suave" style="margin-bottom:14px">Antes de usar una regla, se prueba mes a mes desde ${fecha(B.desde)} (${num(B.meses)} meses), sin mirar el futuro y descontando costos. Solo se usa si le gana a tu asignación fija en la mayoría de las ventanas de 3 años sin caídas mucho peores.</p>`;
    h += `<div class="rejilla cuatro">${B.estrategias.map(e => `<div class="tarjeta mosaico"><div class="etiqueta"><span class="punto" style="background:${colores[e.clave]}"></span>${esc(e.nombre)}</div><div class="valor">${pct(e.cagr)}</div><div class="delta neutro">por año, en dólares</div><p style="margin-top:8px">${chip(...estados[e.estado])}</p><p class="nota">${esc(e.descripcion)}</p></div>`).join("")}</div>`;
    const series = B.estrategias.map(e => ({ nombre: e.nombre, color: colores[e.clave], puntos: e.curva }));
    h += tarjeta("Cuánto habría crecido US$1", leyenda(series) + grafico(c => G.lineas(c, { series, formato: (v, d) => `US$${num(v, d ? 2 : 0)}`, alto: 320 })) + datosEnTabla(series, v => num(v, 2)), "Solo acciones, ETF y oro de tu perfil");
    h += tarjeta("Detalle", tabla("estrategias", [
      { t: "Estrategia", texto: true, h: e => esc(e.nombre) }, { t: "Anual", v: e => e.cagr, h: e => pct(e.cagr) },
      { t: "Últimos 3 años", v: e => e.ultimos_3, h: e => pct(e.ultimos_3) }, { t: "Volatilidad", v: e => e.vol, h: e => pct(e.vol) },
      { t: "Peor caída", v: e => e.caida, h: e => pct(e.caida) }, { t: "Sharpe", v: e => e.sharpe, h: e => num(e.sharpe, 2) },
      { t: "Ventanas ganadas", v: e => e.ventanas_ganadas, h: e => e.ventanas_ganadas === null ? "—" : pct(e.ventanas_ganadas, false, 0) }
    ], B.estrategias) + `<p class="nota">Bonos y letras argentinas no se prueban: no hay historia suficiente y confiable. Se eligen con reglas informativas (rendimiento, plazo, liquidez).</p>`);
    return h;
  }

  function paginaHistorial() {
    const H = D.historial || [];
    if (!H.length) return tarjeta("Historial", `<p class="suave">Todavía no hay recomendaciones guardadas.</p>`);
    let h = tarjeta("Cómo le fue a cada recomendación", tabla("historial", [
      { t: "Mes", texto: true, v: x => x.mes, h: x => esc(mesLargo(x.fecha)) },
      { t: "Desde", h: x => fecha(x.fecha) }, { t: "Días", h: x => num(x.dias) },
      { t: "Resultado en US$", v: x => x.rendimiento, h: x => pct(x.rendimiento, true) },
      { t: "S&P 500 mismo período", v: x => x.referencia, h: x => pct(x.referencia, true) },
      { t: "Con precio", h: x => pct(x.cobertura, false, 0) }
    ], [...H].reverse()) + `<p class="nota">Cuenta cupones y amortizaciones cobrados. La liquidez se estima con la tasa BADLAR. Una recomendación reciente todavía no dice nada: mira períodos de muchos meses.</p>`);
    h += [...H].reverse().slice(0, 12).map(x => `<section class="tarjeta"><details><summary>Detalle de ${esc(mesLargo(x.fecha))}</summary>${tabla(`h-${x.mes}`, [{ t: "Instrumento", texto: true, h: d => esc(d.ticker) }, { t: "Peso", h: d => pct(d.peso) }, { t: "Resultado", h: d => pct(d.rendimiento, true) }], x.detalle)}</details></section>`).join("");
    return h;
  }

  function paginaSistema() {
    const P = D.perfil;
    const fallas = D.fuentes.filter(f => !f.ok).length;
    let h = "";
    if (D.avisos.length || D.criticos.length) h += tarjeta("Avisos", lista([...D.criticos, ...D.avisos]));
    h += `<div class="rejilla dos">${tarjeta("Tu perfil", tabla("perfil", [{ t: "Clase", texto: true, h: c => `${punto(c[0])}${CLASES[c[0]][0]}` }, { t: "Objetivo", h: c => `${num(c[1])}%` }, { t: "Con", largo: true, h: c => esc(Object.keys(P.vehiculos[c[0]] || {}).join(", ") || (c[0] === "bonos_usd" ? "los mejores bonos según reglas" : "letra + liquidez")) }], Object.entries(P.asignacion))
      + `<p class="nota">Aporte mensual: ${pesos(P.aporte_mensual_ars)}. Para cambiarlo, escribe en <b>software/datos/perfil_usuario.json</b> solo lo que quieras cambiar (por ejemplo <code>{"aporte_mensual_ars": 750000}</code>) y vuelve a generar el informe.${P.es_ejemplo ? " Los valores que ves son de ejemplo." : ""}</p>`)}
      ${tarjeta("Límites que nunca se pasan", `<ul><li>Deuda del Tesoro argentino: hasta ${num(P.limites.max_deuda_tesoro_ar)}%.</li><li>Por instrumento: hasta ${num(P.limites.max_por_instrumento)}%.</li><li>Por tema (tecnología, energía): hasta ${num(P.limites.max_por_tema)}%.</li><li>Liquidez: al menos ${num(P.limites.min_liquidez)}%.</li><li>Ajustes tácticos: hasta ±${num(P.limites.banda_instrumento_pp)} puntos por instrumento y ±${num(P.limites.banda_clase_pp)} por clase.</li></ul>`)}</div>`;
    h += tarjeta("Fuentes de datos", `<p>${chip(fallas ? "aviso" : "bueno", fallas ? `⚠ ${fallas} con problemas` : "✓ Todas respondieron")}</p>` + tabla("fuentes", [
      { t: "Fuente", texto: true, v: f => f.fuente, h: f => esc(f.fuente) }, { t: "Estado", v: f => f.ok ? 1 : 0, h: f => f.ok ? chip("bueno", "✓ ok") : chip("malo", "✕ falló") },
      { t: "Detalle", largo: true, h: f => esc(f.detalle) }
    ], D.fuentes), `Generado ${new Date(D.generado).toLocaleString("es-AR")} · versión ${D.version}`);
    return h;
  }

  /* ---------- navegación y dibujo ---------- */
  const PAGINAS = [
    ["Resumen"], ["mes", "Este mes", paginaMes],
    ["Contexto"], ["argentina", "Argentina", paginaArgentina], ["mundo", "Mundo", paginaMundo],
    ["Instrumentos"], ["acciones", "Acciones e índices", paginaAcciones], ["bonos", "Bonos", paginaBonos], ["pesos", "Pesos", paginaPesos], ["fondos", "Fondos", paginaFondos],
    ["Planificación"], ["planes", "Planes", () => planes.pagina()], ["proyecciones", "Proyecciones", paginaProyecciones], ["estrategias", "Estrategias", paginaEstrategias], ["historial", "Historial", paginaHistorial],
    ["Sistema"], ["sistema", "Datos y perfil", paginaSistema]
  ];
  const actual = () => PAGINAS.find(p => p[0] === location.hash.slice(1) && p[2]) || PAGINAS[1];

  function dibujar() {
    G.ocultar();
    const [id, nombre, pagina] = actual();
    $("#menu").innerHTML = PAGINAS.map(p => p.length === 1 ? `<span class="grupo">${p[0]}</span>` : `<a href="#${p[0]}" ${p[0] === id ? 'aria-current="page"' : ""}>${p[1]}</a>`).join("");
    $("#titulo").textContent = id === "mes" && D ? `Recomendación de ${mesLargo(D.fecha)}` : nombre;
    document.title = `${nombre} · Inversor`;
    const principal = $("#contenido");
    if (!D) {
      $("#subtitulo").textContent = "";
      $("#estado-chip").innerHTML = "";
      principal.innerHTML = `<section class="tarjeta vacio"><h2>Todavía no hay ningún informe</h2><p>El primero descarga la historia de precios y datos oficiales. Tarda entre 1 y 3 minutos y no tiene costo.</p><p style="margin-top:14px"><button class="boton primario" type="button" id="primero">Generar mi primer informe</button></p></section>`;
      return;
    }
    $("#subtitulo").textContent = `Datos al ${fecha(D.fecha)}`;
    $("#estado-chip").innerHTML = { ok: chip("bueno", "✓ Datos completos"), parcial: chip("aviso", "⚠ Informe parcial"), sin_recomendacion: chip("malo", "✕ Sin recomendación") }[D.estado] || "";
    pendientes = [];
    try {
      principal.innerHTML = pagina();
    } catch (e) {
      console.error(e);
      principal.innerHTML = `<div class="alerta critica">No se pudo mostrar esta página: ${esc(e.message)}. Genera el informe de nuevo.</div>`;
      return;
    }
    for (const [destino, f] of pendientes) { const c = document.getElementById(destino); if (c) f(c); }
  }

  /* ---------- servidor ---------- */
  async function enviar(ruta, cuerpo) {
    const r = await fetch(ruta, { method: "POST", headers: { "Content-Type": "application/json", "X-Inversor": "1" }, body: JSON.stringify(cuerpo) });
    const datos = await r.json().catch(() => ({}));
    if (!r.ok && r.status !== 409) throw new Error(datos.detail || datos.error || `Error ${r.status}`);
    return datos;
  }
  async function cargar() {
    try {
      const r = await fetch("/api/estado");
      D = (await r.json()).informe;
      vista.sim = null;
      if (D) await planes.cargar();
      dibujar();
    } catch (e) {
      $("#titulo").textContent = "Sin conexión";
      $("#contenido").innerHTML = `<div class="alerta critica">No se pudo hablar con el programa. Cierra esta ventana y vuelve a abrir Inversor desde su icono.</div>`;
    }
  }
  let siguiendo = false;
  let trabajoActivoId = null;
  let ultimoMovimientoMs = Date.now();
  let relojMovimiento = null;
  let fuenteSSE = null;
  function actualizarTextoMovimiento() {
    const el = $("#progreso-latido");
    if (!el) return;
    const seg = Math.max(0, Math.floor((Date.now() - ultimoMovimientoMs) / 1000));
    el.textContent = `Último movimiento: hace ${seg} s`;
  }
  function agregarLineaActividad(ev) {
    const lista = $("#actividad-lista");
    if (!lista) return;
    const texto = ev.datos?.texto || ev.datos?.resumen || (ev.datos?.estado ? `${ev.paso} (${ev.datos.estado})` : ev.paso);
    const li = document.createElement("li");
    li.innerHTML = `<b>${esc(ev.tipo || "")}</b> · ${esc(texto || "")}`;
    lista.appendChild(li);
    lista.scrollTop = lista.scrollHeight;
  }
  function abrirActividad() {
    const dlg = $("#dialogo-actividad");
    const lista = $("#actividad-lista");
    if (!dlg || !lista) return;
    lista.innerHTML = "";
    if (fuenteSSE) { fuenteSSE.close(); fuenteSSE = null; }
    if (trabajoActivoId) {
      $("#actividad-estado").textContent = "Conectado en vivo…";
      const sse = new EventSource(`/api/v1/trabajos/${encodeURIComponent(trabajoActivoId)}/eventos`);
      fuenteSSE = sse;
      for (const tipo of ["paso", "detalle", "aviso", "seccion_lista", "latido", "ia_avance", "fin"]) {
        sse.addEventListener(tipo, e => {
          ultimoMovimientoMs = Date.now();
          actualizarTextoMovimiento();
          try { agregarLineaActividad(JSON.parse(e.data)); } catch (err) { /* ignorar */ }
          if (tipo === "fin") {
            $("#actividad-estado").textContent = "Trabajo finalizado.";
            sse.close();
            if (fuenteSSE === sse) fuenteSSE = null;
          }
        });
      }
      sse.onerror = () => { $("#actividad-estado").textContent = "Flujo en espera o finalizado."; };
    } else {
      $("#actividad-estado").textContent = "Sin trabajo activo.";
    }
    dlg.showModal();
  }
  async function seguir(titulo = "Generando el informe…", fallo = "No se pudo generar el informe") {
    if (siguiendo) return;
    siguiendo = true;
    const caja = $("#progreso");
    caja.hidden = false;
    $("#progreso b").textContent = titulo;
    $("#actualizar").disabled = true;
    ultimoMovimientoMs = Date.now();
    actualizarTextoMovimiento();
    if (!relojMovimiento) relojMovimiento = setInterval(actualizarTextoMovimiento, 1000);
    for (;;) {
      let p;
      try { p = await (await fetch("/api/progreso")).json(); } catch (e) { p = { corriendo: false, error: "Se perdió la conexión con el programa.", mensajes: [] }; }
      if (p.trabajo_id) trabajoActivoId = p.trabajo_id;
      const pasoTxt = p.pasos_total ? `${p.pasos_hechos || 0} de ${p.pasos_total}` : "";
      $("#progreso-paso").textContent = pasoTxt;
      $("#progreso-texto").textContent = p.mensajes?.at(-1) || "Empezando…";
      if (p.ultimo_movimiento) {
        const ms = Date.parse(p.ultimo_movimiento);
        if (!Number.isNaN(ms)) ultimoMovimientoMs = Math.max(ultimoMovimientoMs, ms);
      }
      actualizarTextoMovimiento();
      if (!p.corriendo) {
        caja.hidden = true;
        if (relojMovimiento) { clearInterval(relojMovimiento); relojMovimiento = null; }
        await cargar();
        if (p.error) $("#contenido").insertAdjacentHTML("afterbegin", `<div class="alerta critica" role="alert">${esc(fallo)}: ${esc(p.error)}</div>`);
        break;
      }
      await new Promise(r => setTimeout(r, 900));
    }
    $("#actualizar").disabled = false;
    siguiendo = false;
  }
  async function generar(ia, actualizar, proveedor) {
    try { await enviar("/api/actualizar", { ia, actualizar, proveedor }); } catch (e) { alert(e.message); return; }
    seguir();
  }
  let estadoIA = null;
  let iaUI = { editando: false, recuperando: false, preguntas: null, verificado: null, avisoPrueba: "", error: "", ocupado: false };

  function aplicarEstadoIA(datos, elegir) {
    estadoIA = datos;
    const sel = $("#op-proveedor");
    const actual = elegir || sel.value;
    sel.innerHTML = (datos.opciones || []).map(o =>
      `<option value="${esc(o.id)}">${esc(o.nombre)} (${esc(o.modelo)})${o.listo ? "" : " — sin configurar"}</option>`).join("");
    sel.value = (datos.opciones || []).some(o => o.id === actual) ? actual : datos.proveedor;
  }

  function avisoIA() {
    const activo = $("#op-ia").checked;
    const elegida = (estadoIA?.opciones || []).find(o => o.id === $("#op-proveedor").value);
    const boveda = estadoIA?.boveda || { existe: false, desbloqueada: false, disponible: false, tiene_recuperacion: false };
    $("#eleccion-ia").hidden = !activo || !elegida;
    $("#op-generar").disabled = activo && (!elegida || !elegida.listo);
    if (!activo || !elegida) {
      $("#ia-aviso").textContent = "";
      $("#ia-panel").innerHTML = "";
      return;
    }
    $("#ia-aviso").textContent = elegida.listo ? "" : (elegida.aviso || "");
    $("#ia-aviso").classList.toggle("falta", !elegida.listo);
    dibujarPanelIA(elegida, boveda);
  }

  function dibujarPanelIA(elegida, boveda) {
    const panel = $("#ia-panel");
    const msgError = `<p class="ia-error" id="ia-msg" role="alert" ${iaUI.error ? "" : "hidden"}>${esc(iaUI.error)}</p>`;
    const msgNota = iaUI.avisoPrueba ? `<p class="ia-nota">${esc(iaUI.avisoPrueba)}</p>` : "";
    let html = "";

    if (boveda.existe && !boveda.desbloqueada) {
      if (iaUI.recuperando && iaUI.preguntas) {
        html += `<div class="ia-caja">
          <h3>Recuperar acceso a tus claves</h3>
          <label for="ia-rec-r1">${esc(iaUI.preguntas[0])}</label>
          <input type="password" id="ia-rec-r1" autocomplete="off" placeholder="Tu respuesta 1">
          <label for="ia-rec-r2">${esc(iaUI.preguntas[1])}</label>
          <input type="password" id="ia-rec-r2" autocomplete="off" placeholder="Tu respuesta 2">
          <label for="ia-rec-pin">Nueva contraseña o PIN</label>
          <input type="password" id="ia-rec-pin" autocomplete="off" placeholder="Mínimo 4 caracteres">
          ${msgError}
          <div class="ia-acciones">
            <button type="button" class="boton primario chico" id="ia-recuperar">Recuperar acceso</button>
            <button type="button" class="boton chico" id="ia-volver">Volver</button>
            <button type="button" class="boton enlace peligro" id="ia-borrar-todo">Borrar claves guardadas</button>
          </div>
        </div>`;
      } else {
        html += `<div class="ia-caja">
          <h3>Desbloquear claves guardadas</h3>
          <div class="ia-fila">
            <input type="password" id="ia-pin" autocomplete="off" placeholder="Tu contraseña o PIN">
            <button type="button" class="boton primario chico" id="ia-desbloquear">Desbloquear</button>
          </div>
          ${msgError}
          <div class="ia-acciones">
            ${boveda.tiene_recuperacion ? `<button type="button" class="boton enlace" id="ia-ir-recuperar">Olvidé mi contraseña</button>` : ""}
            <button type="button" class="boton enlace peligro" id="ia-borrar-todo">Borrar claves guardadas</button>
          </div>
        </div>`;
      }
      if (elegida.origen === "entorno") {
        html += `<div class="ia-caja">
          <div class="ia-ok">✓ ${iaUI.verificado === elegida.id ? "Conectado" : "Variable de entorno"} (${esc(elegida.nombre)})</div>
          ${msgNota}
          <div class="ia-acciones">
            <button type="button" class="boton chico" id="ia-probar-actual">Probar conexión</button>
          </div>
        </div>`;
      }
      panel.innerHTML = html;
      return;
    }

    if (elegida.origen && !iaUI.editando) {
      const esAnt = elegida.origen === "sesion_ant";
      const textoOrigen = esAnt ? "Sesión de la herramienta ant" : (elegida.origen === "guardada" ? "Clave guardada" : "Variable de entorno");
      const etiqueta = iaUI.verificado === elegida.id ? `Conectado · ${textoOrigen.toLowerCase()}` : textoOrigen;
      html = `<div class="ia-caja">
        <div class="ia-ok">✓ ${esc(etiqueta)}</div>
        ${msgNota}${msgError}
        <div class="ia-acciones">
          ${esAnt ? "" : `<button type="button" class="boton chico" id="ia-probar-actual">Probar conexión</button>`}
          <button type="button" class="boton chico" id="ia-cambiar">${esAnt ? "Usar clave de API" : "Cambiar clave"}</button>
          ${elegida.origen === "guardada" ? `<button type="button" class="boton enlace peligro" id="ia-quitar">Quitar</button>` : ""}
        </div>
      </div>`;
      panel.innerHTML = html;
      return;
    }

    const primeraVez = boveda.disponible && !boveda.existe;
    const soloEntorno = !boveda.disponible;
    html = `<div class="ia-caja">
      ${soloEntorno && iaUI.verificado === elegida.id ? `<div class="ia-ok">✓ Conectado</div>${msgNota}` : ""}
      ${soloEntorno ? `<p class="ia-nota">Guardar claves cifradas desde el panel solo está disponible en Windows. En este sistema podés probar tu clave aquí y cargarla como variable de entorno para generar el informe.</p>` : ""}
      <label for="ia-clave">Clave de API (${esc(elegida.nombre)})</label>
      <input type="password" id="ia-clave" autocomplete="off" placeholder="Pega tu API key de ${esc(elegida.nombre)}">
      ${primeraVez ? `<div class="ia-boveda">
        <h3>Protegé tus claves en esta PC</h3>
        <p class="ia-nota">Se guardan cifradas con tu usuario de Windows y esta contraseña. Las 2 preguntas te permiten recuperar el acceso si la olvidás.</p>
        <label for="ia-alta-pin">Contraseña o PIN</label>
        <input type="password" id="ia-alta-pin" autocomplete="off" placeholder="Mínimo 4 caracteres">
        <label for="ia-alta-p1">Pregunta de seguridad 1</label>
        <input type="text" id="ia-alta-p1" autocomplete="off" placeholder="Ej.: ¿Nombre de tu primera mascota?">
        <input type="password" id="ia-alta-r1" autocomplete="off" placeholder="Tu respuesta 1">
        <label for="ia-alta-p2">Pregunta de seguridad 2</label>
        <input type="text" id="ia-alta-p2" autocomplete="off" placeholder="Ej.: ¿Ciudad donde naciste?">
        <input type="password" id="ia-alta-r2" autocomplete="off" placeholder="Tu respuesta 2">
      </div>` : ""}
      ${msgError}
      <div class="ia-acciones">
        <button type="button" class="boton primario chico" id="ia-probar">Probar conexión</button>
        ${iaUI.editando ? `<button type="button" class="boton chico" id="ia-cancelar-edicion">Cancelar</button>` : ""}
      </div>
    </div>`;
    panel.innerHTML = html;
  }

  async function accionIA(boton, textoEspera, tarea) {
    if (iaUI.ocupado) return;
    iaUI.ocupado = true;
    iaUI.error = "";
    iaUI.avisoPrueba = "";
    const controles = [...$$("#ia-panel input, #ia-panel button"), $("#op-proveedor"), $("#op-ia")].filter(Boolean);
    const textoPrevio = boton ? boton.textContent : "";
    controles.forEach(el => { el.disabled = true; });
    if (boton && textoEspera) boton.textContent = textoEspera;
    const msg = $("#ia-msg");
    if (msg) { msg.textContent = ""; msg.hidden = true; }
    try {
      await tarea();
      iaUI.ocupado = false;
      controles.forEach(el => { if (el.isConnected) el.disabled = false; });
      if ($("#dialogo").open) avisoIA();
    } catch (e) {
      iaUI.ocupado = false;
      iaUI.error = e.message || "No se pudo completar la operación.";
      controles.forEach(el => { if (el.isConnected) el.disabled = false; });
      if (boton && boton.isConnected && textoPrevio) boton.textContent = textoPrevio;
      if (!$("#dialogo").open) return;
      if (msg && msg.isConnected) { msg.textContent = iaUI.error; msg.hidden = false; } else avisoIA();
    }
  }

  async function enviarIA(ruta, cuerpo) {
    const r = await enviar(ruta, cuerpo);
    if (r && r.ok === false) throw new Error(r.error || "No se pudo completar la operación.");
    return r;
  }

  async function abrirDialogo() {
    iaUI = { editando: false, recuperando: false, preguntas: null, verificado: null, avisoPrueba: "", error: "", ocupado: false };
    $("#dialogo").showModal();
    try {
      const r = await (await fetch("/api/ia")).json();
      let anterior = null;
      try { anterior = localStorage.getItem("inversor.ia"); } catch (e) { /* sin almacenamiento */ }
      aplicarEstadoIA(r, anterior);
    } catch (e) { estadoIA = { proveedor: "claude", boveda: {}, opciones: [] }; }
    avisoIA();
  }

  /* ---------- eventos ---------- */
  document.addEventListener("click", async e => {
    const t = e.target.closest("button, th[data-orden]");
    if (!t) return;
    if (t.dataset.orden) {
      const [id, i] = [t.dataset.orden.slice(0, t.dataset.orden.lastIndexOf(":")), Number(t.dataset.orden.split(":").pop())];
      const previo = vista[`orden:${id}`];
      vista[`orden:${id}`] = { i, dir: previo && previo.i === i ? -previo.dir : -1 };
      dibujar();
    } else if (t.dataset.plazo) { vista.plazo = t.dataset.plazo; dibujar(); }
    else if (t.dataset.periodo) { vista.periodo = t.dataset.periodo; dibujar(); }
    else if (t.id === "actualizar") abrirDialogo();
    else if (t.id === "ia-probar") {
      const prov = $("#op-proveedor").value;
      const cuerpo = { proveedor: prov, clave: $("#ia-clave")?.value || "" };
      if ($("#ia-alta-pin")) {
        cuerpo.contrasena = $("#ia-alta-pin").value;
        cuerpo.preguntas = [$("#ia-alta-p1").value, $("#ia-alta-p2").value];
        cuerpo.respuestas = [$("#ia-alta-r1").value, $("#ia-alta-r2").value];
      }
      await accionIA(t, "Probando…", async () => {
        const r = await enviarIA("/api/ia/probar", cuerpo);
        aplicarEstadoIA(r.ia, prov);
        iaUI.editando = false;
        iaUI.verificado = prov;
        iaUI.avisoPrueba = r.aviso || "";
      });
    } else if (t.id === "ia-probar-actual") {
      const prov = $("#op-proveedor").value;
      await accionIA(t, "Probando…", async () => {
        const r = await enviarIA("/api/ia/probar", { proveedor: prov });
        aplicarEstadoIA(r.ia, prov);
        iaUI.verificado = prov;
        iaUI.avisoPrueba = r.aviso || "";
      });
    } else if (t.id === "ia-desbloquear") {
      const prov = $("#op-proveedor").value;
      const contrasena = $("#ia-pin")?.value || "";
      await accionIA(t, "Abriendo…", async () => {
        const r = await enviarIA("/api/ia/desbloquear", { contrasena });
        aplicarEstadoIA(r.ia, prov);
      });
    } else if (t.id === "ia-ir-recuperar") {
      await accionIA(t, "Cargando…", async () => {
        const resp = await fetch("/api/ia/preguntas");
        const datos = await resp.json().catch(() => ({}));
        if (!resp.ok) throw new Error(datos.error || "No se pudieron cargar las preguntas.");
        iaUI.preguntas = datos.preguntas;
        iaUI.recuperando = true;
      });
    } else if (t.id === "ia-recuperar") {
      const prov = $("#op-proveedor").value;
      const respuestas = [$("#ia-rec-r1")?.value || "", $("#ia-rec-r2")?.value || ""];
      const nueva_contrasena = $("#ia-rec-pin")?.value || "";
      await accionIA(t, "Verificando…", async () => {
        const r = await enviarIA("/api/ia/recuperar", { respuestas, nueva_contrasena });
        aplicarEstadoIA(r.ia, prov);
        iaUI.recuperando = false;
        iaUI.preguntas = null;
      });
    } else if (t.id === "ia-volver") { iaUI.recuperando = false; iaUI.error = ""; avisoIA(); }
    else if (t.id === "ia-cambiar") { iaUI.editando = true; iaUI.error = ""; iaUI.avisoPrueba = ""; avisoIA(); }
    else if (t.id === "ia-cancelar-edicion") { iaUI.editando = false; iaUI.error = ""; avisoIA(); }
    else if (t.id === "ia-quitar") {
      const prov = $("#op-proveedor").value;
      await accionIA(t, "Quitando…", async () => {
        const r = await enviarIA("/api/ia/borrar", { proveedor: prov });
        aplicarEstadoIA(r.ia, prov);
        iaUI.verificado = null;
      });
    } else if (t.id === "ia-borrar-todo") {
      if (!confirm("¿Seguro que querés borrar todas las claves de IA guardadas en esta PC?")) return;
      const prov = $("#op-proveedor").value;
      await accionIA(t, "Borrando…", async () => {
        const r = await enviarIA("/api/ia/borrar", { todas: true });
        aplicarEstadoIA(r.ia, prov);
        iaUI.recuperando = false;
        iaUI.preguntas = null;
        iaUI.verificado = null;
      });
    }
    else if (t.id === "primero") generar(false, true);
    else if (t.id === "sim-reset") { vista.sim = null; dibujar(); }
    else if (t.id === "aprobar") { await enviar("/api/aprobar", { corrida: D.corrida }); await cargar(); }
    else if (t.id === "ver-actividad") { abrirActividad(); }
    else if (t.id === "cerrar-actividad") {
      if (fuenteSSE) { fuenteSSE.close(); fuenteSSE = null; }
      $("#dialogo-actividad")?.close();
    }
    else if (t.id === "tema") {
      const raiz = document.documentElement;
      const oscuro = raiz.dataset.theme ? raiz.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
      raiz.dataset.theme = oscuro ? "light" : "dark";
      try { localStorage.setItem("tema", raiz.dataset.theme); } catch (err) { /* sin almacenamiento */ }
    }
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Enter" && e.target.dataset?.orden) e.target.click();
    else if (e.key === "Enter" && e.target.closest?.("#ia-panel") && e.target.tagName === "INPUT") {
      e.preventDefault();
      ($("#ia-probar") || $("#ia-desbloquear") || $("#ia-recuperar"))?.click();
    }
  });
  document.addEventListener("change", e => {
    if (e.target.id === "op-ia" || e.target.id === "op-proveedor") {
      if (e.target.id === "op-proveedor") {
        try { localStorage.setItem("inversor.ia", e.target.value); } catch (err) { /* sin almacenamiento */ }
        iaUI.editando = false;
        iaUI.verificado = null;
        iaUI.avisoPrueba = "";
        iaUI.error = "";
      }
      avisoIA();
    } else if (e.target.id === "tema-accion") { vista.tema = e.target.value; dibujar(); }
    else if (e.target.id === "bono") { vista.bono = e.target.value; dibujar(); }
    else if (e.target.id === "monto-bono") { vista.montoBono = Math.max(0, Number(e.target.value) || 0); dibujar(); }
  });
  document.addEventListener("input", e => {
    const k = e.target.dataset?.sim, c = e.target.dataset?.peso;
    if (!k && !c) return;
    if (k) vista.sim[k] = e.target.value;
    else { vista.sim.pesos[c] = Number(e.target.value); e.target.nextElementSibling.textContent = `${e.target.value}%`; }
    clearTimeout(esperaSim);
    esperaSim = setTimeout(simular, 350);
  });
  document.addEventListener("pointermove", e => {
    const t = e.target.closest?.("[data-globo]");
    const g = $("#globo");
    if (!t) return;
    const [titulo, valor] = t.dataset.globo.split("|");
    g.innerHTML = `<b>${esc(titulo)}</b>${esc(valor)}`;
    g.hidden = false;
    g.style.left = `${Math.min(e.clientX + 14, innerWidth - g.offsetWidth - 8)}px`;
    g.style.top = `${e.clientY + 14}px`;
  });
  document.addEventListener("pointerout", e => { if (e.target.closest?.("[data-globo]")) G.ocultar(); });
  $("#dialogo").addEventListener("close", () => {
    const ok = $("#dialogo").returnValue === "ok";
    $("#dialogo").returnValue = "";
    $("#ia-panel").innerHTML = "";
    if (ok) generar($("#op-ia").checked, $("#op-datos").checked, $("#op-proveedor").value || null);
  });
  window.addEventListener("hashchange", () => { dibujar(); window.scrollTo(0, 0); $("#contenido").focus({ preventScroll: true }); });
  let ancho = window.innerWidth, espera = null;
  window.addEventListener("resize", () => {
    if (window.innerWidth === ancho) return;
    ancho = window.innerWidth;
    clearTimeout(espera);
    espera = setTimeout(dibujar, 200);
  });

  async function enviarV1(ruta, cuerpo) {
    const cab = { "Content-Type": "application/json", "X-Inversor": "1" };
    const resp = await fetch(ruta, {
      method: "POST",
      headers: cab,
      body: JSON.stringify(cuerpo || {}),
    });
    const texto = await resp.text();
    const datos = texto ? JSON.parse(texto) : {};
    if (!resp.ok) throw new Error(datos.detail || datos.title || "No se pudo completar la operación.");
    return datos;
  }

  async function revisarActualizacionYBienvenida() {
    const cajaAct = $("#aviso-actualizacion");
    const cajaBien = $("#aviso-bienvenida");
    if (cajaAct) {
      try {
        const est = await (await fetch("/api/v1/app/actualizacion")).json();
        cajaAct.replaceChildren();
        const fila = document.createElement("div");
        const titulo = document.createElement("b");
        const detalle = document.createElement("span");
        detalle.className = "suave";
        if (est.estado === "lista" && est.disponible) {
          titulo.textContent = `Inversor ${est.disponible} está lista para instalar. `;
          const btnAhora = document.createElement("button");
          btnAhora.type = "button";
          btnAhora.className = "boton primario chico";
          btnAhora.textContent = "Reiniciar y actualizar";
          btnAhora.addEventListener("click", async () => {
            try { await enviarV1("/api/v1/app/actualizacion/aplicacion", { momento: "ahora" }); }
            catch (err) { detalle.textContent = ` ${err.message}`; }
          });
          const btnDespues = document.createElement("button");
          btnDespues.type = "button";
          btnDespues.className = "boton chico fantasma";
          btnDespues.textContent = "Después";
          btnDespues.addEventListener("click", async () => {
            try {
              await enviarV1("/api/v1/app/actualizacion/aplicacion", { momento: "al_cerrar" });
              cajaAct.hidden = true;
            } catch (err) { detalle.textContent = ` ${err.message}`; }
          });
          fila.append(titulo, btnAhora, " ", btnDespues, detalle);
          cajaAct.appendChild(fila);
          cajaAct.hidden = false;
        } else if (est.modo !== "desarrollo") {
          titulo.textContent = `Sistema · Actualizaciones (v${est.version}) `;
          detalle.textContent = `Estado: ${est.estado} (${est.origen}) `;
          const btnBuscar = document.createElement("button");
          btnBuscar.type = "button";
          btnBuscar.className = "boton chico fantasma";
          btnBuscar.textContent = "Buscar ahora";
          btnBuscar.addEventListener("click", async () => {
            try {
              await enviarV1("/api/v1/app/actualizacion/busqueda", {});
              setTimeout(revisarActualizacionYBienvenida, 800);
            } catch (err) { detalle.textContent = ` ${err.message}`; }
          });
          const btnBorrar = document.createElement("button");
          btnBorrar.type = "button";
          btnBorrar.className = "boton chico fantasma";
          btnBorrar.textContent = "Borrar mis datos y claves";
          btnBorrar.addEventListener("click", async () => {
            const conf = prompt("Escribí BORRAR para eliminar todos tus datos y claves locales (se guarda respaldo previo):");
            if (conf !== "BORRAR") return;
            try { await enviarV1("/api/v1/sistema/borrado-total", { confirmacion: conf, guardar_respaldo: true }); }
            catch (err) { detalle.textContent = ` ${err.message}`; }
          });
          fila.append(titulo, detalle, btnBuscar, " ", btnBorrar);
          cajaAct.appendChild(fila);
          cajaAct.hidden = false;
        }
      } catch (e) { /* panel de actualización opcional */ }
    }
    try {
      const estIAv1 = await (await fetch("/api/v1/ia")).json();
      if (cajaBien && Array.isArray(estIAv1.proveedores)) {
        const cont = document.createElement("div");
        cont.className = "banner-ia-v1";
        const titulo = document.createElement("strong");
        titulo.textContent = `Pasarela IA (${estIAv1.gasto_mes_usd || "0"} / ${estIAv1.tope_mensual_usd || "0"} USD): `;
        cont.appendChild(titulo);
        for (const p of estIAv1.proveedores) {
          const badge = document.createElement("span");
          badge.textContent = ` ${p.proveedor}:${p.estado} `;
          cont.appendChild(badge);
        }
        cajaBien.appendChild(cont);
        cajaBien.hidden = false;
      }
    } catch (e) { /* estado IA v1 opcional */ }
    if (cajaBien) {
      try {
        const imp = await (await fetch("/api/v1/importacion/origen")).json();
        cajaBien.replaceChildren();
        if (imp.encontrado && !imp.ya_hay_datos) {
          const msg = document.createElement("b");
          msg.textContent = `Encontramos datos previos (${imp.corridas} informes) en ${imp.origen}. `;
          const btnImp = document.createElement("button");
          btnImp.type = "button";
          btnImp.className = "boton primario chico";
          btnImp.textContent = "Importar datos";
          btnImp.addEventListener("click", async () => {
            await enviarV1("/api/v1/importacion", {
              confirmado_reemplazo: false,
              reemplazar_accesos: (imp.accesos_viejos || []).length > 0,
            });
            location.reload();
          });
          cajaBien.append(msg, btnImp);
          cajaBien.hidden = false;
        }
      } catch (e) { /* importación opcional */ }
    }
  }

  (async () => {
    const matchK = /^#k=([^&]+)/.exec(location.hash);
    if (matchK) {
      const k = decodeURIComponent(matchK[1]);
      await fetch("/api/v1/sesion", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Inversor": "1" },
        body: JSON.stringify({ k }),
      }).catch(() => {});
      history.replaceState(null, "", location.pathname + location.search);
    }
    await cargar();
    revisarActualizacionYBienvenida();
    try { if ((await (await fetch("/api/progreso")).json()).corriendo) seguir(); } catch (e) { /* ya se avisó */ }
  })();
})();
