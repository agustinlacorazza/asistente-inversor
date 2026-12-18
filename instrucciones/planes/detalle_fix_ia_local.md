# Detalle de los arreglos de IA sobre v4 (17/12/2026)

Rama `v4/f09-fix-sse-ollama`. Sin unir a `main`, sin `push` y sin publicar.

## Qué se arregló

| Problema | Causa | Arreglo |
|---|---|---|
| 7 eventos `ia_avance` descartados | `analisis_ia.py` mandaba roles (`planes`, `redactor_<sección>`) donde la API exige un `TipoTarea` | Valores corregidos y normalización en el emisor (cambio de Qwen, revisado) |
| Sección `propuesta` fallida (`CHECK constraint failed`) | El evento `propuesta_lista` se intentaba guardar en `eventos_trabajo`, que no lo admite. Pasaba con cualquier proveedor cuando la IA proponía algún ajuste | `propuesta_lista` pasó a ser transitorio, sin migración: la propuesta ya queda en `propuestas_ia` |
| Pedidos a Ollama recortados (2050 tokens de entrada) y textos vacíos de contenido | El endpoint `/v1` de Ollama ignora `num_ctx` ([documentación](https://docs.ollama.com/api/openai-compatibility)) | Con Ollama se usa `/api/chat` (`adaptadores/ia/proveedores/ollama_nativo.py`). Otros servidores locales siguen por `/v1` |
| Respuestas en bucle hasta cortarse (~140 s) | Listas sin tope y sin penalidad de repetición | `maxItems` 40 y `repeat_penalty` 1,1 en el camino nativo |
| `que_vigilar` fallida tras un corte de 2,9 s | Un error transitorio local cerraba el pedido sin reintentar | Si el modelo ya había contestado, se reintenta una vez. Con Ollama apagado sigue fallando enseguida |

La causa del recorte y la del bucle salen de leer el registro, la base de desarrollo y la documentación de Ollama.
No se comprobaron con un modelo real.

## Pruebas nuevas

- `codigo/tests/pasarela/test_ollama_nativo.py`
- `codigo/tests/integracion/api/test_eventos_persistidos.py` (todos los tipos de evento)
- `codigo/tests/ia_grafo/test_grafo_ia.py`: todos los `ia_avance` pasan el contrato de la API
- `codigo/tests/test_tarea_ia_avance.py` (de Qwen; se le ordenaron los imports)

## Pendiente

- Correr un análisis real con el modelo local y mirar `%TEMP%\inversor-dev\registro\inversor.log`: no debe haber
  `Evento SSE omitido` ni secciones fallidas, y los tokens de entrada tienen que pasar de 2050. No se hizo porque
  las reglas del proyecto no permiten llamadas reales a la IA.
- `qwen3:14b`, el modelo de aquella corrida, ya no está instalado en Ollama: elegí el modelo en Configuración.
- Con el contexto completo (16384 por defecto) Ollama usa más memoria; si el modelo se vuelve muy lento, bajá el
  contexto en la configuración de IA local.
- `bea` y `eia` siguen rechazadas por su `robots.txt`; se dejó el aviso.
- `instrucciones/18_arquitectura_y_capas_v3.md` y `node_modules/` quedan fuera de git, sin tocar.
