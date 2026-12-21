# Inversor 5 · Avance (18/12/2026)

Base: `instrucciones/planes/inversor5_documento_estructural.md`. Rama de trabajo `v5/g01-datos` (G1 a G7 en una sola rama).

## Hecho

| Etapa | Qué cambió | Dónde |
|---|---|---|
| G1 · Datos | Las letras del Tesoro vuelven a descargarse (ArgentinaDatos devuelve un objeto; el validador aceptaba solo lista). El BCRA no recibe más `desde` en el futuro (HTTP 400 en banda y CER). | `adaptadores/fuentes/argentinadatos.py`, `ingesta.py`, `tests/unidad/test_letras_formato.py` |
| G1 · H1 | La tasa de caución acepta porcentaje o fracción (daba −22,9 % a la liquidez). | `dominio/pesos/calculos.py` |
| G2 · Dólar | Los escenarios de ruptura del dólar (techo de banda, salto) se escalan por plazo: a 3 meses la suba esperada pasó de 11,5 % a ~7,2 %. | `dominio/proyecciones/expectativas.py` |
| G2 · Bonos | Los cupones se reinvierten a la TIR (`hpr(..., reinvertir_a=)`). La pérdida por impago es la mayor entre la del perfil y `0,5 × spread` del bono. | `dominio/renta_fija/rendimiento.py`, `planes/escenarios_plan.py`, `planes.json` |
| G2 · Acciones | Prima de las acciones 4,62 % (Damodaran, 1/12/2026) con fuente y fecha; aviso si pasa de 60 días. | `config/planes.json`, `planes/mercado.py` |
| Premisa | Cada plan se mide también **contra la inflación, en pesos** (esperado real y chance de quedar debajo). Conservador: el dólar a lo sumo acompaña a la inflación. | `dominio/planes/real.py`, `motor/riesgo.ts`, `FilaKpiDecision.tsx` |
| G6 · Planes | "Planes" ahora calcula cada alternativa en el servidor y la muestra contra la inflación; "Seguir este plan" guarda un plan **tuyo** (`origen = 'usuario'`); los del sistema quedan para medir el acierto. Se muestran los motivos de revisión y el acierto de Inversor. | `pantallas/Planes.tsx`, `aplicacion/planes.py` |
| G7 · Diseño | Espaciado a la grilla de 4 px en todo `src/` y regla ESLint que lo impide; etiquetas de clases y planes en un solo lugar (`textos/etiquetas.ts`); claves de lista estables. | `interfaz/src`, `eslint.config.mjs` |

Resultados recalculados con la base de desarrollo (perfil de ejemplo, 2.500.000 ARS), antes y después:

| Plan | US$ antes | US$ ahora | Sobre la inflación, en pesos |
|---|---|---|---|
| Moderado 3 m | −1,0 % | −0,5 % | −0,4 % (chance de perderle: 52 %) |
| Alto 3 m | −0,4 % | +0,3 % | +0,4 % (38 %) |
| Moderado 6 m | −0,2 % | +0,3 % | +0,5 % (39 %) |
| Alto 6 m | +1,0 % | +2,3 % | +2,4 % (30 %) |
| Largo plazo 12 m | 0,1 % (original) | 5,2 % | +5,9 % (23 %) |

## Pendiente (no se hizo; queda para una etapa próxima)

Nada de esto se inventó ni se dejó a medias en el código: simplemente no está.

1. **G3 · Generador de escenarios único** y **G4 · calibración del rango**: el Monte Carlo a 10 años sigue usando su propio modelo; el rango 10–90 % de los planes cortos sigue acertando ~50 % en la prueba histórica. Hay un aviso visible en cada plan.
2. **G5 · Optimizador por programa lineal, clases CER/LECAP/TAMAR**: los planes siguen usando la grilla y las 10 clases actuales; los bonos CER se descargan pero no entran al reparto. "Dólares quietos" sigue siendo una opción del optimizador (y el plan moderado a 3 meses la usa mucho).
3. **C7 · Seguimiento mensual contra el INDEC** (tabla `seguimiento_mensual`) y **un plan vigente por plazo**: hoy se sigue cada plan al cierre de su plazo.
4. **Mi plan en Inicio y Seguimiento** (tarjeta con el real acumulado): hoy vive en la pestaña Planes.
5. **DS8 · "Sin dato" como chip** en las 32 apariciones de texto plano; **DS10 · crosshair** en abanico y barras; **DS11 · fuentes** `.woff2` + `OFL.txt` (las pone la persona).
6. **H13** (saltos de precio sospechosos excluidos del cálculo) y **CPI de EE. UU.**.

