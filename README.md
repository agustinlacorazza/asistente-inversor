# Inversor — análisis y recomendación de inversiones, bajo demanda

Aplicación local de escritorio para analizar y ordenar inversiones desde Argentina: descarga datos públicos, calcula métricas y proyecciones vectorizadas, evalúa reglas históricas con control estadístico, compara costos entre brokers, valúa tu cartera real con rebalanceo por flujo y ofrece explicaciones opcionales con IA multiproveedor sin exponer tus datos personales. **No es una corrida mensual fija:** la ejecutás cuando quieras — una vez al mes, una vez por semana o el día que te interese — y cada corrida actualiza el sistema con los datos del momento.

> No constituye asesoramiento financiero. Las proyecciones son escenarios posibles, no promesas. Inversor no envía órdenes a brokers.

![Observatorio · Visión de la IA](instrucciones/planes/capturas_observatorio/3_observatorio_vision_ia.jpg)

**Observatorio económico — el pensamiento de la IA sobre la situación económica**, no un resumen de lo que pasó: panorama, lectura por eje con convicción, hechos citados de fuentes reales y autocrítica contra su lectura anterior. Corre aparte del informe determinista, que sigue siendo 100% calculado por código.

## Qué hace

- **Determinista primero, IA después:** el código calcula y pone los límites (cartera sugerida, proyecciones, planes a 3 y 6 meses); con las mismas entradas da siempre el mismo resultado. La IA solo explica dentro de bandas que el código valida, nunca decide un número.
- **Reglas validadas contra el historial:** una regla de inversión solo se usa si aprueba una prueba estadística contra datos históricos; los parámetros no se ajustan para forzar que apruebe.
- **Observatorio económico:** lectores de noticias + un modelo que arma una tesis explícita (panorama, lectura por eje, hechos citados, autocrítica) y queda sujeto a un tablero de aciertos mes a mes.
- **Multiproveedor de IA con respaldo:** Claude, OpenAI, Gemini, OpenRouter o un modelo local (Ollama/LM Studio) gratis y 100% privado — con límite de gasto, reintentos y cambio automático si uno falla.
- **Privacidad por diseño:** todo corre en tu computadora; a la IA solo le llegan datos de mercado y porcentajes, nunca tus montos, tenencias ni identidad. Las claves se guardan cifradas en el Administrador de credenciales de Windows.
- **Cartera real y costos de brokers:** valuación con tenencias reales, rebalanceo por flujo de aportes y comparación de comisiones entre brokers argentinos.
- **Calidad verificable:** pruebas unitarias, de arquitectura, de propiedades (Hypothesis), golden master y accesibilidad (WCAG 2.2 AA) corren en una sola verificación integral antes de cada etapa.

## Más capturas

Tomadas contra un servidor de prueba con datos 100% sintéticos (nunca contra datos reales de una persona).
Detalle completo, pantalla por pantalla, en [el muestrario del Observatorio](instrucciones/planes/2026-12-10-observatorio-muestrario.md).

![Resumen actual](instrucciones/planes/capturas_observatorio/1_resumen_actual.jpg)
**Resumen de una corrida** — cartera sugerida, reparto por clase y límites que actuaron, con el Observatorio integrado al menú lateral como una fuente más de contexto.

![Observatorio · Escenarios y señales](instrucciones/planes/capturas_observatorio/4_observatorio_escenarios_senales.jpg)
**Escenarios y señales** — la tesis se vuelve verificable: señales medibles con vencimiento, que el código mide sin IA al mes siguiente y alimentan un tablero de aciertos.

![Observatorio · Hoy](instrucciones/planes/capturas_observatorio/2_observatorio_hoy.jpg)
**Observatorio · Hoy** — fuentes activas, historias recientes procesadas y progreso en vivo al actualizar noticias.

![Observatorio · Fuentes](instrucciones/planes/capturas_observatorio/5_observatorio_fuentes.jpg)
**Fuentes** — catálogo de RSS verificadas una por una (`GET` real a cada URL), sin feeds fantasma.

![Gráfico Argentina](instrucciones/planes/capturas_observatorio/6_grafico_argentina.jpg)
**Argentina** — CCL, MEP, oficial y riesgo país, con selector de plazo y tabla alternativa.

![Gráfico Mundo](instrucciones/planes/capturas_observatorio/7_grafico_mundo.jpg)
**Mundo** — S&P 500, Nasdaq 100 y otros activos internacionales, misma mecánica de plazos y series.

## Empezar (versión instalada 3.0.0)

1. Ejecutá `publicaciones\Inversor-estable-Setup.exe` (instalación por usuario, sin permisos de administrador).
2. Abrí **Inversor** desde el acceso directo del Escritorio o Menú Inicio.
3. En la pantalla de bienvenida podés importar tus datos anteriores por copia segura o empezar de cero cargando tus brokers y aporte mensual.
4. Usá **Generar informe** cuando quieras (no hace falta esperar a fin de mes) y consultá **Mi cartera** para asignar tu aporte según tus tenencias reales.

## Desarrollo y verificación

Requisitos: Python `>= 3.13`, `uv`, Node.js / `npm` y SDK de `.NET` (para empaquetado Velopack).

```powershell
# Verificación integral (backend, arquitectura, OpenAPI, interfaz, Playwright, auditorías y paleta)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1

# Abrir la aplicación en desarrollo
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\abrir_desarrollo.ps1

# Probar empaquetado e instalación/actualización diferencial en entorno aislado
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\probar_actualizacion.ps1
```

## Estructura principal

| Carpeta | Contenido |
|---|---|
| `codigo/inversor/` | Motor, dominio puro, adaptadores SQLite/HTTP/IA/Velopack, API FastAPI y ventana WebView2 |
| `codigo/config/` | Configuración tipada, esquemas JSON, universo, bonos, comisiones y proveedores IA |
| `codigo/tests/` | Pruebas unitarias, integración, arquitectura, seguridad, propiedades Hypothesis y golden |
| `interfaz/` | Frontend React 19 + TypeScript + Vite + D3 + Playwright (`a11y`, `e2e`, `visual`) |
| `software/web/` | Salida compilada de la interfaz web servida por el backend |
| `empaquetado/` | Especificación PyInstaller (`inversor.spec`), punto de entrada e imagen del instalador |
| `instrucciones/` | Manual de uso (`07`), arquitectura final (`14`) y protocolo/planes (`13_estado_del_arte/`) |
