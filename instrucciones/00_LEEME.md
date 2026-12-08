# Sistema de análisis e inversión mensual — Especificación

> **Esta es la especificación original (el plan).** El sistema ya está construido: para usarlo lee
> [07_manual_de_uso.md](07_manual_de_uso.md) y para saber cómo quedó y qué falta,
> [08_como_quedo_construido.md](08_como_quedo_construido.md). Donde difieran, vale el 08.
> La **versión 2** (aplicación de escritorio, PPI, cartera real) está en
> [09_v2_plan_y_prompts.md](09_v2_plan_y_prompts.md), [10](10_v2_escritorio_y_experiencia.md) y
> [11](11_v2_ppi_cartera_y_ordenes.md). Los planes a 3 y 6 meses y el inicio interactivo, en
> [12](12_planes_3_y_6_meses.md).

Este set de documentos describe el sistema completo para que lo programes por etapas con Claude Code (Sonnet). Parte del prototipo actual (`analisis.py`, `mercado.py`, `reglas.json`) y lo reemplaza por un proyecto ordenado, con base de datos, analítica verificable, agentes de IA, panel web con gráficos y proyecciones.

## Objetivo

Una vez por mes, el sistema:

1. Actualiza datos de Argentina y del mundo (precios, tasas, inflación, dólar, reservas, riesgo país, bonos, letras, cauciones, fondos, índices de tecnología/IA, energía, petróleo, etc.).
2. Calcula métricas, curvas, pruebas históricas y proyecciones **con código determinístico** (no con la IA).
3. Un equipo de agentes de IA explica la situación del último mes y del último año (país y mundo), analiza cada clase de activo y propone una cartera mensual **dentro de límites que fija el código**.
4. Un verificador comprueba que cada número y cada afirmación tenga respaldo (dato de la base o fuente citada).
5. Muestra todo en un panel web (Streamlit) con gráficos, proyecciones y el historial de recomendaciones y resultados.
6. (Etapa opcional final) Prepara órdenes en el entorno de prueba de PPI, que solo se envían con tu aprobación.

## Principios que no se negocian

- **La IA explica y elige; el código calcula.** Ningún número del informe sale "de la cabeza" del modelo: o viene de la base de datos, o de una fuente web citada con URL.
- **Toda regla de inversión se prueba antes de usarse**, con prueba histórica sin ver el futuro y contra un índice de referencia. Si no le gana a la referencia, no se usa (ya pasó con la rotación por puntaje: 5,5% anual contra 13,7% del S&P 500).
- **Límites en código, no en instrucciones.** Montos máximos, pesos máximos por activo y por emisor, y bandas de desvío los aplica el programa, aunque el modelo proponga otra cosa.
- **Nada se ejecuta solo.** Las órdenes reales requieren tu confirmación explícita, una por una.
- **No es asesoramiento financiero.** Es una herramienta para ordenar tu decisión; las proyecciones son escenarios, no promesas.

## Documentos

| Archivo | Contenido |
|---|---|
| `01_diagnostico.md` | Revisión en profundidad del prototipo actual: qué sirve, errores, sesgos y faltantes |
| `02_arquitectura_y_datos.md` | Estructura del proyecto, fuentes de datos verificadas, esquema de base de datos, calidad de datos |
| `03_analitica.md` | Métricas por clase de activo, motor de bonos, pesos, macro, pruebas históricas, construcción de cartera y proyecciones |
| `04_agentes.md` | Diseño del sistema agéntico: roles, herramientas, esquemas de salida, prompts, controles y costos |
| `05_frontend.md` | Panel web: páginas, gráficos y simulador de proyecciones |
| `06_plan_de_trabajo.md` | Etapas, criterios de aceptación y los prompts listos para pegar en Sonnet |
| `CLAUDE_proyecto.md` | Reglas para Claude Code dentro del proyecto nuevo (se copia como `CLAUDE.md`) |

## Cómo usarlo con Sonnet

1. Crea una carpeta nueva para el proyecto (por ejemplo `Documents\CODE\inversor`) y copia dentro esta carpeta `especificacion\` y el prototipo actual en `legado\`.
2. Copia `CLAUDE_proyecto.md` a la raíz del proyecto como `CLAUDE.md`.
3. Abre Claude Code en esa carpeta, elige Sonnet y pega el prompt de la **Etapa 0** de `06_plan_de_trabajo.md`.
4. Avanza etapa por etapa. No pases a la siguiente hasta que se cumplan los criterios de aceptación y los tests pasen.
5. Para la etapa de agentes, pídele a Claude Code que use el skill `claude-api` (está disponible en tu instalación) para escribir las llamadas a la API correctamente.

## Decisiones ya tomadas (y por qué)

| Decisión | Elección | Motivo |
|---|---|---|
| Lenguaje | Python 3.12+ | Ya lo usas; buen ecosistema de datos |
| Gestor de entorno | `uv` | Instalación reproducible y rápida |
| Base de datos | SQLite (un archivo) | Sin servidor; suficiente para un usuario; ya se usa |
| Panel web | Streamlit + Plotly | Todo en Python, gráficos interactivos, se ejecuta con un comando |
| IA | API de Claude (Messages API con herramientas), modelo `claude-opus-5-5` | Flujo controlado por código, corre en tu PC, costo bajo por mes |
| Frecuencia | Mensual (con opción de actualizar datos a diario) | Tu forma de invertir |
| Broker para ejecutar | PPI (entorno de prueba primero) | Tiene API y sandbox según su soporte |

## Costo estimado de la IA

Con `claude-opus-5-5` ($4 / $20 por millón de tokens de entrada/salida), entre 8 y 12 llamadas de agentes por mes y hasta ~40 búsquedas web: **del orden de US$ 3 a 8 por informe mensual**. Si quisieras bajarlo, los analistas pueden pasar a `claude-sonnet-5-5` ($2 / $10); es tu decisión. El costo real queda registrado en la base en cada corrida.