Auditoría de la lógica del 18/12/2026 (anomalías A1–A10: escenarios en dólares contra medida en pesos reales, dólares quietos sin riesgo, rango "calibrado" que no calibra): `inversor5_auditoria_logica.md`. Los resultados de la tabla de arriba están afectados por esas anomalías y no deben leerse como definitivos.

Decisiones tomadas por mi cuenta: `decisiones_autonomas.md`, sección "Inversor 5".

## G3 · Escenarios en pesos reales (18/12/2026, rama `v5/g03-escenarios-reales`)

Hecho (A1–A5 de `inversor5_auditoria_logica.md`): los planes de 3, 6 y 12 meses se eligen y se miden en pesos reales
con un generador nuevo (`dominio/planes/escenarios_reales.py`). Dólares quietos y pesos tienen ahora el riesgo que
muestra la historia; la chance de perderle a la inflación sale de los escenarios reales; el optimizador, el tope y la
medida usan el mismo mundo. Pruebas nuevas: `tests/unidad/test_escenarios_reales.py` (15). Decisiones V5-9 a V5-15.

Pendiente de esta etapa:
- **A7** rango "calibrado" que no calibra; **A8** robustez de 0,25 pp fija; **A9** costos desparejos; **A10** peso de
  las crisis que no escala con el plazo.
- La **prueba histórica sigue en dólares** (V5-15): no valida lo mismo que el plan vivo.
- **Inflación de EE. UU.** en s/d: los activos en dólares salen levemente optimistas (aviso en cada plan).
- Los resultados de la tabla "antes y ahora" de arriba son anteriores a G3 y hay que recalcularlos con la base real.

## G4 · Robustez, costos y peso de las crisis (18/12/2026, rama `v5/g04-robustez-costos-crisis`)

Hecho: **A8** (robustez que escala con el plazo), **A9** (la letra hasta el vencimiento no paga la venta) y **A10** (las crisis y el
impago pesan según el plazo). 6 pruebas nuevas en `test_escenarios_reales.py`. Decisiones V5-16 a V5-20.

Pendiente: **A7** (calibración del rango) y la **prueba histórica en pesos reales** (V5-15, V5-20): son una sola etapa, porque el
rango se calibra con esa prueba. Mientras tanto cada plan trae el aviso de rango poco confiable.

## G5 · Prueba histórica en pesos reales y rango calibrado (18/12/2026, rama `v5/g05-validacion-real`)

Hecho: **A7** y V5-15. La prueba histórica mide en pesos reales contra la inflación que hubo, con la inflación ya publicada en
cada fecha; la canasta de bonos se elige cada día con los precios de ese día (se cerró una fuga de futuro que la prueba de datos
envenenados detectó); el rango 10–90 se calibra con una regla fija (mitad vieja para elegir, mitad nueva para confirmar).
Decisiones V5-21 a V5-25. 10 pruebas nuevas en `test_validacion_real.py`.

Resultado con la base de desarrollo: cobertura del rango 68–71 % sin ensanchar y 80–83 % ensanchado 1,3 a 1,6 veces.

Pendiente: la calibración y la prueba usan la inflación de los últimos 6 meses como esperada (no hay REM histórico); CER, tasa fija y
TAMAR como clases; seguimiento mensual contra el INDEC; design system; publicar 3.2.0 (solo la persona).

## G6 · Un plan seguido por plazo y seguimiento mensual (18/12/2026, rama `v5/g06-seguimiento-mensual`)

Hecho: migración 22 (`seguimiento_mensual` y `planes_reemplazados`, inmutables), un plan seguido por plazo, seguimiento mes a mes
en pesos contra la inflación del INDEC (o una estimación marcada), `GET /api/v1/mi-plan` y la tarjeta **Mi plan** en Decidir
y en Seguimiento. Decisiones V5-26 a V5-31. 14 pruebas de Python, 1 de la API y 4 de la interfaz, escritas antes del código.

Pendiente: que "Aprobar" de Decidir hoy cree el plan seguido (hoy solo «Seguir este plan» de Planes), «Comparar» de solo lectura,
el acierto del sistema en Seguimiento y el resto de G7 (design system).

