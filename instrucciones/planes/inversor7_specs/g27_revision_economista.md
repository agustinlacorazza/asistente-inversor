# G27 — Revisión del Economista

Rama `v5/g27-pantallas` (HEAD `15bf0d9`) contra `main`. Fecha: 21/12/2026. Solo lectura: no se tocó código ni git.

## Veredicto

**No aprobada: 2 objeciones que bloquean.** Los números y las reglas no cambiaron. Lo que falla es cómo se presentan
dos cosas: el signo del impacto de una propuesta en el escenario muy malo y la fuente y fecha que ahora se ven en los
indicadores de Mercados. Las dos vienen de antes (frase anterior y globo), pero G27 las reescribe o las pone a la
vista. Las dos se arreglan en la interfaz, sin tocar el motor.

## Lo que se verificó y está bien

- `codigo/` sin cambios. En `interfaz/src/motor/` solo cambia `asignacion.ts` (DS9: `etiquetaClase`). La frase afectada
  solo recorre `tecnologia_ia` y `energia`, con el mismo texto que antes.
- Vectores de paridad sin cambios. `uv run python scripts/exportar_vectores_motor.py --verificar` pasa (4.500 casos,
  más los del Economista).
- Barra de decisión y «Más opciones»: mismos estados, mismos *setters* con `marcarRecalculo`, misma confirmación antes
  de «Comprar y vender» a 3 o 6 meses y mismo aviso de venta. `useCalculoDecidir` y `useAprobacionDecision` no cambian.
  El botón de aprobar, el diálogo y la condición de «comparar brokers» son los mismos. No hay cambios en parámetros ni
  cuerpos de los pedidos al backend.
- Tarjetas de «Decidir hoy» (ganancia, rendimiento, chance de perderle a la inflación, escenario muy malo): textos sin
  cambios. «Promedio del 5% más malo, no es el peor caso» coincide con `dominio/riesgo/medidas.py:34-61`. El valor
  esperado no se pinta verde ni rojo.
- Abanico: «8 de cada 10» (P10 a P90) y «la mitad» (P25 a P75) traducen bien. El desvío de cartera conserva sus colores
  neutros y su mínimo de 10 pp.
- Tarifas (`motivoLegible`): los tres motivos del backend quedan en llano y se conserva la salida («cargá tu comisión»).
  No se pierde nada que cambie una decisión.

No se corrieron vitest ni e2e, ni se miró la interfaz en el navegador.

## Objeciones que bloquean

### 1. BLOQUEA — El impacto en el «escenario muy malo» tiene el signo al revés de lo que se lee

- Texto: «Con esto, el rendimiento real esperado cambia {a} y el escenario muy malo, {b}.»
  (`interfaz/src/textos/decidirZonas.ts:100-101`, `interfaz/src/dominio/TarjetaPropuesta.tsx:201-205`).
- `cvar` es una **pérdida en positivo** (`interfaz/src/motor/riesgo.ts:268`) y `cvarPp = cvar_con − cvar_base`
  (`interfaz/src/motor/index.ts:311`). Entonces «+1,2 pp» significa que **se pierde 1,2 pp más**.
- En la frase, «+» junto a «rendimiento … +0,3 pp» se lee como mejora en las dos cosas. La tarjeta «Escenario muy malo»
  usa además la convención contraria (pérdida con signo menos).
- Efecto: la persona puede aplicar una propuesta creyendo que protege cuando agrega riesgo.
- Arreglo sugerido: decirlo en palabras («en el escenario muy malo perderías 1,2 pp más» / «1,2 pp menos» / «sin
  cambio»), o mostrar `−cvarPp` con la misma convención que la tarjeta. Sumar una prueba con `cvarPp` positivo y otra
  negativo.

### 2. BLOQUEA — Mercados muestra en cada indicador una fecha que no es la del dato, y a veces otra fuente

- `interfaz/src/pantallas/ArgentinaMundo.tsx:64-70` arma un solo `procBase` para todos los indicadores, con
  `fecha_dato: inf.fecha` (fecha de la corrida) y una fuente por región. Desde G27, `Mosaico` lo imprime a la vista
  (`interfaz/src/dominio/Mosaico.tsx:67`). Antes solo estaba en el globo.
- Cada fila del tablero trae su fecha real (`codigo/inversor/dominio/mercado/tablero.py:80`) y no se usa. La inflación
  mensual o el REM de fin del mes anterior aparecen con la fecha de la corrida.
- «Acciones argentinas en US$ (ARGT)» sale de Yahoo (`px:ARGT`, `tablero.py:18`) y se muestra como
  «BCRA / ArgentinaDatos». En Mundo se cita «FRED», y las series de ese tablero son todas `px:` (Yahoo).
- Contradice `formato/procedencia.ts` (la fecha es la del dato) y la regla de `AGENTS.md` sobre procedencia.
- Arreglo sugerido: procedencia por fila, con `fecha_dato: it.fecha` (sin fecha, no mostrar ninguna) y la fuente según
  la serie.

## Objeciones que no bloquean

3. **«Rendimiento real esperado» también cuando está en dólares.** Si no hay escenarios en pesos reales, el contexto
   usa los de dólares (`codigo/inversor/aplicacion/contexto_decision.py:106-107`). La frase de la objeción 1 dice «real»
   igual, aunque las tarjetas sí distinguen «en dólares». Conviene resolverlo junto con la 1.
4. **«Sin costo para comparar en …»** (`decidirZonas.ts:131-132`) se puede leer como «sin comisión». Mejor: «No podemos
   calcular el costo en …». Además, si el broker principal cae en ese grupo, pierde la marca «Principal»
   (`CompararBrokers.tsx:98-99` y `:159-166`).
5. **Dispersión de Seguimiento aplastada.** Con `diagonal`, el margen mínimo de 0,5 (pensado para bonos) se aplica a
   rendimientos en fracción (`graficos/GraficoDispersion.tsx:69-80`). El eje va de cerca de −50 % a +50 % para datos de
   pocos puntos, y casi no se ve si la recomendada superó a la fija. Antes el mínimo era 0,03.
6. **Procedencia incompleta en casos sin dato.** Un tarifario sin fecha muestra solo «tarifario de X» (antes decía
   «fecha sin dato»). En Fundamentos, un indicador faltante muestra «Sin dato» con la fecha de la corrida al pie
   (`Fundamentos.tsx`, función `proc`). El CCL muestra «Último dólar CCL guardado» en lugar de su fuente.
7. **«Escenario muy malo» nombra dos cosas.** En las tarjetas es el promedio del 5 % peor (CVaR); en
   `Planes.tsx:297` es el umbral superado 1 de cada 20 (VaR). Sugerencia: «perdieron más que el límite previsto para
   1 de cada 20 casos».
8. **Textos sin uso en pantalla que conviene corregir antes de reutilizarlos.** `textos/metricas.ts:14` dice «podrías
   perder **hasta**» para un promedio (viene de antes y contradice su propio globo). `dominio/ResumenRiesgo.tsx:78-85`
   dice «en el 5% de los escenarios más malos» sin decir «promedio».
9. **«Sin dato» donde no falta un dato.** En Planes, `sin_plan` ahora muestra «Sin dato» sobre «Hoy no hay un reparto
   que cumpla el riesgo» (`Planes.tsx:237`): es un resultado, no un faltante. Parecido en el panel de IA: con análisis
   hecho y cero propuestas dice «Todavía no hay análisis de IA» (`ListaPropuestas.tsx:53`).
