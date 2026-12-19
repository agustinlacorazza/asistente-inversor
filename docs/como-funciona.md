# Cómo funciona Inversor

Este documento explica qué pasa entre que apretás «Generar informe» y que ves una recomendación, y por qué el sistema está armado así. Para qué hace y cómo se ve, mirá el [README](../README.md).

## Una corrida de punta a punta

```mermaid
flowchart LR
    F[Fuentes públicas<br/>BCRA, ArgentinaDatos,<br/>BYMA, INDEC, BLS...] --> B[(Base SQLite<br/>local)]
    B --> D[Dominio<br/>cuentas puras]
    P[Perfil, universo,<br/>comisiones, planes] --> D
    D --> R[Reparto, planes<br/>y proyecciones]
    R --> V{Validación<br/>en código}
    I[IA a elección<br/>vía PasarelaIA] -. explica y propone .-> V
    V --> U[Pantalla]
    U --> A[Aprobación]
    A --> S[Plan seguido<br/>y medición mensual<br/>contra el INDEC]
```

1. **Se bajan los datos.** Cada fuente tiene su adaptador. Si una falla, se usa el último dato guardado y la pantalla avisa de qué fecha es. Cada número guarda de dónde vino.
2. **El dominio calcula.** Retornos, riesgo, reparto, planes, escenarios. Es código puro: mismas entradas, mismo resultado.
3. **La IA, si la pedís, explica.** Recibe datos de mercado y porcentajes. Lo que devuelve pasa por validaciones: una propuesta fuera de las bandas que fija el código se descarta.
4. **Vos aprobás.** La aprobación se valida otra vez en el servidor, aunque el navegador ya haya hecho la cuenta.
5. **Se sigue el plan.** Cada mes se compara con la inflación publicada y se avisa si hay algo para revisar. Nada se borra: un plan reemplazado queda guardado como tal.

## Capas

El código está dividido en capas y un contrato (`import-linter`) falla si una capa importa lo que no debe. Las reglas que más importan:

| Regla | Para qué sirve |
|---|---|
| El dominio no hace entrada ni salida (ni base, ni red, ni archivos, ni claves) | Las cuentas se pueden probar sin nada alrededor y no dependen de cómo se obtienen los datos |
| El dominio no lee la configuración | Los parámetros entran como argumentos, no se buscan en el medio de un cálculo |
| La aplicación no importa los SDK de IA | Todo pedido a un modelo pasa por un único lugar, la `PasarelaIA` |
| Los módulos de IA no pueden importar el contexto con tus montos y tenencias | Lo que sale hacia un proveedor externo no puede incluir datos personales, y el build lo comprueba |
| La ventana de escritorio no importa dominio ni adaptadores | La interfaz habla con el servidor local por la API y nada más |

De arriba hacia abajo: escritorio, API, adaptadores, aplicación, dominio, configuración y núcleo.

## Cómo se elige un plan

Los planes se arman a 3, 6 y 12 meses. Para cada uno el sistema busca el reparto que mejor rinde en términos reales, con estas condiciones:

- **Todo en pesos reales.** El rendimiento, el rango y la pérdida del peor 5 % se miden descontando la inflación esperada, no en dólares.
- **Piso de rendimiento.** Si un plan espera perderle a la inflación, o rendir menos que la liquidez, no se recomienda. Si ninguno lo supera, el resultado es «hoy no hay una inversión que lo justifique».
- **Tope de chance de perder.** Cada perfil tiene una probabilidad máxima de quedar por debajo de la inflación. Entre los planes que pasan el piso, se elige el de mejor rendimiento que respete ese tope. Los valores están en `codigo/config/planes.json` y son una propuesta que se puede cambiar.
- **Tope por clase.** Ninguna clase de activo pasa el límite del perfil, y la pantalla marca cuándo el reparto está pegado a él.
- **Regla probada o no se usa.** Una regla de inversión solo entra si aprueba una prueba contra datos históricos. Los parámetros no se tocan para que apruebe.
- **Dólares quietos fuera del optimizador.** Tener dólares sin invertir no se usa como refugio que mejora el resultado de un plan.

