/* Inicio interactivo y pestaña Planes. Calcula con `Motor` sobre el paquete que arma Python; al guardar,
   el servidor recalcula y sus números reemplazan a los de la vista previa. `Planes.crear(ui)` recibe las
   piezas de `app.js`. Todo texto que va al HTML pasa por `esc`. */
(function (raiz) {
  "use strict";
  const M = raiz.Motor;

  /* En el orden en que se dibujan: es el orden de los colores validado en claro y oscuro. */
  const COLORES = {
    mercado_amplio: ["var(--s1)", "#fff"], tecnologia_ia: ["var(--s2)", "#fff"], energia: ["var(--s3)", "#fff"],
    refugio: ["var(--s4)", "#0b0b0b"], bonos_usd: ["var(--s5)", "#fff"], pesos: ["var(--s6)", "#fff"],
    cripto: ["var(--s7)", "#fff"], acciones_ar: ["var(--s8)", "#fff"],
    dolares: ["var(--gris1)", "#0b0b0b"], liquidez: ["var(--gris2)", "var(--tinta)"],
  };
  const ORDEN = Object.keys(COLORES);
  const NOMBRE_PLAN = { largo: "Largo plazo", moderado: "Moderado", alto: "Alto" };
  const COMPONENTES = {
    carry: "Interés si el precio acompaña la tasa", perdida_esperada: "Riesgo de incumplimiento", costo: "Costos",
    carry_en_pesos: "Rinde en pesos", efecto_dolar: "Efecto esperado del dólar", tasa_sin_riesgo: "Tasa sin riesgo",
    prima: "Prima de mercado", inclinacion: "Ajuste por regla aprobada",
  };
  const ESTADOS = {
    aprobado: ["bueno", "✓ Pasó la prueba histórica"], evidencia_debil: ["aviso", "⚠ Evidencia débil"],
    inclinaciones_apagadas: ["aviso", "⚠ Sin ventaja demostrada"], sin_validar: ["aviso", "⚠ Sin probar todavía"],
  };
  const CLAVE = "inversor.plan";
  const SOLO_DEL_MONTO = /^(Orden grande|El monto no alcanza)/;

  function crear(ui) {
    const { esc, num, pct, fecha, mesLargo, tarjeta, tabla, grafico, leyenda, chip } = ui;
    const $ = (s) => document.querySelector(s);
    const $$ = (s) => [...document.querySelectorAll(s)];

    let paquete = null, estado = null, guardados = [], acierto = null, revisar = [];
    let deServidor = null, mensaje = "", avisoAjuste = "";
    let arrastre = null, cuadro = 0, espera = null, ajusteAbierto = false;

    /* ---------- datos y estado ---------- */

    const listo = () => Boolean(paquete && paquete.estado === "ok" && estado);
    const horizonteDe = () => (estado.plan === "largo" ? 12 : estado.horizonte);
    const montoGuardado = (D) => D.aporte_del_mes?.monto || D.recomendacion.aporte;

    async function cargar() {
      try {
        const r = await fetch("/api/plan/paquete");
        paquete = r.ok ? await r.json() : null;
      } catch (e) { paquete = null; }
      await cargarGuardados();
      deServidor = null;
      mensaje = "";
      restaurar();
    }
    async function cargarGuardados() {
      let r = {};
      try { r = await (await fetch("/api/planes")).json(); } catch (e) { /* sin lista, el resto funciona */ }
      guardados = r.planes || [];
      acierto = r.acierto || null;
      revisar = r.avisos || [];
    }
    function restaurar() {
      const D = ui.datos();
      if (!D) { estado = null; return; }
      const guardado = montoGuardado(D);
      let previo = null;
      try { previo = JSON.parse(sessionStorage.getItem(CLAVE)); } catch (e) { /* sin almacenamiento */ }
      estado = { monto_ars: guardado, moneda_vista: "ARS", plan: "largo", horizonte: 3, tope: null, manual: null,
        bloqueadas: [], ...(previo || {}) };
      if (!NOMBRE_PLAN[estado.plan]) estado.plan = "largo";
      if (estado.horizonte !== 6) estado.horizonte = 3;
      if (!previo || previo.guardado !== guardado || !(estado.monto_ars > 0)) estado.monto_ars = guardado;
      // Un tope o un ajuste hechos sobre otros datos ya no valen.
      if (!previo || previo.huella !== paquete?.huella) Object.assign(estado, { tope: null, manual: null, bloqueadas: [] });
      estado.guardado = guardado;
      estado.huella = paquete?.huella;
    }
    function recordar() {
      try { sessionStorage.setItem(CLAVE, JSON.stringify(estado)); } catch (e) { /* sin almacenamiento */ }
    }

    function resultado() {
      if (deServidor) return deServidor;
      try {
        return M.calcular(paquete, estado);
      } catch (e) {
        Object.assign(estado, { tope: null, manual: null });
        try { return M.calcular(paquete, estado); } catch (otro) {
          return { estado: "sin_plan", motivo: otro.message, infracciones: [], avisos: [], posiciones: [], compras: [], clases: {} };
        }
      }
    }

    /* ---------- formatos ---------- */

    const plata = (x, signo, simbolo) => {
      if (x === null || x === undefined) return "s/d";
      const d = x !== 0 && Math.abs(x) < 10 ? 2 : 0;
      const cero = Math.abs(x) < 0.005;
      return `${cero || !signo && x >= 0 ? "" : x < 0 ? "−" : "+"}${simbolo}${num(Math.abs(x), d)}`;
    };
    const enPesos = (x, signo) => plata(x, signo, "$");
    const enUsd = (x, signo) => plata(x, signo, "US$");
    const porc = (x) => pct(x, true);
    const punto = (c) => `<span class="punto" style="background:${COLORES[c][0]}"></span>`;
    const nombreTicker = (t) => (t === "LIQUIDEZ" ? "Caución / money market" : t === "DOLARES" ? "Dólares (por MEP)" : t);
    const clasesDe = (r) => ORDEN.filter((c) => (r.clases[c] || 0) > 0);
    const textoClases = (pesosPorClase) => ORDEN.filter((c) => pesosPorClase[c] > 0)
      .map((c) => ({ nombre: M.NOMBRES[c], color: COLORES[c][0], valor: `${num(pesosPorClase[c], pesosPorClase[c] % 1 ? 1 : 0)}%` }));

    function titulo(r) {
      if (r.manual) return "Tu ajuste (no es el plan del sistema)";
      if (estado.plan === "largo") return "Tu plan de largo plazo";
      const base = `Plan ${NOMBRE_PLAN[estado.plan].toLowerCase()} a ${estado.horizonte} meses`;
      return estado.tope === null ? base : `${base}, con menos riesgo que el tope`;
    }
    function motivoDe(posicion) {
      if (estado.plan === "largo" && !estado.manual) {
        const fila = ui.datos().recomendacion.filas.find((f) => f.ticker === posicion.ticker);
        if (fila) return fila.motivo;
      }
      const e = paquete.expectativas[String(horizonteDe())][posicion.ticker];
      return `${M.REGLAS_CLASE[posicion.clase]}.${e ? " " + e.texto : ""}`;
    }
    function avisosDe(r) {
      const sistema = r.manual || estado.plan === "largo" ? paquete.avisos
        : (paquete.plan[estado.plan][String(estado.horizonte)].avisos || []).filter((a) => !SOLO_DEL_MONTO.test(a));
      return [...new Set([...r.avisos.filter((a) => SOLO_DEL_MONTO.test(a)), ...sistema])];
    }

    /* ---------- controles ---------- */

    function selectores() {
      const boton = (atributo, valor, texto, activo, apagado) =>
        `<button type="button" ${atributo}="${valor}" aria-pressed="${activo}" ${apagado ? "disabled" : ""}>${texto}</button>`;
      return `<div class="controles">
        <div class="control"><span class="suave">Plan</span><span class="pestanas" role="group" aria-label="Plan">
          ${Object.entries(NOMBRE_PLAN).map(([k, n]) => boton("data-plan", k, n, estado.plan === k)).join("")}</span></div>
        <div class="control"><span class="suave">Plazo</span><span class="pestanas" role="group" aria-label="Plazo">
          ${[3, 6].map((h) => boton("data-horizonte", h, `${h} meses`, estado.plan !== "largo" && estado.horizonte === h, estado.plan === "largo")).join("")}</span></div>
      </div>`;
    }

    function limitesDeRiesgo() {
      if (estado.plan === "largo") return null;
      const t = paquete.topes[estado.plan][String(estado.horizonte)];
      if (t.minimo === null || t.maximo === null) return null;
      const min = Math.ceil(t.minimo * 1000 - 1e-9), max = Math.floor(t.maximo * 1000 + 1e-9);
      return min < max ? { min, max } : null;
    }
    function riesgo() {
      if (estado.plan === "largo") return `<p class="nota">El plan de largo plazo no tiene plazo: su riesgo se muestra a 12 meses.</p>`;
      const l = limitesDeRiesgo();
      if (!l) return "";
      const valor = estado.tope === null ? l.max : Math.round(estado.tope * 1000);
      const refs = paquete.referencias[String(estado.horizonte)]
        .map((x) => ({ ...x, v: Math.floor(x.cvar * 1000 + 1e-9) }))
        .filter((x) => x.v >= l.min && x.v <= l.max);
      const corto = (x) => (x.clave === "largo" ? "como tu largo plazo"
        : `como ${x.nombre.replace("letra del Tesoro de EE.UU.", "letras de EE.UU.").replace(/^100% /, "")}`);
      return `<div class="riesgo">
        <label for="riesgo"><b>Riesgo que aceptas</b> <span class="suave">pérdida promedio en el 5% de los peores casos</span></label>
        <div class="riesgo-fila">
          <div class="riesgo-barra"><input type="range" id="riesgo" min="${l.min}" max="${l.max}" step="1" value="${valor}">
            ${refs.map((x) => `<i style="left:${((x.v - l.min) / (l.max - l.min) * 100).toFixed(1)}%"></i>`).join("")}</div>
          <output id="riesgo-valor" for="riesgo">${num(valor / 10, 1)}%</output>
        </div>
        <div class="marcas">${refs.map((x) => `<button type="button" class="marca-ref" data-tope="${x.v}">${esc(corto(x))} · ${num(x.v / 10, 1)}%</button>`).join("")}</div>
        <p id="riesgo-frase" class="suave"></p>
      </div>`;
    }
    function actualizarRiesgo(r) {
      const caja = $("#riesgo");
      if (!caja || !r.metricas) return;
      const d = M.enDinero(r.metricas, estado.monto_ars, paquete.ccl);
      const frase = `En el 5% de los peores casos perderías en promedio ${enPesos(Math.max(d.cvar.ars, 0))} (${enUsd(Math.max(d.cvar.usd, 0))}) de tu monto.`;
      $("#riesgo-frase").textContent = frase;
      const tope = Number(caja.value) / 10;
      $("#riesgo-valor").textContent = `${num(tope, 1)}%`;
      caja.setAttribute("aria-valuetext", `Hasta ${num(tope, 1)}% de pérdida. ${frase}`);
    }

    /* ---------- resultado ---------- */

    function barra(r) {
      const partes = clasesDe(r);
      return `<div class="segmentada" role="img" aria-label="${esc(partes.map((c) => `${M.NOMBRES[c]} ${num(r.clases[c])}%`).join(", "))}">${partes.map((c) =>
        `<span style="flex:${r.clases[c]} 1 0;background:${COLORES[c][0]};color:${COLORES[c][1]}" data-globo="${esc(M.NOMBRES[c])}|${num(r.clases[c], 1)}%">${r.clases[c] >= 8 ? num(r.clases[c]) + "%" : ""}</span>`).join("")}</div>`
        + leyenda(partes.map((c) => ({ nombre: `${M.NOMBRES[c]} ${num(r.clases[c], r.clases[c] % 1 ? 1 : 0)}%`, color: COLORES[c][0] })), true);
    }
    function mosaicos(r) {
      const m = r.metricas, d = M.enDinero(m, estado.monto_ars, paquete.ccl), h = horizonteDe();
      const mosaico = (etiqueta, valor, detalle) => `<div class="mosaico plano"><div class="etiqueta">${etiqueta}</div><div class="valor">${valor}</div><div class="delta neutro">${detalle}</div></div>`;
      return `<div class="rejilla cuatro">
        ${mosaico(`Resultado esperado a ${h} meses`, enUsd(d.esperado.usd, true), `${enPesos(d.esperado.ars, true)} · ${porc(m.esperado)} en dólares`)}
        ${mosaico("Rango probable (8 de cada 10)", `<span class="chico">${enUsd(d.p10.usd, true)} a ${enUsd(d.p90.usd, true)}</span>`, `${porc(m.p10)} a ${porc(m.p90)}`)}
        ${mosaico("Probabilidad de perder en dólares", pct(m.prob_perdida, false, 0), "según los escenarios del plazo")}
        ${mosaico("En el 5% peor, en promedio", enUsd(-d.cvar.usd, true), `${enPesos(-d.cvar.ars, true)} · ${porc(-m.cvar)}`)}
      </div>`;
    }
    function comparado(r) {
      const refs = paquete.referencias[String(horizonteDe())].filter((x) => !(estado.plan === "largo" && x.clave === "largo"));
      const filas = [{ nombre: r.manual ? "Tu ajuste" : "Este plan", esperado: r.metricas.esperado, cvar: r.metricas.cvar, propio: true }, ...refs];
      return `<div class="comparado">${tabla("comparado", [
        { t: "Comparado con", texto: true, h: (x) => (x.propio ? `<b>${esc(x.nombre)}</b>` : esc(x.nombre)) },
        { t: "Esperado", h: (x) => porc(x.esperado) },
        { t: "En el 5% peor", h: (x) => porc(-x.cvar) },
      ], filas)}</div>`;
    }
    function contribuciones(r) {
      const todas = Object.entries(r.metricas.contribuciones);
      const suman = ORDEN.map((c) => [c, r.metricas.contribuciones[c] || 0]).filter(([, v]) => v > 1e-6);
      const total = suman.reduce((a, [, v]) => a + v, 0);
      if (!total) return "";
      const restan = todas.filter(([, v]) => v < -1e-6).map(([c]) => M.NOMBRES[c]);
      return `<h3>De dónde sale el riesgo</h3>
        <div class="segmentada fina" role="img" aria-label="${esc(suman.map(([c, v]) => `${M.NOMBRES[c]} ${num(v / total * 100)}%`).join(", "))}">${suman.map(([c, v]) =>
          `<span style="flex:${v / total} 1 0;background:${COLORES[c][0]};color:${COLORES[c][1]}" data-globo="${esc(M.NOMBRES[c])}|${num(v / total * 100)}% de la pérdida en el peor 5%">${v / total >= 0.1 ? num(v / total * 100) + "%" : ""}</span>`).join("")}</div>
        <p class="nota">Reparto de la pérdida del 5% peor entre las clases.${restan.length ? ` Restan riesgo: ${esc(restan.join(", "))}.` : ""}</p>`;
    }
    function listaDeAvisos(avisos) {
      if (!avisos.length) return "";
      const delMonto = avisos.filter((a) => SOLO_DEL_MONTO.test(a)), resto = avisos.filter((a) => !SOLO_DEL_MONTO.test(a));
      const ul = (x) => `<ul>${x.map((a) => `<li>${esc(a)}</li>`).join("")}</ul>`;
      return `${delMonto.length ? `<div class="alerta">${ul(delMonto)}</div>` : ""}
        ${resto.length ? `<details><summary>${resto.length} aviso${resto.length > 1 ? "s" : ""} sobre este plan</summary>${ul(resto)}</details>` : ""}`;
    }
    function infracciones(r) {
      return r.infracciones.length ? `<div class="alerta critica" role="alert"><b>✕ No respeta tus límites</b><ul>${r.infracciones.map((x) => `<li>${esc(x.texto)}</li>`).join("")}</ul></div>` : "";
    }
    function vistaResultado(r) {
      const cabecera = `<header><h2>${esc(titulo(r))}</h2><span class="fuente">Datos al ${fecha(paquete.fecha)}</span></header>`;
      if (r.estado !== "ok" || !r.metricas) {
        return `<section class="tarjeta">${cabecera}<div class="alerta"><b>No hay plan para estos datos.</b> ${esc(r.motivo)}</div>
          <p class="nota">Puedes mirar el plan de largo plazo o armar tu propio reparto en “Ajustar a mano”.</p></section>`;
      }
      return `<section class="tarjeta">${cabecera}${barra(r)}${infracciones(r)}${mosaicos(r)}${comparado(r)}${contribuciones(r)}
        ${listaDeAvisos(avisosDe(r))}
        <div class="botonera">
          <button type="button" class="boton primario" id="guardar-plan" ${r.infracciones.length ? "disabled" : ""}>Guardar este plan</button>
          <button type="button" class="boton" id="copiar-ordenes">Copiar órdenes</button>
          <a class="boton" href="#planes">Ver justificación</a>
          <span class="nota" role="status">${esc(mensaje)}</span>
        </div>
        <p class="nota">${esc(paquete.aviso)}</p></section>`;
    }

    /* ---------- compras ---------- */

    function tablaCompras(r) {
      const compra = Object.fromEntries(r.compras.map((c) => [c.ticker, c]));
      const unidad = (t) => paquete.instrumentos[t]?.unidad || "";
      return tabla("compras", [
        { t: "Instrumento", texto: true, v: (p) => p.ticker, h: (p) => `${punto(p.clase)}<b>${esc(nombreTicker(p.ticker))}</b>` },
        { t: "Peso", v: (p) => p.peso, h: (p) => `${num(p.peso, 1)}%` },
        { t: "Cantidad", h: (p) => compra[p.ticker].cantidad === null ? "—" : `${num(compra[p.ticker].cantidad)} <span class="suave">${esc(unidad(p.ticker))}</span>` },
        { t: "Precio aprox.", h: (p) => compra[p.ticker].precio ? `$${num(compra[p.ticker].precio, 2)}` : "—" },
        { t: "Monto", v: (p) => compra[p.ticker].monto, h: (p) => enPesos(compra[p.ticker].monto) },
        { t: "Motivo", largo: true, h: (p) => esc(motivoDe(p)) + (compra[p.ticker].nota ? `<br><span class="delta malo">${esc(compra[p.ticker].nota)}</span>` : "") },
      ], r.posiciones);
    }
    function vistaCompras(r) {
      if (!r.posiciones.length) return "";
      const extra = [r.sin_asignar >= 1 ? `Sin asignar: ${enPesos(r.sin_asignar)}.` : "",
        r.costo_estimado >= 1 ? `Costo estimado de entrar y salir: ${enPesos(r.costo_estimado)}.` : ""].filter(Boolean).join(" ");
      return tarjeta("Qué comprar", `${tablaCompras(r)}<p class="nota">${esc(extra)} CEDEARs en unidades; bonos y letras en nominales. Los precios son de referencia: confírmalos en tu broker antes de operar. Este programa no envía órdenes.</p>`, "Precios: data912, ArgentinaDatos");
    }
    function textoOrdenes(r) {
      const lineas = [`Inversor · ${titulo(r)} · datos al ${fecha(paquete.fecha)} · monto ${enPesos(estado.monto_ars)}`, paquete.aviso, ""];
      for (const c of r.compras) {
        if (c.ticker === "LIQUIDEZ") lineas.push(`Dejar en caución o money market: ${enPesos(c.monto)}`);
        else if (c.cantidad) lineas.push(`Comprar ${num(c.cantidad)} ${paquete.instrumentos[c.ticker].unidad} de ${nombreTicker(c.ticker)} (aprox. $${num(c.precio, 2)} c/u, ${enPesos(c.monto)})`);
        else lineas.push(`${nombreTicker(c.ticker)}: ${c.nota}`);
      }
      return lineas.join("\n");
    }

    /* ---------- ajuste a mano ---------- */

    const vectorDe = (r) => M.CLASES.map((c) => r.clases[c] || 0);
    const limitesActuales = () => paquete.limites[estado.plan][String(horizonteDe())];

    function vistaAjuste(r) {
      const limites = limitesActuales();
      const w = M.enteros(r.metricas ? vectorDe(r) : M.CLASES.map((c) => (c === "liquidez" ? 100 : 0)));
      const filas = ORDEN.filter((c) => limites.max_clase[c] > 0 || w[M.CLASES.indexOf(c)] > 0).map((c) => {
        const valor = w[M.CLASES.indexOf(c)], fija = estado.bloqueadas.includes(c);
        return `<div class="ajuste-fila">
          <label for="aj-${c}">${punto(c)}${esc(M.NOMBRES[c])} <small class="suave">máx. ${num(limites.max_clase[c])}%</small></label>
          <input type="range" id="aj-${c}" data-clase="${c}" min="0" max="100" step="1" value="${valor}" aria-valuetext="${valor}%" ${fija ? "disabled" : ""}>
          <output>${valor}%</output>
          <button type="button" class="candado" data-candado="${c}" aria-pressed="${fija}" title="Fijar este peso" aria-label="Fijar ${esc(M.NOMBRES[c])}">${fija ? "🔒" : "🔓"}</button>
        </div>`;
      }).join("");
      return `${filas}<div id="ajuste-errores" class="delta malo" role="alert"></div><p id="ajuste-aviso" class="nota" role="status"></p>
        <p class="nota">Tus límites para este plan: renta variable hasta ${num(limites.renta_variable)}%, riesgo argentino hasta ${num(limites.argentina)}%, deuda del Tesoro argentino hasta ${num(limites.tesoro)}%, liquidez desde ${num(limites.liquidez_minima)}%.</p>
        <button type="button" class="boton" id="volver-sugerido" ${estado.manual ? "" : "disabled"}>Volver al sugerido</button>`;
    }
    function actualizarAjuste(r) {
      if (!$("#ajuste-caja")) return;
      const w = M.enteros(r.metricas ? vectorDe(r) : M.CLASES.map((c) => (c === "liquidez" ? 100 : 0)));
      for (const input of $$("#ajuste-caja [data-clase]")) {
        const valor = w[M.CLASES.indexOf(input.dataset.clase)];
        input.value = valor;
        input.setAttribute("aria-valuetext", `${valor}%`);
        input.nextElementSibling.textContent = `${valor}%`;
        input.closest(".ajuste-fila").classList.toggle("mal", r.infracciones.some((x) => x.clave === input.dataset.clase));
      }
      $("#ajuste-errores").innerHTML = r.infracciones.map((x) => `<div>✕ ${esc(x.texto)}</div>`).join("");
      $("#ajuste-aviso").textContent = avisoAjuste;
      $("#volver-sugerido").disabled = !estado.manual;
    }

    /* ---------- monto ---------- */

    const montoEnVista = () => (estado.moneda_vista === "USD" ? estado.monto_ars / paquete.ccl : estado.monto_ars);
    const textoMonto = () => {
      const x = montoEnVista();
      return num(x, Math.abs(x - Math.round(x)) < 0.005 ? 0 : 2);
    };
    function actualizarMonto() {
      if (!$("#monto")) return;
      $("#monto-equivale").textContent = estado.moneda_vista === "USD"
        ? `≈ ${enPesos(estado.monto_ars)} al CCL de $${num(paquete.ccl)}`
        : `≈ ${enUsd(estado.monto_ars / paquete.ccl)} al CCL de $${num(paquete.ccl)}`;
      $("#monto-guardar").hidden = Math.abs(estado.monto_ars - estado.guardado) < 0.5;
    }
    function leerCampoMonto(texto) {
      const leido = M.leerMonto(texto);
      const error = $("#monto-error");
      const moneda = leido && (leido.moneda || estado.moneda_vista);
      const ars = leido && (moneda === "USD" ? leido.monto * paquete.ccl : leido.monto);
      if (!leido || !(ars >= 1 && ars < 1e10)) {
        error.textContent = "Escribe un monto entre $1 y $10.000.000.000, por ejemplo 500.000.";
        return;
      }
      error.textContent = "";
      cambiar({ monto_ars: ars, moneda_vista: moneda });
      marcarMoneda();  // si escribió "US$ 2.000", el selector acompaña
    }
    function marcarMoneda() {
      for (const b of $$("[data-moneda]")) b.setAttribute("aria-pressed", b.dataset.moneda === estado.moneda_vista);
    }
    async function guardarMonto() {
      const D = ui.datos();
      const mes = D.aporte_del_mes?.mes || D.fecha.slice(0, 7);
      try {
        D.aporte_del_mes = await ui.enviar("/api/aporte", { mes, monto: Math.round(estado.monto_ars * 100) / 100 });
        estado.guardado = D.aporte_del_mes.monto;
        $("#monto-error").textContent = "";
        mensaje = `Guardado como tu aporte de ${mesLargo(`${mes}-01`).split(" de ")[0]}.`;
        pintar();
      } catch (e) { $("#monto-error").textContent = e.message; }
    }

    /* Planes que guardó el usuario y que hoy tienen un motivo para revisarse. */
    function avisoDeRevision() {
      return revisar.length ? `<div class="alerta" role="alert"><b>⚠ Tienes planes para revisar</b><ul>${revisar.map((a) => `<li>${esc(a)}</li>`).join("")}</ul><a href="#planes">Ver planes guardados</a></div>` : "";
    }

    /* ---------- inicio ("Este mes") ---------- */

    function inicio(acciones) {
      const D = ui.datos();
      const r = resultado();
      const mes = D.aporte_del_mes?.mes || D.fecha.slice(0, 7);
      const moneda = (k, t) => `<button type="button" data-moneda="${k}" aria-pressed="${estado.moneda_vista === k}">${t}</button>`;
      ui.despues(() => { actualizarMonto(); actualizarRiesgo(resultado()); actualizarAjuste(resultado()); });
      return `${avisoDeRevision()}<section class="tarjeta inicio">
          <div class="heroe">
            <div>
              <label class="suave" for="monto">Tu aporte de ${mesLargo(`${mes}-01`).split(" de ")[0]}</label>
              <div class="monto-fila">
                <span class="pestanas" role="group" aria-label="Moneda del monto">${moneda("ARS", "$")}${moneda("USD", "US$")}</span>
                <input id="monto" class="cifra" type="text" inputmode="decimal" autocomplete="off" value="${esc(textoMonto())}">
                <button type="button" class="boton primario" id="monto-guardar" hidden>Guardar monto</button>
              </div>
              <p class="suave" id="monto-equivale"></p>
              <p class="delta malo" id="monto-error" role="alert"></p>
            </div>
            <div class="acciones">${acciones}</div>
          </div>
          ${selectores()}
          <div id="riesgo-caja">${riesgo()}</div>
        </section>
        <div id="plan-resultado">${vistaResultado(r)}</div>
        <section class="tarjeta"><details id="ajuste" ${ajusteAbierto || estado.manual ? "open" : ""}><summary>Ajustar a mano</summary><div id="ajuste-caja">${vistaAjuste(r)}</div></details></section>
        <div id="plan-compras">${vistaCompras(r)}</div>
        <p id="anuncio" class="oculto" aria-live="polite"></p>`;
    }

    /* ---------- pestaña Planes ---------- */

    function sinPlanes() {
      const motivo = paquete ? `<div class="alerta">${esc(paquete.motivo)}</div>` : "";
      return tarjeta("Planes a 3 y 6 meses", `${motivo}<p>Todavía no hay planes calculados. Se arman con los datos ya descargados; la primera vez además se prueban contra la historia y tarda un par de minutos. No tiene costo.</p>
        <p style="margin-top:12px"><button type="button" class="boton primario" id="generar-planes">Armar los planes</button></p>`);
    }

    function filaDeValidacion() {
      return (paquete.validacion.resultados || []).find((x) => x.perfil === estado.plan && x.horizonte === estado.horizonte);
    }
    function vistaValidacion() {
      if (estado.plan === "largo") return `<p class="nota">El plan de largo plazo se prueba en la pestaña <a href="#estrategias">Estrategias</a>.</p>`;
      const v = paquete.validacion, fila = filaDeValidacion();
      const [clase, texto] = ESTADOS[(fila || v).estado] || ESTADOS.sin_validar;
      if (!fila || fila.independientes === undefined) {
        return `<p>${chip(clase, texto)}</p><p class="nota">Este plan todavía no pasó por la prueba histórica: no sabemos cómo le habría ido.</p>`;
      }
      return `<p>${chip(clase, texto)}</p>
        <p class="nota">Probado en ${num(fila.decisiones)} decisiones pasadas (${num(fila.independientes)} independientes) sin mirar el futuro: perdió más de lo previsto ${num(fila.excesos_var)} ${fila.excesos_var === 1 ? "vez" : "veces"}; el resultado cayó dentro del rango probable el ${pct(fila.cobertura, false, 0)} de las veces (debería ser 80%); le ganó a su referencia el ${pct(fila.ganadas, false, 0)}. Resultado medio ${porc(fila.medio)} contra ${porc(fila.medio_referencia)}; peor caída ${porc(fila.caida)} contra ${porc(fila.caida_referencia)}.</p>`;
    }
    function tablaDeValidacion() {
      const v = paquete.validacion;
      const filas = (v.resultados || []).filter((x) => x.independientes !== undefined);
      if (!filas.length) return "";
      const si = (ok) => (ok ? chip("bueno", "✓") : chip("malo", "✕"));
      const reglas = Object.entries(v.reglas || {}).flatMap(([meses, r]) => Object.entries(r).map(([nombre, x]) =>
        `<li>${esc(nombre === "tendencia" ? "Tendencia" : "Sectores con más impulso")} a ${esc(meses)} meses: ${x.aprobada ? "aprobada" : "no aprobada"}${x.ventanas_ganadas === null ? "" : ` (ganó ${pct(x.ventanas_ganadas, false, 0)} de las ventanas)`}.</li>`)).join("");
      return tarjeta("Prueba histórica", tabla("validacion", [
        { t: "Plan", texto: true, h: (x) => `${esc(NOMBRE_PLAN[x.perfil])} ${num(x.horizonte)} m` },
        { t: "Decisiones", h: (x) => `${num(x.decisiones)} (${num(x.independientes)} indep.)` },
        { t: "Pérdidas mayores a lo previsto", h: (x) => num(x.excesos_var) },
        { t: "Riesgo", h: (x) => si(x.pasa_riesgo) },
        { t: "Dentro del rango", h: (x) => pct(x.cobertura, false, 0) },
        { t: "Rango", h: (x) => si(x.pasa_cobertura) },
        { t: "Le ganó a la referencia", h: (x) => pct(x.ganadas, false, 0) },
        { t: "Ventaja", h: (x) => si(x.pasa_valor) },
        { t: "Medio / ref.", h: (x) => `${porc(x.medio)} / ${porc(x.medio_referencia)}` },
        { t: "Peor caída / ref.", h: (x) => `${porc(x.caida)} / ${porc(x.caida_referencia)}` },
      ], filas) + (reglas ? `<h3>Reglas que podrían inclinar el plan</h3><ul>${reglas}</ul>` : "")
        + (v.notas || []).map((n) => `<p class="nota">${esc(n)}</p>`).join(""), `Hecha el ${fecha(v.fecha)}`);
    }

    function composicion(r) {
      return tarjeta("Composición", tablaCompras(r) + `<p class="nota">Monto: ${enPesos(estado.monto_ars)} (se cambia en <a href="#mes">Este mes</a>).</p>`);
    }

    function graficoFrontera(r) {
      if (estado.plan === "largo") return "";
      const h = String(estado.horizonte);
      const aPunto = (w, esperado, cvar) => ({ x: cvar * 100, y: esperado * 100,
        detalle: [{ nombre: "Esperado", valor: porc(esperado) }, { nombre: "En el 5% peor", valor: porc(-cvar) },
          ...textoClases(Object.fromEntries(M.CLASES.map((c, i) => [c, w[i]])))] });
      const puntos = paquete.frontera[estado.plan][h].map((p) => aPunto(p.w, p.esperado, p.cvar));
      if (!puntos.length) return "";
      const referencias = paquete.referencias[h].map((x) => ({ x: x.cvar * 100, y: x.esperado * 100,
        etiqueta: x.clave === "moderado" ? "50/50" : x.clave === "alto" ? "S&P 500" : "Largo plazo",
        detalle: [{ nombre: "Esperado", valor: porc(x.esperado) }, { nombre: "En el 5% peor", valor: porc(-x.cvar) }] }));
      const elegido = r.metricas ? { ...aPunto(vectorDe(r), r.metricas.esperado, r.metricas.cvar), etiqueta: r.manual ? "Tu ajuste" : "Plan elegido" } : null;
      const tope = (estado.tope ?? paquete.topes[estado.plan][h].maximo) * 100;
      const eje = (v) => `${num(v, Math.abs(v % 1) > 0.05 ? 1 : 0)}%`;
      const paso = Math.max(1, Math.ceil(puntos.length / 20));
      return tarjeta("Cuánto rinde cada nivel de riesgo",
        `<div class="leyenda"><span><i style="background:var(--s1)"></i>Mejores repartos posibles</span><span><i class="cuadro" style="background:var(--s2)"></i>${r.manual ? "Tu ajuste" : "Plan elegido"}</span><span><i class="cuadro hueco"></i>Referencias</span></div>`
        + grafico((c) => G.frontera(c, { puntos, elegido, referencias, tope, formato: eje, tituloX: "Pérdida promedio en el 5% peor" }))
        + `<details><summary>Ver tabla</summary><div class="tabla-caja"><table><thead><tr><th>En el 5% peor</th><th>Esperado</th><th class="texto">Reparto</th></tr></thead><tbody>${paquete.frontera[estado.plan][h]
          .filter((_, i, todos) => i % paso === 0 || i === todos.length - 1)
          .map((p) => `<tr><td>${porc(-p.cvar)}</td><td>${porc(p.esperado)}</td><td class="largo">${esc(textoClases(Object.fromEntries(M.CLASES.map((c, i) => [c, p.w[i]]))).map((x) => `${x.nombre} ${x.valor}`).join(", "))}</td></tr>`).join("")}</tbody></table></div></details>
        <p class="nota">Las referencias son carteras de comparación: no respetan tus límites y pueden quedar fuera de la línea.</p>`);
    }

    function graficoAbanico(r) {
      const m = r.metricas, H = horizonteDe(), base = estado.monto_ars / paquete.ccl;
      const meses = Array.from({ length: H + 1 }, (_, i) => i);
      const camino = (q) => meses.map((i) => base * (1 + m.esperado * i / H + (q - m.esperado) * Math.sqrt(i / H)));
      const serie = { p10: camino(m.p10), p50: camino(m.p50), p90: camino(m.p90) };
      const etiquetas = meses.map((i) => (i === 0 ? "hoy" : H > 6 ? (i % 3 === 0 ? `${i} m` : "") : `${i} m`));
      return tarjeta(`Cómo puede evolucionar en ${H} meses (US$)`,
        `<div class="leyenda"><span><i style="background:var(--s1)"></i>Escenario medio</span><span><i class="cuadro" style="background:var(--s1);opacity:.3"></i>8 de cada 10 casos</span><span><i style="background:var(--suave)"></i>Lo que pusiste</span></div>`
        + grafico((c) => G.abanicoPlan(c, { etiquetas, ...serie, base, formato: (v) => `US$${num(v, v < 100 ? 2 : 0)}` }))
        + `<details><summary>Ver tabla</summary><div class="tabla-caja"><table><thead><tr><th class="texto">Mes</th><th>Malo</th><th>Medio</th><th>Bueno</th></tr></thead><tbody>${meses.map((i) => `<tr><td class="texto">${i}</td><td>${enUsd(serie.p10[i])}</td><td>${enUsd(serie.p50[i])}</td><td>${enUsd(serie.p90[i])}</td></tr>`).join("")}</tbody></table></div></details>
        <p class="nota">Aproximación: el recorrido mes a mes se reparte con la raíz del tiempo; los extremos del plazo son los de los escenarios.</p>`);
    }

    function justificacion(r) {
      const h = String(horizonteDe());
      const e = paquete.escenarios[h];
      let comoSeElige = "El plan de largo plazo sale de tu perfil y las reglas mensuales.";
      if (r.manual) comoSeElige = "Estos pesos los elegiste tú: el sistema solo mide su riesgo.";
      else if (estado.plan !== "largo") {
        const t = paquete.topes[estado.plan][h];
        comoSeElige = `De los repartos que cumplen tus límites, se toma el de mayor rendimiento esperado que no pierda más de ${pct(estado.tope ?? t.defecto)} en el 5% peor (tope: ${t.referencia}). Entre los que quedan a menos de ${num(paquete.robustez * 100, 2)} puntos de ese rendimiento, el menos riesgoso.`;
      }
      const reglas = (paquete.validacion.reglas || {})[h];
      const aprobadas = reglas ? Object.values(reglas).filter((x) => x.aprobada).length : 0;
      const nodos = r.posiciones.map((p) => {
        const x = paquete.expectativas[h][p.ticker];
        const limite = limitesActuales().max_clase[p.clase];
        return `<details class="nodo"><summary>${punto(p.clase)}<b>${esc(nombreTicker(p.ticker))}</b> · ${num(p.peso, 1)}% · se espera ${porc(x.mu)}</summary>
          <ol class="arbol">
            <li><b>Datos</b><ul>${x.fuentes.map((f) => `<li>${esc(f)}</li>`).join("")}</ul></li>
            <li><b>Cálculo</b> <span class="suave">(confianza ${esc(x.confianza)})</span><p>${esc(x.texto)}</p>
              <ul>${Object.entries(x.componentes).filter(([k, v]) => k !== "inclinacion" || v).map(([k, v]) =>
                `<li>${esc(COMPONENTES[k] || k)}: ${k === "prima" && x.fuentes.includes("prima de mercado: s/d") ? "s/d (no se suma)" : porc(v)}</li>`).join("")}</ul></li>
            <li><b>Regla</b><p>${esc(M.REGLAS_CLASE[p.clase])}. La clase ${esc(M.NOMBRES[p.clase])} admite hasta ${num(limite)}%.</p></li>
            <li><b>Peso</b><p>${num(p.peso, 1)}% del monto: ${enPesos(estado.monto_ars * p.peso / 100)}.</p></li>
          </ol></details>`;
      }).join("");
      return tarjeta("Por qué estos pesos", `<p>${esc(comoSeElige)}</p>
        <p class="nota">Escenarios: ${num(e.historicos)} períodos reales de ${num(Number(h))} meses desde ${esc(e.desde)} más ${num(e.R.length - e.historicos)} de crisis. ${estado.plan === "largo" ? "" : aprobadas ? `${aprobadas} regla(s) aprobada(s) inclinan el rendimiento esperado.` : "Ninguna regla aprobó la prueba a este plazo: no se inclina el rendimiento esperado."}</p>${nodos}`, `Datos al ${fecha(paquete.fecha)}`);
    }

    function seguimiento(r) {
      const s = M.seguimiento(paquete, horizonteDe(), r.posiciones, r.metricas);
      const lista = (x) => `<ul>${x.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>`;
      const perder = [...s.perder.map((x) => x.texto),
        `El peor escenario medido es “${r.metricas.peor.nombre}”: ${porc(r.metricas.peor.valor)}.`];
      let sensibilidad = "";
      if (estado.plan !== "largo" && !r.manual) {
        const x = paquete.plan[estado.plan][String(estado.horizonte)].sensibilidad;
        if (x) {
          sensibilidad = tarjeta("Cuánto depende de los supuestos", `<p>${x.estable ? chip("bueno", "✓ Estable") : chip("aviso", "⚠ Sensible")}</p>
            <p>${x.por ? `El mayor cambio de un peso es de ${num(x.mayor_cambio_pp)} puntos, si ${esc(x.por.charAt(0).toLowerCase() + x.por.slice(1))}.` : "Mover el rendimiento esperado de cualquier clase no cambia el reparto."}</p>`);
        }
      }
      return `<div class="rejilla dos">${tarjeta("Qué tendría que pasar para perder", lista(perder))}
          ${tarjeta("Fechas que importan", `<ul>${s.calendario.map((x) => `<li><b>${fecha(x.fecha)}</b> · ${esc(x.texto)}</li>`).join("")}</ul>`)}</div>
        <div class="rejilla dos">${tarjeta("Cuándo revisar antes de tiempo", lista(s.disparadores.map((x) => x.texto)))}${sensibilidad}</div>`;
    }

    function planesGuardados() {
      if (!guardados.length) return tarjeta("Planes guardados", `<p class="suave">Todavía no guardaste ningún plan.</p>`);
      const fin = (x) => M.sumarMeses(x.fecha, x.horizonte);
      return tarjeta("Planes guardados", tabla("guardados", [
        { t: "Datos del", texto: true, v: (x) => x.fecha, h: (x) => fecha(x.fecha) },
        { t: "Plan", texto: true, h: (x) => `${esc(NOMBRE_PLAN[x.plan] || x.plan)} ${num(x.horizonte)} m` },
        { t: "Monto", v: (x) => x.monto, h: (x) => enPesos(x.monto) },
        { t: "Origen", texto: true, h: (x) => (x.origen === "ajuste" ? "Tu ajuste" : "Sistema") },
        { t: "Estado", texto: true, h: (x) => (x.cerrado ? `Cerrado el ${fecha(x.cerrado)}` : x.estado === "sin_plan" ? "Sin plan" : `En curso hasta ${fecha(fin(x))}`) },
        { t: "Resultado en US$", h: (x) => (x.resultado_usd === null || x.resultado_usd === undefined ? "—" : porc(x.resultado_usd)) },
        { t: "En el rango", h: (x) => (x.dentro_del_rango === null || x.dentro_del_rango === undefined ? "—" : x.dentro_del_rango ? chip("bueno", "✓ sí") : chip("malo", "✕ no")) },
        { t: "Para revisar", largo: true, h: (x) => (x.disparadores?.length ? esc(x.disparadores.join(" ")) : "—") },
      ], guardados.slice(0, 40)) + `<p class="nota">El resultado de un plan cerrado es en dólares, neto del costo estimado, con cupones cobrados. Se cierra en la primera actualización posterior al fin del plazo.</p>`);
    }

    function cuantoAcerto() {
      if (!acierto) return "";
      const titulo = "Cuánto acertó el sistema";
      if (!acierto.total.cerrados) return tarjeta(titulo, `<p class="suave">Todavía no venció ningún plan. Los primeros resultados reales aparecen 3 meses después de generarlos.</p>`);
      const parte = (n, de) => `${pct(n / de, false, 0)} <span class="suave">(${num(n)} de ${num(de)})</span>`;
      const filas = [...acierto.filas, { total: true, ...acierto.total }];
      return tarjeta(titulo, tabla("acierto", [
        { t: "Plan", texto: true, h: (x) => (x.total ? "<b>Todos</b>" : `${esc(NOMBRE_PLAN[x.plan] || x.plan)} ${num(x.horizonte)} m`) },
        { t: "Cerrados", h: (x) => num(x.cerrados) },
        { t: `Dentro del rango (se espera ${pct(acierto.esperado.dentro_del_rango, false, 0)})`, h: (x) => parte(x.dentro_del_rango, x.cerrados) },
        { t: `Perdió más que el límite (se espera ${pct(acierto.esperado.supero_var, false, 0)})`, h: (x) => parte(x.supero_var, x.cerrados) },
      ], filas) + `<p class="nota">Cuenta un plan del sistema por mes, no tus ajustes. Los plazos se superponen, así que con pocos casos todavía no dice nada.</p>`);
    }

    function pagina() {
      if (!listo()) return sinPlanes();
      const r = resultado();
      const explicacion = ui.datos().planes?.explicacion || [];
      let h = `<div id="planes-pagina"><div class="alerta"><b>${esc(paquete.aviso)}</b></div>
        <section class="tarjeta"><header><h2>${esc(titulo(r))}</h2><span class="fuente">Datos al ${fecha(paquete.fecha)}</span></header>
          ${selectores()}<div id="riesgo-caja">${riesgo()}</div>`;
      if (r.estado === "ok" && r.metricas) h += barra(r) + infracciones(r) + mosaicos(r) + comparado(r) + listaDeAvisos(avisosDe(r));
      else h += `<div class="alerta"><b>No hay plan para estos datos.</b> ${esc(r.motivo)}</div>`;
      h += `${vistaValidacion()}</section>`;
      ui.despues(() => actualizarRiesgo(r));
      if (r.estado === "ok" && r.metricas) {
        h += composicion(r) + `<div class="rejilla dos">${graficoFrontera(r)}${graficoAbanico(r)}</div>` + justificacion(r) + seguimiento(r);
      } else {
        h += graficoFrontera(r);
      }
      if (explicacion.length) h += tarjeta("Lectura de la IA", explicacion.map((t) => `<p>${esc(t)}</p>`).join(""));
      return h + tablaDeValidacion() + cuantoAcerto() + planesGuardados() + `</div>`;
    }

    /* ---------- cambios ---------- */

    function anunciar(r) {
      clearTimeout(espera);
      espera = setTimeout(() => {
        const caja = $("#anuncio");
        if (!caja) return;
        caja.textContent = r.metricas ? `${titulo(r)}: esperado ${porc(r.metricas.esperado)}, en el 5% peor ${porc(-r.metricas.cvar)}.` : r.motivo;
      }, 400);
    }
    function refrescar() {
      const caja = $("#plan-resultado");
      if (!caja) return;
      const r = resultado();
      caja.innerHTML = vistaResultado(r);
      $("#plan-compras").innerHTML = vistaCompras(r);
      actualizarMonto();
      actualizarRiesgo(r);
      actualizarAjuste(r);
      anunciar(r);
    }
    function pintar() {
      if (cuadro) return;
      cuadro = requestAnimationFrame(() => { cuadro = 0; refrescar(); });
    }
    /* Todo cambio del usuario pasa por acá: lo guardado en el servidor deja de ser lo que se ve. */
    function cambiar(nuevo) {
      Object.assign(estado, nuevo);
      deServidor = null;
      mensaje = "";
      recordar();
      pintar();
    }
    /* Cambiar de plan o de plazo rehace los controles; el foco se queda donde estaba. */
    function cambiarDePlan(nuevo, foco) {
      avisoAjuste = "";
      Object.assign(estado, nuevo, { tope: null, manual: null, bloqueadas: [] });
      deServidor = null;
      mensaje = "";
      recordar();
      ui.dibujar();
      $(foco)?.focus({ preventScroll: true });
    }
    function moverRiesgo(valor) {
      const l = limitesDeRiesgo();
      if (!l) return;
      if (estado.manual) avisoAjuste = "Volviste al plan sugerido.";
      cambiar({ tope: valor >= l.max ? null : Math.max(l.min, valor) / 1000, manual: null });
    }
    function moverClase(input) {
      const clase = input.dataset.clase;
      if (!arrastre) arrastre = M.enteros(vectorDe(resultado()));
      const r = M.ajustar(arrastre, clase, Number(input.value), estado.bloqueadas, limitesActuales());
      avisoAjuste = r.aviso;
      cambiar({ manual: Object.fromEntries(M.CLASES.map((c, i) => [c, r.w[i]])) });
    }

    async function guardarPlan() {
      const pedido = { plan: estado.plan, horizonte: horizonteDe(), monto: estado.monto_ars, tope: estado.tope, manual: estado.manual };
      try {
        const r = await ui.enviar("/api/planes/guardar", pedido);
        if (r.huella !== paquete.huella) {  // hay datos más nuevos que los de la pantalla
          await cargar();
          ui.dibujar();
          return;
        }
        deServidor = r;
        mensaje = `Guardado (n.º ${r.id}). Los números son los que recalculó el programa.`;
        await cargarGuardados();
      } catch (e) { mensaje = e.message; }
      pintar();
    }
    async function copiar() {
      const texto = textoOrdenes(resultado());
      try {
        await navigator.clipboard.writeText(texto);
        mensaje = "Órdenes copiadas. Revísalas antes de cargarlas en tu broker.";
        pintar();
      } catch (e) {
        window.prompt("No se pudo copiar solo. Copia desde aquí:", texto.replace(/\n/g, " | "));
      }
    }
    async function generar() {
      try { await ui.enviar("/api/planes/generar", {}); } catch (e) { alert(e.message); return; }
      ui.seguir("Armando los planes…", "No se pudieron armar los planes");
    }

    /* ---------- eventos ---------- */

    document.addEventListener("input", (e) => {
      const t = e.target;
      if (!listo()) return;
      if (t.id === "monto") leerCampoMonto(t.value);
      else if (t.id === "riesgo") {
        if ($("#planes-pagina")) $("#riesgo-valor").textContent = `${num(Number(t.value) / 10, 1)}%`;
        else moverRiesgo(Number(t.value));
      } else if (t.dataset?.clase) moverClase(t);
    });
    document.addEventListener("change", (e) => {
      const t = e.target;
      if (!listo()) return;
      if (t.dataset?.clase) arrastre = null;
      else if (t.id === "riesgo" && $("#planes-pagina")) {  // en Planes se redibujan los gráficos al soltar
        moverRiesgo(Number(t.value));
        ui.dibujar();
        $("#riesgo")?.focus({ preventScroll: true });
      }
    });
    document.addEventListener("focusout", (e) => {
      if (e.target.id === "monto" && listo() && !$("#monto-error").textContent) e.target.value = textoMonto();
    });
    document.addEventListener("keydown", (e) => {
      const t = e.target;
      if (!listo()) return;
      if (t.id === "monto") {
        if (e.key === "Enter") { e.preventDefault(); if (!$("#monto-error").textContent) { guardarMonto(); t.value = textoMonto(); } }
        else if (e.key === "Escape") {
          e.preventDefault();
          cambiar({ monto_ars: estado.guardado });
          $("#monto-error").textContent = "";
          t.value = textoMonto();
        }
      } else if ((t.id === "riesgo" || t.dataset?.clase) && (e.key === "PageUp" || e.key === "PageDown")) {
        e.preventDefault();
        const paso = t.id === "riesgo" ? 10 : 5;  // 1 punto de pérdida · 5 puntos de peso
        t.value = Number(t.value) + (e.key === "PageUp" ? paso : -paso);
        t.dispatchEvent(new Event("input", { bubbles: true }));
        t.dispatchEvent(new Event("change", { bubbles: true }));
      }
    });
    document.addEventListener("toggle", (e) => { if (e.target.id === "ajuste") ajusteAbierto = e.target.open; }, true);
    document.addEventListener("click", (e) => {
      const t = e.target.closest("button");
      if (!t) return;
      if (t.id === "generar-planes") { generar(); return; }
      if (!listo()) return;
      const d = t.dataset;
      if (d.plan) cambiarDePlan({ plan: d.plan }, `[data-plan="${d.plan}"]`);
      else if (d.horizonte) cambiarDePlan({ horizonte: Number(d.horizonte) }, `[data-horizonte="${d.horizonte}"]`);
      else if (d.moneda) {
        cambiar({ moneda_vista: d.moneda });
        marcarMoneda();
        $("#monto").value = textoMonto();
        $("#monto-error").textContent = "";
      } else if (d.tope) {
        $("#riesgo").value = d.tope;
        $("#riesgo").dispatchEvent(new Event("input", { bubbles: true }));
        $("#riesgo").dispatchEvent(new Event("change", { bubbles: true }));
      } else if (d.candado) {
        const fijas = estado.bloqueadas.includes(d.candado) ? estado.bloqueadas.filter((c) => c !== d.candado) : [...estado.bloqueadas, d.candado];
        estado.bloqueadas = fijas;
        recordar();
        t.setAttribute("aria-pressed", fijas.includes(d.candado));
        t.textContent = fijas.includes(d.candado) ? "🔒" : "🔓";
        $(`#aj-${d.candado}`).disabled = fijas.includes(d.candado);
      } else if (t.id === "volver-sugerido") { avisoAjuste = ""; arrastre = null; cambiar({ manual: null, bloqueadas: [] }); ui.dibujar(); }
      else if (t.id === "monto-guardar") { guardarMonto(); $("#monto").value = textoMonto(); }
      else if (t.id === "guardar-plan") guardarPlan();
      else if (t.id === "copiar-ordenes") copiar();
    });

    const motivo = () => (paquete && paquete.estado !== "ok" ? paquete.motivo : "");
    return { cargar, listo, motivo, inicio, pagina };
  }

  raiz.Planes = { crear };
})(this);
