# 08 · Cómo quedó construido

Los documentos 00 a 06 son la especificación original (el plan). Este describe lo que existe de verdad.

## Recorrido de una corrida (`codigo/inversor/pipeline.py`)

```
ingesta -> chequeos -> analítica -> backtest -> cartera -> [agentes IA] -> proyecciones -> informe
```

Si falla un chequeo crítico (sin CCL, S&P 500 o precios de bonos al día), no se genera recomendación.

La elección de bonos descarta los que no operaron. data912 pone el volumen en 0 al empezar cada día, así que
si **ninguno** operó (feriado, fin de semana, antes de la apertura) el volumen se toma como s/d: no se
descarta a nadie, se usan los precios del último cierre y queda un aviso.

## Módulos (`codigo/inversor/`)

| Archivo | Responsabilidad |
|---|---|
| `comun.py` | Rutas, configuración, carga del perfil, fechas, formato argentino |
| `perfil.py` | Validación del perfil |
| `fuentes.py` | Un cliente por fuente, con reintentos y copia en disco |
| `db.py` | Esquema SQLite y todo el SQL |
| `ingesta.py` | Descarga y controles de calidad |
| `renta_fija.py` | Flujos, TIR, duración, convexidad, paridad |
| `analitica.py` | Métricas de acciones, bonos, pesos, fondos y tablero macro |
| `backtest.py` | Prueba histórica mes a mes y aprobación de reglas |
| `cartera.py` | Reparto, límites duros, elección de bonos y letra, compras |
| `proyecciones.py` | Simulación y pruebas de estrés |
| `agentes.py` | IA opcional y verificación de cifras y fuentes |
| `informe.py` | Textos por reglas, seguimiento, Markdown y HTML |
| `servidor.py` | Servidor local del panel |
| `escritorio.py` | Ventana propia, instancia única, registro, avisos de error y accesos directos |
| `vigia.py` | Cuándo apagarse según las ventanas abiertas |
| `acceso_directo.ps1` | Crea o quita un acceso directo de Windows |
| `__main__.py` | Línea de comandos |

El panel es `software/web/` (HTML, CSS y JavaScript sin librerías ni internet). Lee
`/api/estado`, `/api/progreso`, `/api/salud` y `/api/sesion`; envía `/api/simular`, `/api/actualizar`,
`/api/aprobar`, `/api/latido` y `/api/adios` (y el lanzador, `/api/abrir`).

## Base de la versión 2 (etapa 9)

- **Perfil:** `config/perfil.json` es el ejemplo; `software/datos/perfil_usuario.json` se superpone.
  La corrida lo valida y no genera nada si está mal.
- **Base:** migraciones numeradas en `db.MIGRACIONES` (nunca borran). Copia antes de migrar y antes de
  cada corrida (`software/datos/copias/`, últimas 12). Las tablas `aportes`, `perfiles`, `tiempos`,
  `tenencias`, `mapa_instrumentos`, `operaciones`, `ordenes` y `verificaciones` existen pero todavía no
  se usan.
- **Servidor:** `servidor.servir()` devuelve el objeto (`direccion`, `token`, `apagar()`, `esperar()`).
  Todo `POST` exige el encabezado `X-Inversor` con el token de ese arranque; hay política de contenido y
  no se comparten puertos.
- **Pruebas:** corren sobre carpetas temporales (`tests/__init__.py`), nunca sobre tus datos.

## Aplicación de escritorio (etapa 10)

- **Entrada:** `software/Inversor.pyw` (`--generar`, `--instalar`, `--quitar`). Con `.venv` usa su `pythonw`.
- **Instancia única:** `datos/instancia.lock` (lo libera el sistema aunque el proceso muera) y
  `datos/instancia.json` con el puerto; se confirma con `/api/salud`.
- **Apagado:** la ventana avisa al cerrarse (`fetch` con `keepalive`; `sendBeacon` no admite el token) y el
  programa sale a los 5 s. De respaldo, 5 minutos sin latidos, o 30 si el navegador sigue vivo: el
  navegador frena los temporizadores de las ventanas ocultas, y el doc 10 pedía 40 s.
