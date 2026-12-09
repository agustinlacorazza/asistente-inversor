# Novedades de Inversor

## 2.8.1 · 08/12/2026

- El análisis con IA ahora corre en paralelo desde el segundo cero (explicación de planes y los cuatro analistas juntos, y redacción por secciones verificadas de a una).
- Cada sección validada se muestra ni bien termina, y un fallo aislado ya no frena al resto del informe.
- Suma la séptima sección automática **Costos**, reutilización instantánea sin llamadas si los datos no cambiaron, y opción para regenerar solo la redacción reutilizando búsquedas.
- Nuevo comando `inversor evaluar-ia --simulada` para medir calidad y reglas sobre diez casos fijos.

## 2.8.0 · 08/12/2026

- Tus claves de IA ahora se guardan directamente en el Administrador de credenciales de Windows cifradas con DPAPI.
- Podés migrar tus claves guardadas con el sistema anterior usando tu PIN o las dos preguntas de recuperación.
- Pasarela unificada para Gemini, Claude, OpenAI, OpenRouter y modelos locales (Ollama / LM Studio) con límites por nivel, reintentos, respaldo automático, caché y tope mensual en dólares.
- Panel de Sistema → IA con prueba de conexión liviana, selector de modelos, telemetría de pedidos y protección del PIN de la aplicación.

## 2.7.0 · 08/12/2026

- Inversor ahora se instala por usuario sin permisos de administrador y con su propio ícono en el Escritorio y el menú Inicio.
- Al iniciar desde la versión instalada podés importar tus datos anteriores sin modificar ni mover la carpeta original.
- Incorpora búsqueda, descarga y actualización automática desde la carpeta de publicaciones con respaldo previo automático.
- Protección de datos ante versiones nuevas: si abrís una base creada por una versión posterior, el sistema la protege y te avisa qué versión necesitás.
- Opción en Sistema → Datos para borrar por completo tus datos y claves locales tras guardar un respaldo opcional.
