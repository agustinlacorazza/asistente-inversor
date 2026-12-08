/* Pruebas del motor del panel. Uso: node motor.prueba.js [casos.json]
   Con el archivo que genera `tests/test_motor_js.py` compara además contra los resultados de Python. */
"use strict";
const fs = require("fs");
const assert = require("assert/strict");
const M = require("../motor.js");

let fallas = 0, total = 0;
function prueba(nombre, f) {
  total++;
  try { f(); } catch (e) { fallas++; console.error(`FALLA ${nombre}: ${e.message}`); }
}

const suma = (w) => w.reduce((a, b) => a + b, 0);
const vector = (objeto) => M.CLASES.map(c => objeto[c] || 0);
const LIMITES = {
  max_clase: { mercado_amplio: 35, tecnologia_ia: 15, energia: 15, refugio: 20, cripto: 5, acciones_ar: 15,
    bonos_usd: 35, pesos: 20, dolares: 100, liquidez: 100 },
  renta_variable: 60, argentina: 40, tesoro: 35, liquidez_minima: 5,
};

prueba("leerMonto acepta formatos argentinos", () => {
  assert.deepEqual(M.leerMonto("1.234.567,50"), { monto: 1234567.5, moneda: null });
  assert.deepEqual(M.leerMonto("1234567"), { monto: 1234567, moneda: null });
  assert.deepEqual(M.leerMonto(" $ 500.000 "), { monto: 500000, moneda: "ARS" });
  assert.deepEqual(M.leerMonto("US$ 2.000"), { monto: 2000, moneda: "USD" });
  assert.deepEqual(M.leerMonto("usd2000,5"), { monto: 2000.5, moneda: "USD" });
});

prueba("leerMonto rechaza lo inválido", () => {
  for (const texto of ["", "0", "-5", "1,234.50", "1.5", "abc", "12.34.567", "10.000.000.000", "1e9", "$"]) {
    assert.equal(M.leerMonto(texto), null, texto);
  }
});

prueba("ajustar suma 100, respeta candados y límites y es determinista", () => {
  let semilla = 7;
  const azar = () => (semilla = (semilla * 48271) % 2147483647) / 2147483647;
  let w = vector({ mercado_amplio: 25, refugio: 10, bonos_usd: 20, dolares: 40, liquidez: 5 });
  for (let i = 0; i < 3000; i++) {
    const clase = M.CLASES[Math.floor(azar() * M.CLASES.length)];
    const nuevo = Math.floor(azar() * 111) - 5;
    const candados = M.CLASES.filter(() => azar() < 0.15);
    const r = M.ajustar(w, clase, nuevo, candados, LIMITES);
    assert.deepEqual(r, M.ajustar(w, clase, nuevo, candados, LIMITES));
    assert.equal(suma(r.w), 100, `suma ${suma(r.w)} en ${i}`);
    for (const c of candados) assert.equal(r.w[M.CLASES.indexOf(c)], w[M.CLASES.indexOf(c)], `candado ${c}`);
    assert.deepEqual(M.validar(r.w, LIMITES), [], `límites en ${i}: ${clase} a ${nuevo}`);
    w = r.w;
  }
});

prueba("ajustar reparte en proporción", () => {
  const w = vector({ mercado_amplio: 20, refugio: 10, dolares: 60, liquidez: 10 });
  const r = M.ajustar(w, "mercado_amplio", 10, ["liquidez"], LIMITES);
  assert.equal(r.w[M.CLASES.indexOf("refugio")], 11);  // 10 de 70 puntos
  assert.equal(r.w[M.CLASES.indexOf("dolares")], 69);
});

prueba("ajustar avisa cuando no puede", () => {
  const w = vector({ mercado_amplio: 30, dolares: 65, liquidez: 5 });
  assert.match(M.ajustar(w, "mercado_amplio", 90, [], LIMITES).aviso, /35%/);
  assert.match(M.ajustar(w, "dolares", 0, ["mercado_amplio", "refugio", "tecnologia_ia", "energia", "bonos_usd",
    "pesos", "liquidez", "cripto", "acciones_ar"], LIMITES).aviso, /65%/);
});

prueba("ajustar redondea a enteros un reparto con decimales", () => {
  const r = M.ajustar(vector({ mercado_amplio: 33.3, dolares: 33.3, liquidez: 33.4 }), "mercado_amplio", 30, [], LIMITES);
  assert.equal(suma(r.w), 100);
  assert.ok(r.w.every(Number.isInteger));
});

prueba("sumarMeses recorta al último día del mes, como Python", () => {
  assert.equal(M.sumarMeses("2026-11-30", 3), "2027-02-28");
  assert.equal(M.sumarMeses("2027-12-31", 2), "2028-02-29");
  assert.equal(M.sumarMeses("2026-12-08", 6), "2027-06-08");
});

/* ---------- paridad con Python ---------- */

function comparar(js, py, ruta) {
  if (typeof py === "number") {
    assert.equal(typeof js, "number", `${ruta}: falta el número`);
    assert.ok(Math.abs(js - py) <= 1e-9 * Math.max(1, Math.abs(py)), `${ruta}: ${js} ≠ ${py}`);
  } else if (Array.isArray(py)) {
    assert.equal(js.length, py.length, `${ruta}: largo ${js.length} ≠ ${py.length}`);
    py.forEach((x, i) => comparar(js[i], x, `${ruta}[${i}]`));
  } else if (py && typeof py === "object") {
    for (const [k, v] of Object.entries(py)) comparar(js[k], v, `${ruta}.${k}`);
  } else {
    assert.equal(js, py, ruta);
  }
}

const archivo = process.argv[2];
if (archivo) {
  const { paquete, casos, seguimientos } = JSON.parse(fs.readFileSync(archivo, "utf8"));
  assert.ok(seguimientos.length >= 3, "faltan casos de seguimiento");
  seguimientos.forEach((s, i) => prueba(`seguimiento ${i} a ${s.horizonte} meses`, () => {
    comparar(M.seguimiento(paquete, s.horizonte, s.posiciones, s.metricas), s.esperado, "seguimiento");
  }));
  casos.forEach((caso, i) => prueba(`paridad ${i} ${JSON.stringify(caso.estado)}`, () => {
    comparar(M.calcular(paquete, caso.estado), caso.esperado, "resultado");
  }));

  prueba("calcular tarda menos de 5 ms", () => {
    const estado = { plan: "alto", horizonte: 3, monto_ars: 1000000 };
    for (let i = 0; i < 50; i++) M.calcular(paquete, estado);
    const t = process.hrtime.bigint();
    for (let i = 0; i < 200; i++) M.calcular(paquete, estado);
    const ms = Number(process.hrtime.bigint() - t) / 1e6 / 200;
    assert.ok(ms < 5, `${ms.toFixed(2)} ms`);
  });
}

console.log(`${total - fallas} de ${total} pruebas correctas`);
process.exit(fallas ? 1 : 0);