- **Ventana:** Edge o Chrome con `--app`, perfil propio y `--disable-features=msImplicitSignin
  --disable-sync`. Sin eso, un perfil nuevo de Edge **inicia sesión solo con la cuenta de Windows y
  sincroniza** historial y contraseñas. La primera opción no está documentada por Microsoft: si una
  versión de Edge volviera a mostrar el cartel de sincronización, hay que revisarlo.
- **Iconos:** `herramientas/iconos.py` los regenera desde los SVG (`canvas` y `--dump-dom`, no
  `--screenshot`). Los `-chico.svg` son el dibujo para 16 y 24 px.
- **Pendiente de otras etapas:** pantalla de carga (11) y botón de accesos en Configuración (12). La ventana
  abierta desde la barra de tareas se agrupa como Edge, no bajo el acceso anclado.

## Fuentes de datos

BCRA (API v4), ArgentinaDatos (dólar, riesgo país, letras, plazos fijos, fondos), data912 (precios
locales), BYMA (cauciones), DolarApi (dólar del día) y Yahoo Finance (historia internacional).
Son gratuitas y sin garantía: pueden cambiar o caerse. data912, BYMA y Yahoo no son APIs oficiales
documentadas para este uso.

## Diferencias con la especificación

| Tema | Se planeó | Se hizo | Motivo |
|---|---|---|---|
| Dependencias | pandas, pydantic, yaml, typer, uv | Solo biblioteca estándar; `anthropic` opcional | Se instala y corre con doble clic |
| Panel | Streamlit + Plotly | Panel web propio con gráficos SVG | Mejor diseño, sin dependencias pesadas, funciona sin internet |
| Configuración | YAML | JSON | Sin dependencias |
| Pruebas | pytest | `unittest` | Sin dependencias |
| IA: acceso a datos | Herramientas de lectura | Se le entrega una foto de las métricas con marcas `{{id}}` | Más simple y más barato |
| Base de datos | Tablas por tipo de dato | Series, fotos diarias, corridas, recomendaciones y llamadas de IA | Suficiente para un usuario |

## Lo que falta (en orden sugerido)

> Casi todo lo de esta lista está planificado, con etapas y prompts, en la versión 2:
> [09_v2_plan_y_prompts.md](09_v2_plan_y_prompts.md).

**Para confiar en los números**
- Verificar los cronogramas 2038, 2041 y 2046 contra el prospecto.
- Comparar TIR y paridad de AL30, GD30 y GD35 con tu broker y agregar esos valores como prueba.
- Revisar los supuestos: caídas de estrés, probabilidad de reestructuración, escenarios de pesos.
- Hacer una primera corrida real con IA: solo se probó con un cliente simulado.

**Instrumentos**
- Bonos CER, TAMAR, duales y dollar linked; obligaciones negociables.
- Cronogramas de BOPREAL y de los bonos nuevos (AO27, AO28, AO29, AN29): hoy figuran sin analizar.

**Cartera**
- Cargar tus tenencias reales para que el aporte compre lo que está por debajo del objetivo.
- Solo el filtro de tendencia puede modificar la cartera si algún mes queda aprobado; la rotación de
  sectores es informativa aunque apruebe.
- Estrategias para bonos y pesos (carry, valor) y referencia de reparto igual.

**Panel y seguimiento**
- Selector pesos / dólares / pesos reales, descarga a CSV, historia de la TIR de cada bono, costo de IA
  acumulado por mes.
- Resultado de cada recomendación a 1, 3, 6 y 12 meses y contra la asignación fija.

**Ejecución**
- Órdenes por la API de PPI (primero en su entorno de prueba, con confirmación por orden). No está
  implementado: requiere tu cuenta y credenciales de prueba.

## Reglas para seguir desarrollando

1. La IA explica y propone; el código calcula y limita.
2. Ningún número sin origen en la base o en una fuente citada.
3. Ninguna regla de inversión se usa sin pasar la prueba histórica.
4. Los límites viven en `cartera.py` y tienen pruebas: si tocas la cartera, corre las pruebas.
5. Nada envía órdenes sin confirmación explícita.