## G7 · Los dólares sin invertir salen del optimizador (18/12/2026, rama `v5/g07-optimizador-clases`)

Hecho: la opción `optimizar_dolares` (apagada) saca los dólares quietos de la búsqueda; el ajuste a mano los conserva; entran como
último recurso, con aviso, solo si ningún reparto sin ellos cabe en el tope. `fronteras` pasó a `dominio/planes/frontera.py` y la
prueba histórica usa la misma regla. Decisiones V5-32 a V5-36. 6 pruebas nuevas en `test_dolares_fuera_del_optimizador.py`.

Resultado con la base de desarrollo: ningún plan cambia (ya no usaban dólares desde G4). El moderado a 3 meses queda en 35 % liquidez,
5 % bonos en dólares y el resto en renta variable.

Pendiente: `p_max`, programa lineal y las clases `cer`, `tasa_fija` y `tamar` (V5-36); «Aprobar» de Decidir hoy; el acierto del sistema
en Seguimiento; design system; publicar 3.2.0 (solo la persona).

## G8 · Chance máxima de perderle a la inflación (18/12/2026, rama `v5/g08-p-max`)

Hecho: `p_max` por perfil y plazo en `planes.json` (propuesta D3, sin confirmar); la frontera trae la chance de cada punto; `elegir`
prefiere los repartos que no la pasan y avisa cuando ninguno llega; la prueba histórica usa la misma regla; espejo en TypeScript y
vectores de paridad regenerados (500/500). Decisiones V5-37 a V5-42. 14 pruebas de Python y 7 de TypeScript, escritas antes del código.

Con la base de desarrollo, dos planes cambian: el moderado a 3 meses baja la chance de perderle a la inflación de 49 % a 34 % pero
queda con −0,04 % esperado, y el alto a 6 meses pasa de 43,9 % a 39,3 % y de +2,78 % a +1,61 %. Es la decisión D3 de la persona.

Pendiente: programa lineal y clases `cer`, `tasa_fija` y `tamar` (V5-36); «Aprobar» de Decidir hoy; acierto del sistema en Seguimiento;
design system; publicar 3.2.0 (solo la persona).

## G9 · Piso de rendimiento (18/12/2026, rama `v5/g09-piso-rendimiento`)

Hecho: ningún plan se recomienda si espera perderle a la inflación o rendir menos que la liquidez; `p_max` elige solo entre los
repartos que pasan ese piso. Si ninguno pasa, el plan queda «sin plan» y lo dice. El rango de riesgo del deslizador solo cubre topes con
plan. Espejo en TypeScript y vectores de paridad con piso (500/500). Decisiones V5-43 a V5-50. 15 pruebas de Python y 6 de TypeScript,
escritas antes del código. La prueba histórica usa el mismo piso (`pesos_reales-3`).

Pendiente: refrescar la copia de la base de desarrollo (letras) y recalcular; programa lineal y clases `cer`, `tasa_fija` y `tamar`;
«Aprobar» de Decidir hoy; acierto del sistema en Seguimiento; design system; publicar 3.2.0 (solo la persona).

## G10 · Las letras entran al cálculo (18/12/2026, rama `v5/g10-volumen-letras`)

Hecho: el volumen de las letras sale de las fotos de data912 cuando ArgentinaDatos no lo trae (V5-51 a V5-53). Con eso la clase
«pesos» deja de salir vacía y los planes dejan de ser «parcial» por ese motivo. 6 pruebas nuevas.

Pendiente: programa lineal y clases `cer`, `tasa_fija` y `tamar`; «Aprobar» de Decidir hoy; acierto del sistema en Seguimiento;
design system; inflación de EE. UU.; publicar 3.2.0 (solo la persona).

## G11 · Bonos CER automáticos (18/12/2026, rama `v5/g11-bonos-cer`)

Hecho: los bonos CER se descargan solos de ArgentinaDatos y entran a la clase «pesos» junto a las letras; el sistema elige el que más rinde
sobre la inflación al plazo, neto de costos (V5-54 a V5-61). Nadie carga cronogramas a mano. 23 pruebas nuevas.

Pendiente: clase `cer` propia con su riesgo (necesita historia de TIR real); programa lineal; «Aprobar» de Decidir hoy; acierto del
sistema en Seguimiento; design system; inflación de EE. UU.; decidir `prob_perder_max_pct`; publicar 3.2.0 (solo la persona).

