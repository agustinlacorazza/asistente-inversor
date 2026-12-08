# 04 · Sistema agéntico

## Idea central

Un flujo **controlado por código** con varios roles de IA especializados. El código decide el orden, valida cada salida y aplica los límites. Cada agente:

- lee datos **solo** mediante herramientas de lectura sobre la base (nunca inventa cifras);
- busca contexto en la web solo en dominios permitidos, con cita;
- devuelve **JSON validado** contra un esquema pydantic;
- escribe los números como **marcadores** (`{{m:AL30.tir}}`) que el código reemplaza por el valor real. Un marcador desconocido invalida la sección.

Superficie elegida: **Messages API de Claude con herramientas** (SDK oficial `anthropic` de Python), ejecutada en tu PC. Es un flujo de pasos fijos, no un agente abierto, así que no hace falta hospedar un bucle autónomo. Alternativa futura: Managed Agents de Anthropic con despliegue programado (corre en la nube, en beta y con costo adicional por tiempo de sesión).

## Flujo mensual

```
[código] actualizar datos → chequeos de calidad → analítica → backtests → proyecciones
        │
        ├─► A1 Analista Argentina ─┐
        ├─► A2 Analista Mundo ─────┤  (en paralelo)
        ├─► A3 Analista Renta Variable (tecnología/IA, energía, sectores, Argentina) ─┤
        └─► A4 Analista Renta Fija y Pesos (bonos, letras, CER, caución, FCI, ONs) ──┘
                                     ▼
                         A5 Estratega de cartera (propone ajustes tácticos)
                                     ▼
              [código] aplica bandas y límites duros → cartera final + compras del aporte
                                     ▼
                         A6 Control de riesgo ("abogado del diablo")
                              │ si objeta: 1 sola vuelta de revisión a A5
                                     ▼
                         A7 Redactor (informe final con marcadores)
                                     ▼
         [código] render de marcadores + verificación de fuentes → A8 Verificador
                                     ▼
          informe.json / informe.md / informe.html + panel  →  tu aprobación
```

## Roles

| Rol | Qué hace | Entrada | Salida (esquema) | Esfuerzo |
|---|---|---|---|---|
| A1 Analista Argentina | Explica el último mes y los últimos 12 meses: inflación vs REM, tasas, dólar y bandas, reservas, riesgo país, política económica, licitaciones, vencimientos | Herramientas de datos + búsqueda web | `InformeMacro` | medium |
| A2 Analista Mundo | Fed y tasas, dólar global, petróleo, IA (inversión, resultados de empresas), China, emergentes, materias primas | Igual | `InformeMacro` | medium |
| A3 Analista Renta Variable | Lectura de sectores y temas (tecnología/IA, energía, defensivos), acciones argentinas; qué subió, qué cayó y por qué; riesgos de valuación | Métricas, backtests, web | `InformeClase` | medium |
| A4 Analista Renta Fija y Pesos | Curvas de bonos AL vs GD, spreads, bonos nuevos, letras y tasa real esperada, breakeven vs banda, caución, FCI | Métricas, curvas, web | `InformeClase` | medium |
| A5 Estratega | Propone ajustes a la asignación estratégica, solo usando estrategias aprobadas o argumentos explícitos; explica cambios vs el mes anterior y qué lo haría cambiar de opinión | Informes A1–A4, cartera estratégica, backtests, resultados pasados | `PropuestaTactica` | high |
| A6 Control de riesgo | Busca fallas: concentración, escenarios adversos, supuestos débiles, contradicciones con los datos | Propuesta final ya limitada por código | `CriticaRiesgo` | high |
| A7 Redactor | Escribe el informe para vos, claro y sin jerga innecesaria | Todo lo aprobado | `InformeMensual` | medium |
| A8 Verificador | Revisa coherencia entre texto, datos y propuesta; lenguaje de certeza indebida; afirmaciones sin fuente | Informe renderizado + datos | `Verificacion` | high |

