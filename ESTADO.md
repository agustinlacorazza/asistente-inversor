# Estado

## 08/12/2026 · versión 0.1.0

Hecho:
- Datos, analítica, backtest, cartera con límites, proyecciones, informe, panel web y lanzadores.
- Agentes de IA implementados y probados con un cliente simulado.
- 22 pruebas automáticas.
- Corrida completa con datos reales (sin IA) y revisión del panel en navegador (escritorio, celular,
  claro y oscuro).

Sin probar todavía:
- Una corrida real con IA (tiene costo y requiere credencial).
- Cauciones con el mercado abierto (el 08/12 fue feriado).
- TIR de los bonos contra la que muestra un broker.

Pendientes: ver `instrucciones/08_como_quedo_construido.md`.

## Próximo: versión 2

Plan escrito en `instrucciones/09_v2_plan_y_prompts.md` (con los documentos 10 y 11).

**Etapa 9 (base): hecha** y unida a `main`, con el plan en
`instrucciones/planes/2026-12-08-etapa-9-base.md`. 58 pruebas pasan; panel revisado en navegador sobre una
copia de los datos (claro, oscuro, celular) y migración verificada en esa copia.

Los archivos del prototipo que estaban en la raíz se movieron, sin abrirlos, a `software/datos/legado/`
(fuera de git).

Detalles menores anotados en la revisión:
- La validación del perfil no revisa las secciones `bonos`, `pesos`, `backtest` ni `proyecciones`.
- Con un perfil inválido, la línea de comandos muestra el error como traza de Python.
- Si una copia de la base falla a mitad, puede quedar un archivo `.tmp` en `copias/`.

**Etapa 10 (aplicación de escritorio): hecha** y unida a `main`, con el plan en
`instrucciones/planes/2026-12-08-etapa-10-escritorio.md`. 99 pruebas pasan. Probado con la aplicación real
sobre una copia de los datos: ventana propia sin barra de direcciones, segundo arranque sin segundo
servidor, apagado 7 s después de cerrar, cierre a mitad de un informe (lo termina y se apaga) y cuadro de
error con una base dañada. Falta usarla sobre tus datos reales: en el primer arranque se migra la base
(deja antes una copia).

**Corregido (anterior a la etapa 10):** la fuente pone el volumen de los bonos en 0 al empezar cada día, así
que en feriados, fines de semana y antes de la apertura se descartaban todos y su parte pasaba a liquidez sin
aviso. Ahora, si ningún bono registra operaciones, se usan los del último cierre y el informe avisa que no se
pudo comprobar la liquidez. Si ningún bono cumple las reglas, queda dicho en "Límites que actuaron".

Detalles menores de la etapa 10:
- ~~Un panel abierto con una versión anterior no se detecta.~~ Corregido el 08/12/2026: el icono lo cierra
  y abre la versión nueva (probado entre procesos reales; 204 pruebas pasan).
- Abrir la ventana anclada desde la barra de tareas la agrupa como Edge.

Siguiente: etapa 11 (pantalla de carga del informe).

**Planes a 3 y 6 meses (doc 12, etapas P1 a P9): hechas** y unidas a `main`, con el plan en
`instrucciones/planes/2026-12-08-planes-3-y-6-meses.md`. 179 pruebas pasan. Panel revisado en navegador sobre una copia de los datos (claro, oscuro,
celular, monto chico, normal y enorme). Planes y paquete se arman en 1,4 s; la prueba histórica tarda
cerca de 1 minuto y se repite cada 3 meses.

**Qué dio la prueba histórica** (datos reales al 08/12/2026, configuración actual):

| Plan | Decisiones (indep.) | Pérdidas mayores a lo previsto | Dentro del rango (ideal 80%) | Le ganó a la referencia | Medio / referencia | Peor caída / referencia |
|---|---|---:|---:|---:|---|---|
| Moderado 3 m | 84 (28) | 1 | 52% | 38% | 0,6% / 1,7% | −16,2% / −13,8% |
| Alto 3 m | 84 (28) | 2 | 49% | 43% | 2,4% / 2,7% | −23,7% / −26,9% |
| Moderado 6 m | 81 (14) | 1 | 51% | 48% | 3,8% / 4,1% | −17,8% / −10,6% |
| Alto 6 m | 81 (14) | 1 | 54% | 53% | 8,0% / 6,9% | −22,9% / −21,4% |

El control de riesgo aguantó, pero **no hay ventaja demostrada** sobre la referencia y el rango probable
quedó angosto (se escapó más por arriba que por abajo). Las reglas de tendencia y de sectores no aprobaron,
así que no inclinan los planes. No se ajustaron parámetros para que apruebe.

**Decidido el 08/12/2026:** los planes quedan **sin prima de las acciones** y sin los costos propuestos
(`null` en `codigo/config/planes.json`). Las acciones se toman rindiendo la tasa del Tesoro y se descuenta
el costo del perfil; por eso pesan menos y quedan más dólares sin invertir.

Sin probar todavía: la explicación de los planes con IA real, y el cierre de un plan con datos reales (el
primero vence a los 3 meses).

**IA a elección (Claude, OpenAI o Gemini): hecha** y unida a `main`, con el plan en
`instrucciones/planes/2026-12-08-ia-openai-gemini.md`. 195 pruebas pasan. El panel se revisó con Gemini simulado. **No se hizo ninguna llamada real**: falta una
primera corrida con tu clave para confirmar que la API la acepta y ver cuánto cuesta.

**Carga y prueba de claves de IA en el panel (DPAPI + 2 preguntas de recuperación): hecha** en la rama
`claves-ia-panel`, con diseño en `instrucciones/planes/2026-12-08-claves-ia-panel-diseno.md`. Permite pegar la
API key en **Actualizar informe**, probar conexión sin gasto (`/models`, tilde verde), guardar cifrado con DPAPI
de Windows + contraseña/PIN y recuperar acceso respondiendo 2 preguntas propias.