## G12 · Una sola medida de riesgo en Planes (18/12/2026, rama `v5/g12-una-sola-medida`)

Hecho: la pantalla de Planes muestra el rango y la pérdida del peor 5 % en pesos reales, la misma moneda en que se eligió el reparto y se
cumplió el tope (V5-62 y V5-63). 4 pruebas de TypeScript.

Pendiente: clase `cer` propia con su riesgo; programa lineal; «Aprobar» de Decidir hoy; acierto del sistema en Seguimiento; design
system; inflación de EE. UU.; decidir `prob_perder_max_pct`; publicar 3.2.0 (solo la persona).

## G13 · Crisis en pesos reales con el período declarado (18/12/2026, rama `v5/g13-rango-real`)

Hecho: los episodios de crisis convierten lo declarado en dólares (pesos y bonos) con el dólar y la inflación de su propio período, no de
la ventana del plazo; el escenario de 2018 pasa de −43 % a ≈ −13 % real para los pesos (V5-64 a V5-66). 4 pruebas.

Pendiente: clase `cer` propia con su riesgo; programa lineal; «Aprobar» de Decidir hoy; acierto del sistema en Seguimiento; design
system; inflación de EE. UU.; decidir `prob_perder_max_pct`; publicar 3.2.0 (solo la persona).

## G14 · Aprobar crea el plan seguido (18/12/2026, rama `v5/g14-aprobar-crea-plan`)

Hecho: aprobar una decisión en «Decidir hoy» crea el plan que se sigue en «Mi plan», sin que la aprobación pueda fallar por eso
(V5-67 a V5-70). 8 pruebas de integración y 1 de la API.

## Cierre · versión 3.2.0 lista para probar (18/12/2026)

Hecho en esta tanda (G9 a G15, todas unidas a `main`, sin push): piso de rendimiento; letras con volumen de data912; bonos CER automáticos
en la clase pesos; una sola medida de riesgo en Planes; crisis en pesos reales con su período; Aprobar crea el plan seguido; versión 3.2.0.
`scripts\verificar.ps1` 13/13. **No se publicó nada**: el instalador de prueba queda en `dist/` y la publicación es de la persona.

Lo que la persona tiene que decidir o hacer:
- **`prob_perder_max_pct`** (`config/planes.json`): hoy 35/30/25 % moderado y 45/40/35 % alto, propuesta sin confirmar. Con ese tope el
  moderado a 3 meses queda casi todo en liquidez y espera ≈ +0,0 % real; sin tope esperaría ≈ +0,6 % con ≈ 49 % de chance de perder.
- **Inflación de EE. UU.** (`inflacion_eeuu_anual_pct`): sigue en s/d con aviso en cada plan; cargarla con fuente.
- **Fuentes `.woff2` y `OFL.txt`** en `interfaz/public/fuentes/`.
- **Publicar:** `scripts\publicar.ps1` (nunca sin la persona).

Diferido (V5-74): programa lineal y clases `cer`/`tasa_fija`/`tamar` propias, saltos de precio sospechosos (H13), chip «Sin dato» y crosshair.

## G16 a G21 · modelo local en toda la IA y economista profesional (18/12/2026, versión 3.3.0)

Diseño: `instrucciones/planes/inversor6_economista_y_modelo_local.md`. Decisiones V5-79 a V5-88 en `decisiones_autonomas.md`.
Ramas encadenadas `v5/g16` … `v5/g20` y `v5/g18-cuaderno-de-datos` (la última contiene todo; se une a `main` con `--ff-only`).

