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
- Un panel abierto con una versión anterior no se detecta: hay que cerrarlo antes de usar el icono.
- Abrir la ventana anclada desde la barra de tareas la agrupa como Edge.

Siguiente: etapa 11 (pantalla de carga del informe).

**Planificado (doc 12):** planes deterministas a 3 y 6 meses con riesgo moderado y alto, e inicio interactivo
(monto editable que recalcula reparto, riesgo y compras al instante). Etapas P1 a P9, sin empezar.
