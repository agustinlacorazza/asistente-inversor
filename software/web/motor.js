/* Motor del inicio interactivo: funciones puras, sin DOM ni librerías.
   Repite lo que calcula Python (`planes.calcular`, `riesgo.py`, `cartera.compras`) para mostrar al instante.
   La verdad es del servidor: al guardar, recalcula todo. Los pesos van en % y en el orden de `paquete.clases`. */
(function (raiz) {
  "use strict";

  const CLASES = ["mercado_amplio", "tecnologia_ia", "energia", "refugio", "cripto", "acciones_ar",
    "bonos_usd", "pesos", "dolares", "liquidez"];
  const NOMBRES = {
    mercado_amplio: "Mercado amplio", tecnologia_ia: "Tecnología e IA", energia: "Energía", refugio: "Refugio",
    cripto: "Cripto", acciones_ar: "Acciones argentinas", bonos_usd: "Bonos en dólares", pesos: "Letras en pesos",
    dolares: "Dólares sin invertir", liquidez: "Liquidez en pesos",
  };
  const REGLAS_CLASE = {
    mercado_amplio: "Vehículos de tu perfil, en sus proporciones", tecnologia_ia: "Vehículos de tu perfil",
    energia: "Vehículos de tu perfil", refugio: "Vehículos de tu perfil", cripto: "CEDEAR de bitcoin",
    acciones_ar: "Entre las más operadas, en partes iguales",
    bonos_usd: "Mejor spread por unidad de duración, con duración acorde al plazo",
    pesos: "Letra que vence dentro del plazo: su resultado en pesos queda fijado hoy",
    dolares: "Dólares comprados como MEP, sin invertir", liquidez: "Caución o fondo money market",
  };
  const GRUPOS = [
    ["renta_variable", ["mercado_amplio", "tecnologia_ia", "energia", "refugio", "cripto", "acciones_ar"], "Renta variable"],
    ["argentina", ["bonos_usd", "pesos", "acciones_ar"], "Riesgo Argentina"],
    ["tesoro", ["bonos_usd", "pesos"], "Deuda del Tesoro argentino"],
  ].map(([clave, clases, nombre]) => [clave, clases.map(c => CLASES.indexOf(c)), nombre]);
  const LIQ = CLASES.indexOf("liquidez");
  const LIQUIDEZ = "LIQUIDEZ";
  const MONTO_MAXIMO = 1e10;
  const MESES_LARGO = 12;

  const sumar = (lista) => lista.reduce((a, b) => a + b, 0);
  const num1 = (x) => x.toFixed(1).replace(/\.0$/, "").replace(".", ",");
  const porciento = (x) => (x * 100).toFixed(1).replace(".", ",") + "%";  // como `comun.pct`

  /* ---------- riesgo ---------- */

  /* Los peores escenarios hasta completar la probabilidad `cola`, con la parte justa del último. */
  function colaDe(orden, p, cola) {
    const salida = [];
    let resto = cola;
    for (const i of orden) {
      const toma = Math.min(p[i], resto);
      salida.push([i, toma]);
      resto -= toma;
      if (resto <= 1e-12) break;
    }
    return salida;
  }

  function percentil(orden, r, p, q) {
    let acumulado = 0;
    for (const i of orden) {
      acumulado += p[i];
      if (acumulado >= q - 1e-12) return r[i];
    }
    return r[orden[orden.length - 1]];
  }

  function evaluar(escenarios, w, nivel) {
    const { R, p, nombres } = escenarios;
    const x = w.map(v => v / 100);
    const activas = x.map((v, k) => k).filter(k => x[k]);
    const r = R.map(fila => { let s = 0; for (const k of activas) s += x[k] * fila[k]; return s; });
    const orden = r.map((_, i) => i).sort((a, b) => r[a] - r[b] || a - b);
    const cola = 1 - nivel;
    const peores = colaDe(orden, p, cola);
    const media = (valores) => sumar(peores.map(([i, toma]) => valores(i) * toma)) / cola;
    const contribuciones = {};
    for (const k of activas) contribuciones[CLASES[k]] = -x[k] * media(i => R[i][k]);
    let esperado = 0, perdida = 0;
    for (let i = 0; i < r.length; i++) {
      esperado += r[i] * p[i];
      if (r[i] < 0) perdida += p[i];
    }
    return {
      esperado, var: -r[peores[peores.length - 1][0]], cvar: -media(i => r[i]),
      p10: percentil(orden, r, p, 0.10), p50: percentil(orden, r, p, 0.50), p90: percentil(orden, r, p, 0.90),
      prob_perdida: perdida, peor: { nombre: nombres[orden[0]], valor: r[orden[0]] }, contribuciones,
    };
  }

  /* La frontera viene ordenada de menor a mayor riesgo y rendimiento: de las que no pasan el tope, la de mayor
     rendimiento; a menos de `robustez` de ese máximo, la menos riesgosa. */
  function elegir(frontera, tope, robustez) {
    const admisibles = frontera.filter(p => p.cvar <= tope + 1e-9);
    if (!admisibles.length) return null;
    const maximo = admisibles[admisibles.length - 1].esperado;
    return admisibles.find(p => p.esperado >= maximo - robustez - 1e-12);
  }

  function validar(w, limites, tope, cvar) {
    const salida = [];
    const mal = (clave, valor, limite, texto) => salida.push({ clave, valor, limite, texto });
    const total = sumar(w);
    if (Math.abs(total - 100) > 0.01) mal("suma", total, 100, `El reparto suma ${num1(total)}% y tiene que sumar 100%.`);
    CLASES.forEach((clase, k) => {
      const maximo = limites.max_clase[clase];
      if (w[k] > maximo + 1e-6) mal(clase, w[k], maximo, `${NOMBRES[clase]} ${num1(w[k])}%: el máximo es ${num1(maximo)}%.`);
      else if (w[k] < -1e-9) mal(clase, w[k], 0, `${NOMBRES[clase]}: no puede ser negativo.`);
    });
    for (const [clave, indices, nombre] of GRUPOS) {
      const suma = sumar(indices.map(i => w[i]));
      if (suma > limites[clave] + 1e-6) mal(clave, suma, limites[clave], `${nombre} ${num1(suma)}%: el máximo es ${num1(limites[clave])}%.`);
    }
    if (w[LIQ] < limites.liquidez_minima - 1e-6) {
      mal("liquidez_minima", w[LIQ], limites.liquidez_minima,
        `Liquidez ${num1(w[LIQ])}%: el mínimo es ${num1(limites.liquidez_minima)}%.`);
    }
    if (tope !== null && tope !== undefined && cvar > tope + 1e-9) {
      mal("cvar", cvar, tope, `Pérdida en el peor 5% de ${porciento(cvar)}: el máximo es ${porciento(tope)}.`);
    }
    return salida;
  }

  /* ---------- ajuste a mano ---------- */

  /* A enteros que suman 100, repartiendo los puntos sueltos por mayor resto. */
  function enteros(w) {
    const salida = w.map(v => Math.floor(v + 1e-9));
    const faltan = Math.round(sumar(w)) - sumar(salida);
    w.map((v, i) => [v - salida[i], i]).sort((a, b) => b[0] - a[0] || a[1] - b[1])
      .slice(0, Math.max(0, faltan)).forEach(([, i]) => { salida[i] += 1; });
    return salida;
  }

  /* Mueve una clase a `nuevo` y reparte la diferencia, de a un punto, entre las que no tienen candado, en
     proporción a su peso (o en partes iguales si todas están en 0), sin pasar ningún límite. */
  function ajustar(w, clase, nuevo, bloqueadas, limites) {
    const k = CLASES.indexOf(clase);
    const base = enteros(w);
    const cerradas = new Set(bloqueadas || []);
    if (k < 0 || cerradas.has(clase)) return { w: base, aviso: "Esa clase está con candado." };
    const piso = (i) => (i === LIQ ? Math.ceil(limites.liquidez_minima - 1e-9) : 0);
    const techo = (i) => Math.floor(limites.max_clase[CLASES[i]] + 1e-9);
    const pedido = Math.round(nuevo);
    const objetivo = Math.min(techo(k), Math.max(piso(k), pedido));
    const r = base.slice();
    const movido = r.map(() => 0);
    const sentido = objetivo > r[k] ? 1 : -1;
    const suma = (indices) => sumar(indices.map(i => r[i]));
    const unidades = Math.abs(objetivo - r[k]);
    for (let u = 0; u < unidades; u++) {
      const posibles = r.map((_, i) => i).filter(i => {
        if (i === k || cerradas.has(CLASES[i])) return false;
        if (sentido > 0) {  // le saca un punto a i: si un grupo de k está lleno, i tiene que ser de ese grupo
          return r[i] > piso(i) && GRUPOS.every(([clave, indices]) =>
            !indices.includes(k) || indices.includes(i) || suma(indices) + 1 <= limites[clave] + 1e-9);
        }
        return r[i] < techo(i) && GRUPOS.every(([clave, indices]) =>
          !indices.includes(i) || indices.includes(k) || suma(indices) + 1 <= limites[clave] + 1e-9);
      });
      if (!posibles.length) break;
      const conPeso = posibles.filter(i => base[i] > 0);
      let elegido;
      if (conPeso.length) {
        const total = sumar(conPeso.map(i => base[i]));
        const falta = (i) => base[i] / total * (u + 1) - movido[i];
        elegido = conPeso.reduce((a, b) => (falta(b) > falta(a) + 1e-12 ? b : a));
      } else {
        elegido = posibles.reduce((a, b) => (movido[b] < movido[a] ? b : a));
      }
      r[elegido] -= sentido;
      r[k] += sentido;
      movido[elegido] += 1;
    }
    const aviso = r[k] === pedido ? "" : `${NOMBRES[clase]} queda en ${r[k]}%: no se puede más sin pasar un límite o tocar lo que tiene candado.`;
    return { w: r, aviso };
  }

  /* ---------- compras ---------- */

  function aInstrumentos(w, dentro) {
    const salida = [];
    CLASES.forEach((clase, k) => {
      if (w[k] <= 0) return;
      for (const [ticker, q] of Object.entries(dentro[clase] || {})) salida.push({ ticker, clase, peso: w[k] * q });
    });
    return salida;
  }

  /* Copia exacta de `cartera.compras`: unidades enteras; lo que sobra va a lo que quedó más lejos de su
     objetivo (si le falta al menos media unidad) y el resto a la liquidez. */
  function mover(posiciones, monto, precios) {
    const objetivo = {};
    for (const f of posiciones) objetivo[f.ticker] = monto * f.peso / 100;
    const cantidad = new Map();
    for (const [t, m] of Object.entries(objetivo)) {
      if (t !== LIQUIDEZ && precios[t]) cantidad.set(t, Math.floor(m / precios[t] + 1e-9));
    }
    let resto = 0;
    for (const [t, q] of cantidad) resto += objetivo[t] - q * precios[t];
    for (;;) {
      let elegido = null, mayor = 0;
      for (const [t, q] of cantidad) {
        const falta = objetivo[t] - q * precios[t];
        if (precios[t] <= resto && falta >= precios[t] / 2 && (elegido === null || falta > mayor)) { elegido = t; mayor = falta; }
      }
      if (elegido === null) break;
      cantidad.set(elegido, cantidad.get(elegido) + 1);
      resto -= precios[elegido];
    }
    const compras = posiciones.map(({ ticker: t }) => {
      if (t === LIQUIDEZ) {
        const monto = objetivo[t] + resto;
        resto = 0;
        return { ticker: t, cantidad: null, precio: null, monto, nota: "" };
      }
      if (cantidad.has(t)) {
        const q = cantidad.get(t);
        return { ticker: t, cantidad: q, precio: precios[t], monto: q * precios[t],
          nota: q ? "" : "No alcanza para 1 unidad: acumúlalo para el mes que viene." };
      }
      resto += objetivo[t];
      return { ticker: t, cantidad: null, precio: null, monto: 0, nota: "Sin precio local: revísalo en tu broker." };
    });
    return { compras, sin_asignar: Math.max(0, resto) };
  }

  function enDinero(m, monto, ccl) {
    const valor = (x) => ({ ars: x * monto, usd: ccl ? x * monto / ccl : null });
    return { monto: valor(1), esperado: valor(m.esperado), p10: valor(m.p10), p90: valor(m.p90),
      cvar: valor(m.cvar), var: valor(m.var) };
  }

  /* "1.234.567,50", "1234567", "$ 500.000", "US$ 2.000" → {monto, moneda} o null. */
  function leerMonto(texto) {
    const m = /^\s*(us\$|u\$s|usd|\$)?\s*(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2}))?\s*$/i.exec(String(texto));
    if (!m) return null;
    const monto = Number(m[2].replace(/\./g, "") + (m[3] ? "." + m[3] : ""));
    if (!(monto > 0) || monto >= MONTO_MAXIMO) return null;
    return { monto, moneda: m[1] && m[1] !== "$" ? "USD" : m[1] === "$" ? "ARS" : null };
  }

  /* ---------- todo junto ---------- */

  /* estado: {plan, horizonte, monto_ars, tope, manual}. Devuelve lo mismo que `planes.calcular`. */
  function calcular(paquete, estado) {
    const { plan, monto_ars: monto, manual } = estado;
    const horizonte = plan === "largo" ? MESES_LARGO : estado.horizonte;
    const h = String(horizonte);
    const limites = (paquete.limites[plan] || {})[h];
    if (!limites) throw new Error(`No hay un plan ${plan} a ${horizonte} meses.`);
    if (!(monto > 0 && monto < MONTO_MAXIMO)) throw new Error("El monto tiene que ser mayor que cero y menor a 10.000 millones.");
    const topes = paquete.topes[plan][h];
    let tope = estado.tope;
    if (tope === null || tope === undefined) tope = topes.defecto;
    else if (topes.maximo === null || !(tope <= topes.maximo + 1e-9)) throw new Error("El riesgo aceptado no puede superar el tope del plan.");
    const salida = { plan, horizonte, monto, manual: Boolean(manual), tope: { cvar: tope, referencia: topes.referencia },
      infracciones: [], avisos: [] };
    let w;
    if (manual) w = CLASES.map(c => manual[c] || 0);
    else if (plan === "largo") w = paquete.largo;
    else {
      const elegido = elegir(paquete.frontera[plan][h], tope, paquete.robustez);
      if (!elegido) {
        return { ...salida, estado: "sin_plan", motivo: paquete.plan[plan][h].motivo || "Ningún reparto cumple el riesgo pedido.",
          clases: {}, posiciones: [], compras: [], sin_asignar: monto, metricas: null };
      }
      w = elegido.w;
    }
    const metricas = evaluar(paquete.escenarios[h], w, paquete.nivel);
    const infracciones = plan === "largo" && !manual ? [] : validar(w, limites);
    if (tope !== null && tope !== undefined && metricas.cvar > tope + 1e-9) {
      infracciones.push({ clave: "cvar", valor: metricas.cvar, limite: tope,
        texto: `Pérdida en el peor 5% de ${porciento(metricas.cvar)}: el máximo es ${porciento(tope)}.` });
    }
    const posiciones = aInstrumentos(w, paquete.dentro_de_clase[plan][h])
      .map(p => ({ ...p, precio: paquete.instrumentos[p.ticker].precio, motivo: REGLAS_CLASE[p.clase] }));
    const precios = {};
    for (const p of posiciones) precios[p.ticker] = p.precio;
    const { compras, sin_asignar } = mover(posiciones, monto, precios);
    for (const c of compras) {
      const volumen = paquete.instrumentos[c.ticker].volumen_ars;
      if (volumen && c.monto > paquete.liquidez_orden_pct / 100 * volumen) {
        salida.avisos.push(`Orden grande para la liquidez de ${c.ticker}: conviene dividirla.`);
      }
    }
    const conUnidades = compras.filter(c => c.ticker !== LIQUIDEZ);
    if (conUnidades.length && !conUnidades.some(c => c.cantidad)) salida.avisos.push("El monto no alcanza para ninguna unidad: queda líquido.");
    const costo = sumar(posiciones.map(p => p.peso / 100 * paquete.instrumentos[p.ticker].costo));
    const clases = {};
    CLASES.forEach((c, k) => { if (w[k] > 0) clases[c] = w[k]; });
    return { ...salida, estado: "ok", motivo: "", clases, w: w.slice(), infracciones, metricas, posiciones, compras,
      sin_asignar, costo_estimado: costo * monto };
  }

  /* ---------- seguimiento ---------- */

  const miles = (x) => Math.round(x).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");

  /* "2026-11-30" + 3 → "2027-02-28": mismo recorte al fin de mes que `comun.sumar_meses`. */
  function sumarMeses(fecha, meses) {
    const [anio, mes, dia] = fecha.split("-").map(Number);
    const ultimo = new Date(Date.UTC(anio, mes + meses, 0)).getUTCDate();
    return new Date(Date.UTC(anio, mes - 1 + meses, Math.min(dia, ultimo))).toISOString().slice(0, 10);
  }

  /* Copia de `planes.seguimiento_de`: calendario, qué tendría que pasar para perder y cuándo revisar. */
  function seguimiento(paquete, horizonte, posiciones, metricas) {
    const h = String(horizonte);
    const tickers = posiciones.map(p => p.ticker);
    const eventos = (t) => paquete.calendario[h][t] || [];
    const perder = tickers.map(t => paquete.perder[h][t]).filter(Boolean);
    const calendario = tickers.flatMap(eventos);
    for (let m = 1; m < horizonte; m++) calendario.push({ fecha: sumarMeses(paquete.fecha, m), texto: "Revisión mensual del plan" });
    calendario.push({ fecha: sumarMeses(paquete.fecha, horizonte), texto: "Fin del plazo: comparar con lo previsto" });
    const antes = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
    calendario.sort((a, b) => antes(a.fecha, b.fecha) || antes(a.texto, b.texto));
    const disparadores = [];
    const niveles = (tipo) => perder.filter(p => p.tipo === tipo && p.valor !== null).map(p => p.valor);
    if (niveles("ccl").length) {
      const valor = Math.min(...niveles("ccl"));
      disparadores.push({ tipo: "ccl", valor, texto: `El CCL supera $${miles(valor)}.` });
    }
    if (niveles("riesgo_pais").length) {
      const valor = Math.min(...niveles("riesgo_pais"));
      disparadores.push({ tipo: "riesgo_pais", valor, texto: `El riesgo país supera ${miles(valor)} puntos.` });
    }
    disparadores.push({ tipo: "caida", valor: metricas.var,
      texto: `El plan acumula una pérdida en dólares mayor al ${porciento(Math.max(metricas.var, 0))}.` });
    for (const t of tickers) {
      for (const e of eventos(t)) {
        if (e.texto.startsWith("Vence")) disparadores.push({ tipo: "vencimiento", valor: e.fecha, ticker: t, texto: `Venció ${t}.` });
      }
    }
    return { perder, calendario, disparadores };
  }

  const Motor = { CLASES, NOMBRES, REGLAS_CLASE, evaluar, elegir, validar, enteros, ajustar, aInstrumentos, mover,
    enDinero, leerMonto, calcular, sumarMeses, seguimiento };
  if (typeof module !== "undefined" && module.exports) module.exports = Motor;
  else raiz.Motor = Motor;
})(this);
