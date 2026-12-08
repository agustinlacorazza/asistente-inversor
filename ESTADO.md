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

**Etapa 9 (base): hecha** en la rama `etapa-9`, con el plan en
`instrucciones/planes/2026-12-08-etapa-9-base.md`. 58 pruebas pasan; panel revisado en navegador sobre una
copia de los datos (claro, oscuro, celular) y migración verificada en esa copia.

Pendiente de la etapa 9: decidir qué hacer con los archivos del prototipo que están en la raíz sin subir a
git (no se abrieron ni se movieron).

Detalles menores anotados en la revisión:
- La validación del perfil no revisa las secciones `bonos`, `pesos`, `backtest` ni `proyecciones`.
- Con un perfil inválido, la línea de comandos muestra el error como traza de Python.
- Si una copia de la base falla a mitad, puede quedar un archivo `.tmp` en `copias/`.

Siguiente: etapa 10 (aplicación de escritorio).