| Etapa | Qué cambió | Dónde |
|---|---|---|
| G16 | «Favorable» y «Base» no pueden ser los dos «Más probable»; orden fijo base→favorable→adverso; «posible» traducido; la estimación de la consulta dice el motor y costo reales (o «Costo s/d»). | `dominio/observatorio/tesis.py`, `aplicacion/consulta_ia.py`, `pantallas/observatorio/etiquetas.ts` |
| G17 | Selector de motor (con el local) en «Actualizar lectura IA», «Rehacer escenarios» y «Preguntale a la IA»; se recuerda por pantalla (`ia_motor_por_superficie`); `POST /observatorio/lectura` rehace solo la lectura; el respaldo externo desde el local queda apagado salvo que se active. Migración 23. | `aplicacion/lectura_observatorio.py`, `api/rutas/observatorio.py`, `dominio/SelectorMotorIA.tsx`, `pantallas/observatorio/DialogoLecturaIA.tsx` |
| G18 | Datos que se bajan solos: IPC de EE. UU. (BLS), EMAE, IPC nacional y desocupación (datos.gob.ar). La inflación de EE. UU. de los planes sale del IPC bajado. Cuaderno de datos con marcas `est.*` (variaciones, percentil, desvío, tendencia, quiebre) y derivados (tasa real, brecha, carry, breakeven, tipo de cambio real). | `adaptadores/fuentes/{bls,seriestiempo}.py`, `config/estudio_economico.json`, `dominio/estudio/{estadisticas,derivados,cuaderno}.py`, `dominio/planes/inflacion_eeuu.py` |
| G19 | Ocho módulos, síntesis del economista jefe, comité crítico (una corrección) y controles deterministas (evidencia, coherencia con series, frases vacías, probabilidades numéricas). Tareas `economista_modulo`, `economista_jefe`, `comite_estudio`. | `aplicacion/estudio_economico.py`, `dominio/estudio/{modelos,modulos,controles}.py`, `config/ia.json` |
| G20 | Estudios guardados sin pisar (migración 24, tabla `estudios_economicos`), trabajo `estudio_economico`, endpoints `GET/POST /observatorio/estudio`, historial y por id, pestaña «Estudio económico». | `adaptadores/base/estudio_repo.py`, `api/rutas/observatorio.py`, `pantallas/observatorio/EstudioEconomico.tsx` |
| G21 | Versión 3.3.0, novedades, decisiones, documentación del estudio. | `instrucciones/15_observatorio_economico/08_estudio_economico.md` |

Pendiente de la persona o de la primera corrida real: confirmar que las fuentes nuevas devuelven datos (la forma de BLS y de
datos.gob.ar no se pudo comprobar contra la red en esta sesión; ver V5-80 y V5-81), probar un estudio con el modelo local y con una
API real (ninguna llamada real a IA se hizo), cargar los precios de Claude en `ia.json` (siguen en «s/d»), y publicar (solo la persona).

## G22 · Fuentes (19/12/2026, rama `v5/g22-fuentes`)

Hecho: las fuentes propias activadas quedan activas al recargar (A1); sondeo de feed al agregar una fuente con candidatos «Usar este» y botón «Probar ahora» (A2); catálogo con feeds verificados, sin fuentes sin dirección (A3); causa de BEA/EIA/BLS identificada y fuentes desactivadas con nota (A4); pantalla de fuentes agrupada con estados con ícono, botón deshabilitado con motivo y formulario con ayuda (A5). Decisiones V5-94 a V5-103. Especificaciones en `inversor7_specs/g22_*.md` (UX y economista).

Pendiente: objeciones no bloqueantes del economista (V5-102); mirar la pantalla en el navegador contra axe por pantalla se cubre con la prueba a11y existente.

## G23 · «Decidir hoy» por plazo (19/12/2026, rama `v5/g23-decidir-por-plazo`)

Hecho: «Decidir hoy» compra el reparto del plan del plazo y riesgo elegidos (cinco claves), igual al de «Planes»; con el piso sin cumplir propone liquidez y pesos y lo dice; `largo` sigue la estrategia y se rotula si no está justificada; la aprobación recalcula con la misma clave y sigue el plan del plazo. Motor Python y TypeScript con 500 vectores de paridad y los casos del economista. Decisiones V5-104 a V5-110. Revisión del economista: aprobada (`inversor7_specs/g23_revision_economista.md`).

Pendiente: textos de interfaz O7, O8, O11 y siguientes (V5-110), en G24.

## G24 · Ganancia esperada, brokers y progreso (19/12/2026, rama `v5/g24-ganancia-brokers-progreso`)

Hecho: tarjeta «Ganancia esperada» en pesos con rango p10–p90 y nominal; fila de seis métricas; multiselector de brokers («Todos» o los elegidos; valor inicial del perfil; preferencia recordada) con costo por broker, «Conviene operar en…» y tabla «Comparar brokers»; la ventana de progreso se cierra a mano y sola al terminar bien; «Decidir hoy» partido en `pantallas/decidir/`. Motor Python y TypeScript con paridad (vectores nuevos). Decisiones V5-111 a V5-127. Revisiones: UX aprobada sin bloqueantes; economista aprobada tras corregir B1 (`g24_revision_*.md`).