## Herramientas (solo lectura, definidas con `strict: true`)

| Herramienta | Parámetros | Devuelve |
|---|---|---|
| `consultar_metricas` | `tickers[]`, `metricas[]` | Valores con su id de marcador, fecha y fuente |
| `consultar_serie` | `serie`, `desde`, `hasta`, `frecuencia` (d/s/m) | Serie resumida (máx. 120 puntos) + variación mes y año |
| `consultar_curva` | `tipo`: bonos_usd_ley_local, bonos_usd_ley_ny, letras, cer, caucion | Puntos (plazo/duración, tasa) |
| `tablero_macro` | `region`: argentina \| mundo | Último dato, variación mensual y anual de cada indicador |
| `consultar_backtests` | — | Estrategias, métricas y si están aprobadas |
| `consultar_proyecciones` | `escenario` | Percentiles por horizonte y supuestos |
| `cartera_estrategica` | — | Pesos objetivo, bandas y límites del perfil |
| `historial` | `meses` | Recomendaciones, narrativas y resultados de meses anteriores |
| `calendario_pagos` | `meses` | Vencimientos de cupones y capital de deuda soberana |
| `avisos_calidad` | — | Datos viejos o dudosos de esta corrida |

Además, la herramienta de servidor **búsqueda web** (`web_search_20260209`) con `max_uses` 8 por analista y `allowed_domains` desde `config/fuentes.yaml`. Lista inicial: `bcra.gob.ar`, `indec.gob.ar`, `argentina.gob.ar`, `byma.com.ar`, `ambito.com`, `cronista.com`, `infobae.com`, `lanacion.com.ar`, `iprofesional.com`, `bloomberglinea.com`, `reuters.com`, `apnews.com`, `federalreserve.gov`, `bls.gov`, `eia.gov`, `imf.org`, `cnbc.com`.

## Esquemas de salida (pydantic, resumidos)

```python
class Afirmacion(BaseModel):
    texto: str                 # puede contener marcadores {{m:...}} {{s:...}} {{p:...}}
    fuentes: list[str]         # URLs (para hechos de la web); vacío si solo usa marcadores

class InformeMacro(BaseModel):
    region: Literal["argentina", "mundo"]
    resumen_mes: list[Afirmacion]        # 3–6 puntos
    resumen_anual: list[Afirmacion]      # 3–6 puntos
    senales: dict[str, Literal["mejora", "estable", "empeora"]]
    riesgos_proximos: list[Afirmacion]
    eventos_proximo_mes: list[Afirmacion]

class Oportunidad(BaseModel):
    ticker: str
    tesis: str
    evidencia: list[Afirmacion]
    riesgos: list[str]
    confianza: Literal["baja", "media", "alta"]

class InformeClase(BaseModel):
    clase: str
    lectura: list[Afirmacion]
    oportunidades: list[Oportunidad]
    a_evitar: list[Oportunidad]

class Ajuste(BaseModel):
    objetivo: str              # clase o ticker del universo
    delta_pp: float            # puntos porcentuales; el código los limita a las bandas
    motivo: str
    estrategia_respaldo: str | None   # nombre de estrategia aprobada, si aplica

class PropuestaTactica(BaseModel):
    ajustes: list[Ajuste]
    cambios_vs_mes_anterior: list[Afirmacion]
    escenario_central: str
    que_me_haria_cambiar: list[str]

class CriticaRiesgo(BaseModel):
    objeciones: list[Afirmacion]
    escenario_adverso: str
    aprobado: bool
    cambios_sugeridos: list[Ajuste]

class InformeMensual(BaseModel):
    titular: str
    situacion_argentina: list[Afirmacion]
    situacion_mundo: list[Afirmacion]
    recomendacion: list[Afirmacion]       # la tabla de pesos la arma el código
    por_que_cambia: list[Afirmacion]
    riesgos: list[Afirmacion]
    que_vigilar: list[Afirmacion]

class Verificacion(BaseModel):
    aprobado: bool
    problemas: list[str]
```