Los episodios de crisis (por ejemplo 2018) se convierten a pesos con el dólar y la inflación de su propio período, para no mezclar épocas.

## La IA

Todo pedido a un modelo pasa por la `PasarelaIA`, que se encarga de:

- elegir el proveedor (Gemini, Claude, OpenAI, OpenRouter o el modelo local con Ollama) según el orden configurado o el motor que elegiste en la pantalla,
- limitar el ritmo, reintentar y pasar a un respaldo si uno falla,
- aplicar el tope de gasto mensual,
- y, con el motor local, aislar el pedido para que no salga a la nube.

Lo que le llega a un modelo son series de mercado y porcentajes. Nunca montos de tu aporte, tenencias, ni datos que te identifiquen. Las claves viven en el Administrador de credenciales de Windows.

Las pruebas usan clientes simulados: ninguna llamada paga se hace por accidente al correr la suite.

## El estudio económico

Es la parte que más se parece a un trabajo de analista. Tiene cinco etapas y cada una la puede comprobar el código:

1. **Cuaderno de datos.** Antes de que intervenga ningún modelo, el código arma con lo que hay en la base un cuaderno por tema: último dato, variación, tendencia, percentil dentro de su historia y derivados como la tasa real esperada, la brecha cambiaria o el carry en dólares. Cada cifra tiene una marca (`{{est.*}}`).
2. **Ocho módulos.** Actividad y empleo, precios, monetario y tasas, cambiario y externo, fiscal y deuda, internacional, sectores y mercado de instrumentos. Cada uno recibe solo su parte del cuaderno y responde con una estructura fija: diagnóstico, mecanismos (causa, efecto, canal, evidencia), riesgos, qué cambiaría el cuadro y qué datos le faltaron. Corren de a uno, también con modelos en la nube, porque el limitador de la pasarela todavía no está probado con pedidos simultáneos del mismo rol.
3. **Economista jefe.** Recibe los ocho módulos resumidos, no los datos crudos, y escribe la tesis central, cómo se afectan los temas entre sí, tres escenarios (base, favorable y adverso, con un solo «más probable») y el efecto sobre cada clase de activo a 3, 6 y 12 meses.
4. **Comité crítico.** Revisa el trabajo con una lista de control y puede pedir una corrección.
5. **Controles automáticos.** Exigen un mínimo de cifras citadas por módulo, verifican que cada afirmación cierre con las series, cuentan las frases vacías y rechazan probabilidades numéricas inventadas: los escenarios usan solo categorías (más probable, posible, poco probable).

Cada estudio se guarda aparte sin pisar al anterior, con el motor y los modelos que se usaron, el costo y los avisos de los controles.

## Qué se prueba y cómo

| Qué | Cómo |
|---|---|
| Cálculo del dominio | Pruebas de unidad y de propiedades (Hypothesis), con semilla fija |
| Arquitectura | Contratos de `import-linter`, incluido que ningún módulo de IA vea datos personales |
| Resultados numéricos | Instantáneas *golden*: un cambio en un resultado solo se acepta con una revisión explícita |
| API | Esquema OpenAPI exportado y comparado, con tipos generados para la interfaz |
| Motor en el navegador | 3.000 casos de paridad exacta contra el de Python |
| Interfaz | Pruebas unitarias, recorridos de punta a punta, accesibilidad (WCAG 2.2 AA) y comparación visual |
| Dependencias | `pip-audit` y `npm audit`, con lista cerrada de paquetes permitidos |
| IA | Clientes simulados, nunca proveedores reales |

Todo eso corre con un solo comando, `scripts\verificar.ps1`, antes de unir cualquier etapa a `main`.
