# Protocolo de Invocación Agéntica Financiera (Local y Externa)

**Versión del protocolo:** `2.0` (`codigo/inversor/aplicacion/protocolo_ia.py`)  
**Alcance:** Proveedor local (**Ollama**) y proveedores externos (**Gemini**, **Claude**, **OpenAI**, **OpenRouter**).

---

## 1. Propósito y principios de inversión

Todo agente invocado por Inversor opera como miembro de un **comité profesional de análisis financiero y gestión bursátil** (mercado argentino BYMA/MAE e internacional NYSE/NASDAQ) bajo las siguientes premisas no negociables:

1. **Meta mínima de rendimiento real positivo sobre inflación:** cada análisis y propuesta debe evaluar si los instrumentos generan retorno real por encima de la inflación (local en pesos para instrumentos en ARS; externa/poder adquisitivo en USD para activos dolarizados), evitando liquidez ociosa sin justificación táctica.
2. **Matriz Riesgo × Horizonte obligatoria:**
   - **Riesgo bajo · Corto plazo (liquidez / meses próximos):** priorizar tasa real positiva en letras, caución y fondos de corto plazo frente a la inflación mensual y el CCL de equilibrio, minimizando riesgo de duración.
   - **Riesgo moderado · Mediano plazo (3 a 12 meses):** equilibrar devengamiento de renta fija (TIR en dólares, duration corta/media, letras) con exposición acotada a renta variable de calidad y activos de cobertura (oro/energía), manteniendo el CVaR bajo control.
   - **Riesgo mediano-alto · Largo plazo (+12 meses):** buscar capitalización compuesta real por encima de la inflación con ETFs/CEDEARs de índices amplios y sectores de crecimiento sin concentraciones ciegas ni valuaciones extremas sin respaldo.
3. **Cero vaguedades:** está prohibido emitir lugares comunes ("el mercado está volátil", "conviene diversificar") sin identificar activos concretos, tasas, múltiplos, hechos verificados `[[id]]` o marcas `{{...}}`.
4. **Higiene cuantitativa estricta (sistema anti-invención):** los agentes **no escriben números, montos ni porcentajes sueltos**; citan únicamente las marcas provistas (`{{ar.riesgo.valor}}`, `{{letra.S0001.tem}}`, `{{bono.GD29.tir}}`, `{{cartera.SPY.peso}}`, `{{plan.*}}`) o hechos verificados del Observatorio (`[[id]]`). El verificador determinista `completar()` descarta cualquier oración con dígitos no respaldados.
5. **Control determinista del código:** la IA explica, sintetiza noticias y propone hasta 3 ajustes tácticos acotados; el código siempre calcula asignaciones, simula proyecciones y aplica los límites duros del perfil. Nunca promete ganancias garantizadas, nunca emite órdenes a brokers ni recibe datos personales.

---

## 2. Arquitectura del grafo agéntico

1. **Lectores por eje (`lector_noticias`):** extraen hechos literales con citas textuales exactas desde documentos RSS verificados del Observatorio.
2. **Explicación de planes (`explicar_planes`):** baja el diagnóstico a riesgo bajo/corto, moderado (3 y 6 meses) y crecimiento/largo plazo comparando contra inflación y CVaR.
3. **Panel paralelo de 4 especialistas + Economista Jefe (`observatorio`):**
   - `analista_argentina`: inflación mensual, tasa real en pesos, brecha/CCL, reservas y riesgo país.
   - `analista_mundo`: Fed, tasas del Tesoro EE.UU., inflación global, energía, oro y mercados emergentes.
   - `analista_acciones`: negocio vs valuación/momentum en ETFs, CEDEARs y acciones locales.
   - `analista_renta_fija`: TIR/duration/ley de bonos USD y TEM vs inflación + CCL de equilibrio en pesos.
   - `pensador` + `critico_tesis`: tesis macro integrada con escenarios (base, favorable, adverso) y señales medibles.
   - `economista_modulo` (×8) + `economista_jefe` + `comite_estudio`: estudio económico bajo demanda (`15_observatorio_economico/08_estudio_economico.md`); mismas reglas: solo datos de mercado, marcas `{{est.*}}`, sin búsqueda web, una reparación de forma por llamada.
4. **Estratega (CIO) + Revisor de riesgo (CRO):** proponen hasta 3 ajustes en puntos porcentuales indicando vehículo, horizonte, perfil de riesgo favorecido y cita obligatoria; el CRO audita escenarios adversos.
5. **Redactores especializados + Verificador cuantitativo:** redactan Resumen Ejecutivo, Argentina, Mundo, Qué Vigilar y Costos, validando consistencia contra marcas.

---

## 3. Regla de aislamiento estricto para ejecución local (Ollama)

Cuando la persona selecciona **`Local (Ollama)`** (`dependencias.crear_pasarela_ia(proveedor="local")`):

- **Cero derivación automática a APIs externas:** salvo que se pase explícitamente `permitir_respaldo_externo=True`, todas las rutas del grafo fijan exclusivamente `Destino(proveedor="local")` y `respaldo_general=["local"]`. Si Ollama falla, la ejecución falla e informa el error técnico exacto en logs y en la UI, **sin consumir nunca Gemini, Claude, OpenAI ni OpenRouter**.
- **Sin bloqueo por `busqueda_web`:** se quita `"busqueda_web"` de `ruta.requiere` para que los 4 analistas bursátiles trabajen con el tablero local, precios históricos y hechos verificados del Observatorio en lugar de ser descartados por el enrutador.
- **Ejecución secuencial ordenada y plazos locales:** cuando `proveedor == "local"`, `analisis_ia.py` serializa los ejecutores (`max_workers=1`) para no saturar `concurrencia=1` de Ollama ni desperdiciar timeouts esperando turno en cola (`max_espera_turno_s >= 600s`), y `pasarela.py` eleva el límite por llamada local hasta `240s`.

---

## 4. Adaptación técnica de `AdaptadorLocal` (Ollama)

Para evitar fallos de formato JSON o timeouts con modelos de código abierto (`qwen3`, `gemma3`, `deepseek-r1`):

- **Desactivación de razonamiento largo en `qwen3` (`"think": False`)** y `temperature=0.3`, `keep_alive="10m"`, más `num_ctx` y `num_gpu` configurados según hardware (`gpu_alta`, `gpu_media` o `cpu_estandar`).
- **Limpieza de bloques `<think>...</think>` y marcas `{{...}}`:** `extraer_json_texto()` remueve razonamiento oculto y decodifica con `JSONDecoder.raw_decode` para no confundirse con llaves dobles `{{marca}}` dentro del texto o razonamiento.
- **Cadena de compatibilidad de esquema:** intenta `json_schema` → si Ollama rechaza o devuelve 400/500, reintenta con `json_object` → y en último caso sin `response_format` apoyándose en el esquema inyectado en el prompt de sistema (además de reintentar sin `"think"` si una versión vieja de Ollama no soporta el flag).

---

## 5. Diagnóstico rápido ante problemas

- **Activá el registro técnico:** en la app consultá **Sistema → Registros** (`inversor.ia`) o el archivo de logs de sesión. Cada llamada registra proveedor, modelo, latencia, tokens, código HTTP y motivo de descarte en el enrutador (`sin_modelo`, `sin_clave`, `desactivado`, etc.).
- **No uses otro proveedor sin verlo:** las secciones guardan qué `proveedor` y `modelo` las generó realmente y muestran aviso en Actividad si algún paso falló.