## Marcadores

| Formato | Significado | Ejemplo |
|---|---|---|
| `{{m:TICKER.metrica}}` | Métrica de esta corrida | `{{m:AL30.tir}}` → "16,2%" |
| `{{s:SERIE.campo}}` | Serie macro (`ultimo`, `var_mes`, `var_anio`, `fecha`) | `{{s:bcra_29_rem.ultimo}}` |
| `{{p:ESCENARIO.campo}}` | Proyección | `{{p:cartera_base.p50_5a}}` |
| `{{r:TICKER.peso}}` | Peso recomendado final | `{{r:SPY.peso}}` |

El renderizador formatea según el tipo (porcentaje, pesos, dólares, puntos básicos) con formato argentino. Si un marcador no existe, la sección vuelve al agente una vez con el error; si vuelve a fallar, se publica marcada como "sin verificar".

## Controles (los aplica el código)

1. **Validación de esquema** en cada salida; un reintento con el error si no valida.
2. **Procedencia de URLs**: cada URL citada debe haber aparecido en los resultados de búsqueda de esa misma llamada; si no, se elimina la afirmación.
3. **Cifras sueltas**: una expresión regular detecta números con `%`, `$` o `US$` escritos fuera de marcadores en el texto; se rechazan salvo fechas y citas textuales con fuente.
4. **Límites de cartera**: los ajustes de A5 se recortan a las bandas y límites duros; cada recorte queda registrado y se muestra en el informe.
5. **Una sola vuelta de revisión** entre A6 y A5; si sigue objetado, se publica la cartera estratégica sin ajustes tácticos y las objeciones.
6. **Sin ejecución**: ningún agente tiene herramientas que modifiquen datos, envíen mensajes u órdenes.
7. **Registro completo**: prompts, respuestas, uso de tokens, costo y búsquedas de cada llamada se guardan por corrida.
8. **Privacidad**: los agentes no reciben tu nombre ni datos de cuentas; las búsquedas web no incluyen datos personales.

## Configuración de la API (verificar con el skill `claude-api` al codificar)

- Modelo `claude-opus-5-5` en todos los roles (opción tuya: `claude-sonnet-5-5` para A1–A4 y A7 para bajar costo).
- Pensamiento adaptativo (en este modelo no se puede desactivar); controlar profundidad con `output_config.effort` según la tabla de roles. El valor por defecto de este modelo es `medium`: fijarlo explícitamente.
- `tool_choice` en `auto` (este modelo rechaza forzar herramientas); salida estructurada con `client.messages.parse()` / `output_config.format`. Si la API no permite combinar salida estructurada con búsqueda web en la misma llamada, hacer dos llamadas: investigación (texto + citas) y luego estructuración.
- Respaldo ante rechazos: beta `server-side-fallback-2026-07-01` con `fallbacks="default"`, y revisar siempre `stop_reason` (`refusal`, `pause_turn`, `max_tokens`) antes de leer el contenido.
- Streaming con `max_tokens` amplio (~64.000) y `.get_final_message()`.
- Caché de prompts en el prompt de sistema y las definiciones de herramientas (son estables mes a mes).
- Llamadas de A1–A4 en paralelo con el cliente asíncrono.
- Credenciales: `ant auth login` o variable `ANTHROPIC_API_KEY` en `.env` (nunca en el código).

## Borradores de prompts de sistema

Guardar cada uno en `agentes/prompts/<rol>.md`. Texto común al inicio de todos:

> Sos parte de un sistema que ayuda a un inversor argentino que invierte una vez por mes, a mediano y largo plazo, y mide resultados en dólares. No das asesoramiento personalizado: analizás datos y argumentás. Reglas: (1) Toda cifra sale de una herramienta y se escribe como marcador `{{...}}`; nunca escribas un número de mercado de memoria. (2) Todo hecho de noticias lleva la URL de donde salió. (3) Si un dato falta o está marcado como viejo, decilo. (4) Distinguí hechos, interpretación y escenarios. (5) Evitá certezas: nada de "va a subir"; usá probabilidades cualitativas y condiciones. (6) Escribí en español claro, sin jerga innecesaria.

**A1 Analista Argentina**
> Tu tarea: explicar qué pasó en la economía y los mercados argentinos en el último mes y en los últimos 12 meses, y qué importa para el próximo mes. Empezá por `tablero_macro(argentina)` y `historial(3)`. Cubrí inflación contra expectativa (REM), tasas reales, dólar y su posición en la banda, reservas, riesgo país, decisiones de política, licitaciones del Tesoro y vencimientos de deuda. Usá la búsqueda web para causas y eventos, no para cifras que ya están en la base. Señalá qué cambió respecto de lo que dijo el informe anterior.

**A2 Analista Mundo**
> Igual que A1 para el contexto global: Reserva Federal y tasas del Tesoro, dólar global, petróleo, inversión y resultados en inteligencia artificial y semiconductores, China, emergentes y materias primas. Explicá el canal por el que cada tema afecta a un inversor argentino (CEDEARs, bonos, tipo de cambio).

**A3 Analista Renta Variable**
> Analizá sectores y temas (tecnología/IA, energía, defensivos, internacional, acciones argentinas). Usá métricas de rendimiento, volatilidad, tendencia y los backtests. Para cada oportunidad o advertencia, mostrá la evidencia con marcadores y los riesgos. Recordá que las reglas de rotación no aprobadas en backtest no justifican por sí solas un cambio.

**A4 Analista Renta Fija y Pesos**
> Analizá las curvas de bonos en dólares (ley local vs Nueva York), spreads contra el Tesoro de EE.UU., bonos nuevos, letras y bonos CER, tasa real esperada, breakeven cambiario contra la banda, caución y fondos. Señalá el riesgo de concentración en un solo deudor (el Tesoro argentino).

**A5 Estratega**
> Partís de la cartera estratégica del perfil. Proponé ajustes solo si hay respaldo: una estrategia aprobada en backtest o un argumento explícito y verificable de los analistas. Cada ajuste: objetivo, puntos porcentuales, motivo. El código recortará lo que exceda las bandas. Explicá qué cambia respecto del mes anterior y qué te haría cambiar de opinión. "No cambiar nada" es una respuesta válida.

**A6 Control de riesgo**
> Tu trabajo es encontrar fallas en la propuesta: concentración, escenarios que la hagan perder mucho, supuestos débiles, contradicciones con los datos o con los backtests. Proponé cambios concretos solo si son necesarios. Aprobá si las fallas son menores.

**A7 Redactor**
> Escribí el informe mensual para el inversor con lo aprobado: titular, situación de Argentina y del mundo (mes y año), la recomendación y por qué cambia, riesgos y qué vigilar. La tabla de pesos y los gráficos los agrega el código; no los repitas. Máximo ~900 palabras.

**A8 Verificador**
> Revisá el informe ya renderizado contra los datos de la corrida: afirmaciones sin respaldo, contradicciones entre secciones, lenguaje de certeza indebida, recomendaciones que no coinciden con la tabla final. Aprobá o listá problemas concretos.

## Evaluación del sistema

- Guardar 6–12 informes y armar un conjunto de evaluación con criterios: cifras correctas, fuentes válidas, coherencia, claridad, utilidad. Medir antes de cambiar prompts o modelos.
- Métricas mensuales en el panel: tasa de marcadores inválidos, afirmaciones eliminadas por falta de fuente, objeciones de A6, costo por informe y resultado de las recomendaciones contra la asignación estratégica.
