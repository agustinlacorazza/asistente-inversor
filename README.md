# Inversor

Programa de escritorio para Windows que ayuda a decidir en qué poner el aporte de cada mes desde Argentina. Tiene una sola vara para todo: si lo que propone le gana o no a la inflación.

![Decidir hoy](docs/capturas/decidir-hoy.png)

Corre en tu computadora. Baja datos públicos (BCRA, INDEC, BYMA, ArgentinaDatos y algunos más), hace las cuentas y arma un reparto por tipo de activo. Una IA, la que elijas, puede explicar y proponer ajustes, pero los números y los límites los pone el código. No manda órdenes a ningún broker: te dice qué comprar y vos lo cargás donde operás.

**[Descargar el instalador (3.5.0)](https://github.com/agustinlacorazza/asistente-inversor/releases/latest)**. Es para Windows 10 u 11 de 64 bits, se instala sin permisos de administrador.

Todas las capturas de este documento salen de una base de prueba con datos sintéticos, no de una cartera real.

## La vara

En pesos, quedarse quieto pierde. En dólares, cualquier ganancia puede evaporarse si el dólar sube menos que los precios. Por eso Inversor no mide en una moneda cualquiera: mide el rendimiento **real, en pesos**, descontada la inflación.

Y no promete lo imposible. Ningún activo le gana a la inflación todos los meses; el mejor de los que se miran lo logra en poco más de la mitad. Así que en vez de un número único, cada plan muestra tres cosas:

- el rendimiento real que se espera,
- la chance de terminar por debajo de la inflación,
- y cuánto se perdería en el peor 5 % de los escenarios.

Un plan no se recomienda si espera perderle a la inflación o rendir menos que dejar la plata en lo más seguro. Si ninguno pasa ese piso, la pantalla dice que hoy no hay una inversión que lo justifique, en lugar de forzar una recomendación.

Después de elegir, el seguimiento compara mes a mes lo que pasó con la inflación que publica el INDEC.

## Recorrido

### Decidir hoy

Elegís los brokers que usás, ponés el aporte y el objetivo (crecer a largo plazo, o rendir en 6 o en 3 meses). Con eso aparece cuánto se espera ganar por encima de la inflación, en porcentaje y en pesos, la chance de perderle, el escenario muy malo, el costo y cuánto queda en liquidez; después, el reparto por clase de activo, qué comprar y en qué broker sale más barato, entre los que tienen tarifa. Cada clase tiene un tope y la barra muestra cuándo el reparto está pegado a él. Las comisiones de IOL, PPI y Bull se leen de su página pública; las demás se cargan a mano. La IA queda en un panel aparte.

Cambiar el monto o el objetivo recalcula al instante en el navegador, sin volver a bajar datos. Al aprobar, la decisión queda guardada y empieza a seguirse.

### Planes

Cuatro alternativas lado a lado (moderado o con más riesgo, a 3 y a 6 meses), con rango, chance de perderle a la inflación y pérdida del peor 5 %. Elegís una y pasa a la lista de planes que estás siguiendo.

![Planes](docs/capturas/planes.png)

### Mercados

Dólar oficial, MEP y CCL, riesgo país, reservas, tasas, inflación mensual e interanual y la esperada por el mercado, con gráficos por plazo y una tabla equivalente de cada uno. También hay pestañas para el mundo, acciones y CEDEARs, bonos en dólares, pesos (letras, bonos CER y obligaciones negociables) y fondos.

![Mercados](docs/capturas/mercados.png)

### Observatorio y estudio económico

El Observatorio lee noticias de fuentes oficiales y medios económicos y arma una lectura por eje (dólar, tasas, inflación...) con hechos citados. Cada lectura deja señales medibles con fecha de vencimiento, que el código verifica sin IA el mes siguiente.

Desde la 3.3.0 hay además un estudio económico completo, que se hace cuando lo pedís. Funciona como un equipo chico de economistas: ocho módulos (actividad y empleo, precios, tasas, tipo de cambio y externo, deuda soberana, el mundo, sectores y mercado de instrumentos) trabajan sobre un cuaderno de datos del día, un economista jefe los junta en una tesis con escenarios, y un comité revisa el resultado. Al final se indica qué favorece o perjudica a cada tipo de activo a 3, 6 y 12 meses.

![Estudio económico](docs/capturas/estudio-economico.png)

Cada módulo explica la causa, el efecto y el dato que lo respalda, y también dice qué haría cambiar el cuadro y qué datos le faltaron.

![Módulos del estudio](docs/capturas/estudio-economico-modulos.png)

El texto del estudio de esta captura es de ejemplo. Lo que sí es real es la estructura y los controles: las cifras tienen que venir del cuaderno de datos, el estudio no puede inventar probabilidades numéricas y los escenarios tienen siempre un solo «más probable».

### Qué IA usa

En las acciones que usan IA (actualizar la lectura, rehacer escenarios, el estudio, «Preguntale a la IA») podés elegir el motor: automático, Gemini, Claude, OpenAI, OpenRouter o un modelo local con Ollama. Se recuerda la elección por pantalla.

![Selector de motor](docs/capturas/selector-de-motor.png)

El modelo local corre en tu computadora, no cuesta nada y no sale ningún dato. Con ese motor elegido no se gasta en la nube salvo que lo permitas. Las claves se guardan en el Administrador de credenciales de Windows y la pantalla de configuración tiene un tope de gasto mensual.

![Configuración de IA](docs/capturas/configuracion-ia.png)

A la IA nunca le llegan tus montos, tus tenencias ni nada que te identifique, solo datos de mercado y porcentajes. Hay una prueba automática que rompe el build si algún módulo de IA importa el contexto con tus datos.

Tiene tema claro y oscuro.

![Tema oscuro](docs/capturas/decidir-hoy-oscuro.png)

## De dónde salen los datos

| Qué | Fuente |
|---|---|
| Dólar oficial, MEP y CCL | DolarApi, ArgentinaDatos y el CCL implícito de data912 |
| Tasas, reservas, banda cambiaria, inflación y expectativas (REM) | BCRA |
| Letras, bonos CER, riesgo país, plazo fijo y fondos | ArgentinaDatos |
| Precios en vivo e historia de bonos | data912 |
| Tasa de caución | BYMA |
| Mundo y acciones (índices, Tesoro de EE. UU., petróleo, VIX) | Yahoo Finance |
| Actividad (EMAE), IPC nacional, desocupación | INDEC, vía datos.gob.ar |
| IPC de EE. UU. | BLS |
| Comisiones de brokers | Página pública de tarifas de InvertirOnline, PPI y Bull Market |
| Noticias | Bancos centrales y medios de economía por RSS, más las fuentes que agregues y actives |

Si una fuente falla, la corrida sigue con el último dato guardado y avisa de qué fecha es. Cuando falta un dato aparece «s/d»; el sistema no lo rellena.

## Instalación

1. Bajá `Inversor-estable-Setup.exe` de la [última versión](https://github.com/agustinlacorazza/asistente-inversor/releases/latest).
2. Ejecutalo. Windows va a mostrar una advertencia de SmartScreen porque el instalador no está firmado; es esperable.
3. Abrí Inversor desde el escritorio o el menú Inicio, aceptá el aviso legal y cargá tu perfil y tus brokers.
4. Usá **Generar informe** cuando quieras. No hace falta esperar a fin de mes: cada corrida actualiza todo con los datos del momento.

Los datos quedan en `%APPDATA%\Inversor\` y actualizar o reinstalar nunca los toca. Para pasar a una versión nueva, bajá el instalador nuevo y ejecutalo encima.

Para el modelo local necesitás [Ollama](https://ollama.com). Inversor puede instalar y descargar el modelo desde la pantalla de configuración.

## Lo que falta o no está comprobado

- Los lectores de tarifas de los brokers se escribieron sin pedir las páginas reales. Si el marcado difiere, el costo queda «Sin dato».
- Las fuentes de noticias nuevas se probaron con respuestas grabadas; la primera lectura real puede fallar en alguna.
- Los lectores de BLS y de datos.gob.ar están escritos contra la documentación de cada API y probados con respuestas grabadas. La primera descarga real puede mostrar diferencias de formato; si pasa, el dato queda en «s/d».
- El estudio económico se probó con IA simulada. Falta correrlo de punta a punta con un modelo local y con un proveedor real, y comparar su calidad.
- La inflación de EE. UU. que usan los planes es la de los últimos doce meses publicada, no la esperada.
- Los precios de Claude no están cargados en la configuración, así que el costo de un estudio con ese motor figura como «s/d».
- Los topes de chance de perderle a la inflación (35/30/25 % para el perfil moderado a 3/6/12 meses) son una propuesta, no una calibración. Se cambian en `codigo/config/planes.json`.
- El actualizador integrado (Velopack, con paquetes diferenciales) busca versiones en una carpeta local que se define en `empaquetado/actualizaciones.json`. Todavía no apunta a este repositorio, así que las versiones nuevas se instalan a mano desde la sección de releases.
- Solo Windows.

## Cómo está hecho

El motor es Python (FastAPI y SQLite) y la interfaz es React con TypeScript, en una ventana WebView2. El dominio, donde viven las cuentas, no hace entrada ni salida: no lee archivos, no abre conexiones ni conoce la base. Un contrato lo verifica en cada corrida. Hay una explicación más detallada, con diagrama, en [docs/como-funciona.md](docs/como-funciona.md).

Mismas entradas dan siempre el mismo resultado; el azar usa semilla fija. Las pruebas no usan red, ni IA real, ni datos de ninguna persona: son más de 1.400 en Python, más de 600 en la interfaz y recorridos completos con Playwright, además de un chequeo de que el motor de cálculo en TypeScript da lo mismo que el de Python sobre 4.500 casos.

### Para desarrollar

Hace falta Python 3.13 o más, [uv](https://docs.astral.sh/uv/), Node.js y el SDK de .NET (solo para empaquetar).

```powershell
# Verificación completa: lint, tipos, arquitectura, pruebas, auditoría de dependencias, interfaz y Playwright (~8 min)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1

# Abrir la aplicación en modo desarrollo
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\abrir_desarrollo.ps1

# Solo las pruebas de Python
uv run pytest
```

| Carpeta | Contenido |
|---|---|
| `codigo/inversor/` | Motor, dominio, adaptadores (base, fuentes, IA), API y ventana de escritorio |
| `codigo/config/` | Perfil, universo, comisiones, planes y proveedores de IA, en JSON con esquema |
| `codigo/tests/` | Pruebas de unidad, integración, arquitectura, seguridad, propiedades y golden |
| `interfaz/` | Interfaz React, el motor de cálculo del navegador y las pruebas de Playwright |
| `empaquetado/` y `scripts/` | Ejecutable, instalador y scripts de verificación y publicación |
| `instrucciones/` | Manual, decisiones de diseño y planes de cada etapa |

Los historiales de cada versión están en [NOVEDADES.md](NOVEDADES.md) y el estado del trabajo en [ESTADO.md](ESTADO.md).

## Licencia

Inversor es software libre bajo la [licencia MIT](LICENSE): podés usarlo, copiarlo, modificarlo y redistribuirlo, siempre que mantengas el aviso de copyright, y se entrega sin garantías. Las licencias de las librerías de terceros están en el archivo `TERCEROS.txt` que se incluye con el instalador. Cómo se firman las versiones: [política de firma de código](docs/POLITICA_DE_FIRMA.md).

## Aviso

Es una herramienta de uso personal para tener información, no asesoramiento financiero. Las proyecciones son escenarios, no promesas, y cada persona decide sobre su plata. Leé el [aviso legal](AVISO_LEGAL.md) completo antes de usarla.