Pendiente: costos reales (los derechos de mercado siguen en null: casi todo broker queda «Sin dato» hasta G25); objeciones menores en V5-127.

## G25 · Tarifarios automáticos (19/12/2026, rama `v5/g25-tarifarios`)

Hecho: IOL, PPI y el resumen de Bull se leen de su página pública en cada corrida (con respuestas sintéticas en las pruebas, sin red real); tabla `tarifas_broker` append-only (migración 25); validación de rangos, escala y cambios grandes; derechos de IOL como supuesto declarado; precedencia propias > tarifario > catálogo con procedencia en cada costo; «Actualizar tarifas» y «Confirmar» en Configuración; «Costo estimado» deja de decir «Sin dato» para esos tres. Decisiones V5-128 a V5-146. Economista: aprobada tras corregir B1.

Pendiente: confirmar en la primera corrida real el marcado de las tres páginas (si no coincide, el costo queda «Sin dato»); Balanz, Cocos e IEB siguen sin tarifa automática (JavaScript, 403, PDF); pregunta a la persona sobre PPI (V5-144).

## G26 · Sistema de diseño v6 (20/12/2026, rama `v5/g26-tokens`)

Hecho: escalas OKLCH generadas y verificadas; capa semántica de tokens con tres niveles de superficie en oscuro; V1 a V12 en `validar_paleta.py` y reglas ESLint (grilla de 4 px, sin primitivas); `Chip`, `SinDato`, `Boton`, `Cifra`, `Tarjeta` con todos sus estados; densidad Cómoda/Compacta; objeciones N1 a N8 de G24 y B1 a B4 de la revisión de UX; Muestrario con escalas, superficies, tipografía y componentes; bug del tema «Sistema». `scripts\verificar.ps1` 13/13. Decisiones V5-147 a V5-156. UX: aprobada tras cerrar B1 a B4.

Pendiente: fuentes Inter y JetBrains Mono (necesitan permiso para bajarlas); decidir `--spacing: 4px` (V5-151); ítems G27-1 a G27-9.

## G27 · Pantallas (21/12/2026, rama `v5/g27-pantallas`)

Hecho: «Decidir hoy» en tres zonas; procedencia uniforme en cada tarjeta; DS6 a DS13 con reglas automáticas; crosshair y «Ver como tabla» en todos los gráficos; un solo diccionario de etiquetas; claves estables; sin cajas dentro de cajas salvo tres justificadas; raíz de 16 px. `scripts\verificar.ps1` 13/13. Economista: aprobada tras cerrar 2 bloqueantes. UX: aprobada tras cerrar 4 bloqueantes. Decisiones V5-157 a V5-164.

Pendiente: fuente real del CCL/MEP/oficial desde el backend; fuentes Inter y JetBrains Mono; pendientes menores de UX (V5-164).

## G28 · Versión 3.4.0 (21/12/2026, rama `v5/g28-version`)

Hecho: versión 3.4.0, `NOVEDADES.md`, README con capturas nuevas, `ESTADO.md` y contrato OpenAPI. `scripts\verificar.ps1` 13/13. Economista: corrigió una afirmación falsa sobre las fuentes agregadas (nacen inactivas) y sugirió precisiones, aplicadas.

## Publicación de la 3.4.0 (21/12/2026)

`scripts\publicar.ps1` terminó con «PUBLICACIÓN COMPLETA» y autoprueba OK. Commit publicado `fc2c9ae`, tag `v3.4.0`, release
<https://github.com/agustinlacorazza/asistente-inversor/releases/tag/v3.4.0> (marcado como último, solo el instalador).
Instalador local: `instalador\Inversor-3.4.0-Setup.exe`; los paquetes 3.3.0 se movieron a `publicaciones_anteriores\`.

Sin comprobar: instalar o actualizar la 3.4.0 en esta PC; las páginas de tarifas y las fuentes nuevas contra la red real.

## Publicación de la 3.5.0 (21/12/2026)

`scripts\publicar.ps1` terminó con «PUBLICACIÓN COMPLETA» (verificar 13/13 incluido). Commit publicado `2bfcb65`, tag `v3.5.0`. Instalador local: `instalador\Inversor-3.5.0-Setup.exe`; los paquetes 3.4.0 se movieron a `publicaciones_anteriores\`.

Sin comprobar: instalar o actualizar la 3.5.0 en esta PC; el efecto de la regla y del costo repartido con datos reales.
