# Análisis con IA de OpenAI o Gemini, además de Claude

Pedido del 08/12/2026: poder elegir con qué IA se hace el análisis al generar el informe.

## Decisiones

- **Un proveedor por corrida**: Claude, OpenAI o Gemini. No se corren varios para comparar.
- **Solo biblioteca estándar**: OpenAI y Gemini se llaman por HTTPS con `urllib`. Claude sigue con `anthropic`.
- **Claves en variables de entorno** (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`). El programa no
  las guarda, no las muestra y no las manda al navegador: al panel solo le dice si están o no.
- El flujo no cambia: 4 analistas, estratega, límites en código, revisor, redactor y verificador. Las reglas de
  cifras (marcas `{{id}}`) y de fuentes valen igual para los tres.

## Pasos

1. `proveedores.py`: adaptadores `Claude`, `OpenAI` y `Gemini` con el mismo método
   `conversar(sistema, mensaje, herramienta, esquema, esfuerzo, buscar, ajustes, uso, urls)`.
2. `agentes.py` usa el adaptador del proveedor elegido; `pipeline.mensual(..., proveedor=)`.
3. Terminal: `mensual --ia [claude|openai|gemini]`.
4. Panel: selector de IA en "Actualizar informe", con aviso si falta la clave (`GET /api/ia`).
5. Pruebas sin red (`test_proveedores.py`), manual y documento 08.

## Diferencias conocidas entre proveedores

| | Claude | OpenAI | Gemini |
|---|---|---|---|
| Búsqueda limitada a los dominios del perfil | sí | sí | **no** (la API no lo permite) |
| Tope de búsquedas por analista | sí | sí | no |
| Direcciones de las fuentes | las de la página | las de la página | enlaces de redirección de Google |

Nada de esto se probó contra las API reales: no se hacen llamadas pagas sin permiso. Las pruebas imitan las
respuestas según la documentación oficial leída el 08/12/2026.
