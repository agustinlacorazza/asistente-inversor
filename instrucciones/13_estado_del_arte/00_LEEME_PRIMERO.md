# 13 · Inversor 3 — Protocolo técnico de construcción

Este protocolo describe **cómo tiene que quedar Inversor** en su versión 3 (la del "estado del arte") y
**cómo construirla paso a paso**. Lo va a ejecutar un agente de IA (Gemini, en Antigravity o en Gemini CLI)
y lo va a revisar una persona.

El sistema actual funciona: tiene 218 pruebas que pasan, datos reales, planes a 3 y 6 meses, IA a elección y
una aplicación de escritorio. La versión 3 **no se escribe desde cero**: se migra el sistema existente a una
arquitectura nueva, etapa por etapa, sin perder ningún cálculo que ya esté probado.

---

## 1. Orden de lectura

El agente DEBE leer, antes de tocar cualquier archivo y en este orden:

| # | Documento | Qué define |
|---|---|---|
| 0 | `AGENTS.md` (raíz; lo crea la etapa E0) | Reglas permanentes del proyecto |
| 1 | `00_LEEME_PRIMERO.md` (este) | Cómo trabajar, cuándo parar, qué entregar |
| 2 | `01_vision_y_principios.md` | Producto, alcance, invariantes, glosario |
| 3 | `02_arquitectura.md` | Capas, carpetas, decisiones (ADR), flujos |
| 4 | `03_backend.md` | Python, base, API, trabajos, registro |
| 5 | `04_datos_y_fuentes.md` | Fuentes externas, caché, calidad, procedencia |
| 6 | `05_motor_financiero.md` | Cálculos, reglas, riesgo, proyecciones, planes |
| 7 | `06_ia.md` | IA: roles, contratos, defensas, costos |
| 8 | `07_frontend.md` | React, TypeScript, estado, cliente de la API |
| 9 | `08_diseno_visual.md` | Estética, tokens, componentes, pantallas, gráficos, iconos, textos |
| 10 | `09_seguridad.md` | Modelo de amenazas y controles |
| 11 | `10_escritorio.md` | Programa instalado: ventana, instancia única, instalador, actualizaciones, carpetas |
| 12 | `11_calidad_y_pruebas.md` | Estrategia de pruebas y verificación |
| 13 | `12_etapas_y_prompts.md` | Las etapas E0 a E14 (con E5b, E7a, E7b, E8a y E8b), con criterios y prompts |
| 14 | `13_brokers_y_comisiones.md` | Brokers de la persona, catálogo de comisiones con fuente, rentabilidad neta |
| 15 | `14_informe_ia_y_actividad.md` | IA fuera del camino crítico, análisis por secciones, pantallas Informe y Actividad |
| 16 | `15_pasarela_ia.md` | Pasarela de IA: varios proveedores, niveles gratuito y pago, límites, reintentos, respaldo |
| 17 | `16_auditoria_y_contratos.md` | Auditoría previa: decisiones cerradas (D-..), contratos de datos y errores, DDL de las migraciones 5 a 11, blindajes de seguridad (S-..), orden y riesgos, comando de verificación por etapa |

**Precedencia:** donde `16_auditoria_y_contratos.md` decide algo, manda sobre los documentos `00` a `15` (los
puntos que tocó ya están corregidos en cada documento, con la referencia `16` D-.. o S-..). Si un agente
encuentra una contradicción que `16` no resuelve, para y pregunta.

En cada etapa, además, el agente DEBE releer las secciones que la etapa indica en "Leer antes".

Documentos anteriores que siguen valiendo como referencia de fórmulas y decisiones: `03_analitica.md`,
`04_agentes.md`, `08_como_quedo_construido.md` y `12_planes_3_y_6_meses.md`. Si alguno contradice a este
protocolo, **manda este protocolo**, salvo en fórmulas financieras: ahí manda el documento 12 y el código
probado, y la contradicción se informa.

## 2. Lenguaje normativo

- **DEBE / NO DEBE**: obligatorio. Incumplirlo hace que la etapa no esté terminada.
- **DEBERÍA / NO DEBERÍA**: lo esperado. Apartarse exige escribir el motivo en el informe de la etapa.
- **PUEDE**: opcional.
- Las cifras de este protocolo (umbrales, tiempos, tamaños) son requisitos, no ejemplos, salvo que digan "por
  ejemplo".

## 3. Ciclo de trabajo del agente (cada etapa)

1. **Leer** `AGENTS.md`, este documento, la etapa en `12_etapas_y_prompts.md` y lo que indique "Leer antes".
2. **Comprobar el punto de partida**: `git status` limpio, rama `main`, `scripts/verificar.ps1` (o, antes de
   E0, las pruebas actuales) en verde. Si no está en verde, **parar e informar**; no arreglar cosas ajenas a
   la etapa sin permiso.
3. **Crear la rama** `v3/eNN-nombre-corto` (por ejemplo `v3/e04-fuentes`). Nunca trabajar sobre `main`.
4. **Escribir el plan de la etapa** en `instrucciones/planes/AAAA-MM-DD-v3-eNN-nombre.md`: lista de tareas
   chicas (2 a 15 minutos cada una), archivos que toca, pruebas que va a escribir.
5. **Pruebas primero**: para cada tarea, escribir la prueba, verla fallar, implementar lo mínimo, verla pasar.
6. **Commits chicos** y descriptivos, en español, en presente: "Agrega caché con metadatos a las fuentes".
   Nada de commits con "WIP" ni con archivos generados que no corresponden.
7. **Verificar** con `scripts/verificar.ps1` completo (no solo las pruebas de la etapa) y con las
   verificaciones manuales que pida la etapa (capturas, navegador, ventana real).
8. **Documentar**: actualizar `ESTADO.md` y el documento de arquitectura que corresponda si algo cambió.
9. **Escribir el informe de la etapa** (plantilla en §6) dentro del mismo archivo del plan.
10. **Parar** y esperar la revisión humana. **No unir la rama a `main`**: lo hace la persona.

## 4. Reglas que nunca se rompen

Resumen; el detalle está en `01_vision_y_principios.md` §4 y en `09_seguridad.md`.

1. El código calcula y pone los límites. La IA solo explica y propone dentro de bandas que el código valida.
2. Todo número mostrado tiene procedencia (fuente, fecha del dato, momento de obtención). Si falta: `s/d`.
   Nunca un valor inventado, estimado "a ojo" o puesto de ejemplo en la interfaz real.
3. Una regla de inversión solo se usa si aprueba la prueba histórica. Prohibido ajustar parámetros para que
   apruebe.
4. Nunca se borran ni se pisan corridas, planes, órdenes ni registros de auditoría.
5. Ninguna orden a un broker sin confirmación explícita, una por una, de la persona. Primero en el entorno
   de prueba del broker.
6. Ninguna llamada paga a una API de IA ni llamada real a un broker durante el desarrollo sin permiso escrito
   de la persona en el chat. Las pruebas usan clientes simulados.
7. Claves y secretos: solo en el Administrador de credenciales de Windows. Nunca en el repositorio, en el
   registro (log), en informes, en el navegador después de enviarlas, ni en pedidos a la IA.
8. `software/datos/`, `software/informes/` y `%APPDATA%\Inversor\` son datos de la persona: no se suben a git,
   no se leen para "probar", no se copian a fixtures. Las pruebas usan datos sintéticos y carpetas temporales.
   El agente no instala sobre la instalación real ni publica en `publicaciones/`: eso lo hace la persona.
9. Nunca desactivar la verificación TLS. Nunca mandar datos personales a servicios externos.
10. Toda dependencia nueva que no esté en la lista cerrada de `03_backend.md` §2 o `07_frontend.md` §2 exige
    una decisión escrita (ADR) y aprobación humana antes de instalarla.

## 5. Cuándo parar y preguntar

El agente DEBE parar y preguntar (sin improvisar) cuando:

- Este protocolo es ambiguo, se contradice o contradice al código probado.
- Una prueba de caracterización (golden master, ver `11_calidad_y_pruebas.md` §4) cambia y la etapa no
  autoriza ese cambio.
- Hace falta una dependencia fuera de la lista cerrada, una clave, una cuenta o un servicio pago.
- Una fuente externa cambió de formato y no hay forma de saber el significado correcto de un campo.
- Algo requiere borrar datos, reescribir la historia de git o tocar `software/datos/` o `%APPDATA%\Inversor\`.
- Falta un dato que no se puede inventar (una comisión, un límite o un precio de un proveedor de IA) y no hay
  fuente oficial legible: queda `null` y va a "Preguntas para la persona".
- La etapa tarda mucho más de lo previsto porque el diseño no encaja con la realidad del código.

Preguntar significa: escribir en el informe qué se encontró, qué opciones hay, cuál recomienda y por qué, y
detenerse.

## 6. Definición de "terminado" y plantilla del informe

Una etapa está terminada solo si:

- [ ] Todos los criterios de aceptación de la etapa se cumplen y hay evidencia de cada uno.
- [ ] `scripts/verificar.ps1` termina en verde (salida pegada en el informe, resumida), invocado con
      `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1`.
- [ ] El comando de la etapa en `16_auditoria_y_contratos.md` §5 termina en 0 (salida resumida en el informe).
- [ ] Las pruebas de caracterización no cambiaron, o cambiaron solo donde la etapa lo autoriza y el informe
      lista cada diferencia con su explicación.
- [ ] No quedan `TODO`, `print` de depuración, código comentado ni archivos temporales.
- [ ] `ESTADO.md` y la documentación tocada están al día.
- [ ] La revisión de seguridad de `09_seguridad.md` §12 se hizo y se anotó.
- [ ] El informe de la etapa está completo.

Plantilla del informe (al final del archivo del plan de la etapa):

```markdown
## Informe de la etapa EN

**Rama:** v3/eNN-... · **Commits:** N · **Pruebas:** antes X, ahora Y (todas pasan)

### Qué se hizo
- ...

### Evidencia por criterio de aceptación
| Criterio | Evidencia (comando, salida resumida, captura) |
|---|---|

### Diferencias en pruebas de caracterización
Ninguna / lista con motivo.

### Decisiones tomadas y apartamientos del protocolo
- ...

### Revisión de seguridad (09 §12)
- ...

### Lo que no se pudo verificar
- ...

### Preguntas para la persona
- ...
```

## 7. Cómo usar este protocolo (para la persona)

0. **Una sola vez, antes de E0:** instalar `uv` y abrir una terminal nueva (`16` D-01):

   ```powershell
   winget install --id astral-sh.uv -e
   ```

1. Abrir `D:\trading` en Antigravity o en Gemini CLI, con el modelo más capaz disponible y razonamiento alto.
2. Pegar el **prompt de la etapa** que corresponda (están en `12_etapas_y_prompts.md`, empezando por E0).
3. Cuando Gemini termine, leer el informe de la etapa y probar lo que pide la sección "Revisión humana".
4. Si está bien, unir la rama:

   ```powershell
   git merge --ff-only v3/eNN-nombre
   ```

5. **Desde E7b**, publicar la versión nueva para que la app instalada se actualice sola (pide el SDK de .NET,
   que se instala una vez antes de E7b; ver `10_escritorio.md` §6 y §7.6):

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\publicar.ps1
   ```

6. Seguir con la etapa siguiente. No saltear etapas: cada una se apoya en la anterior.
7. Si algo no convence, se puede pedir una revisión independiente (a Claude u otro modelo) pasándole la rama,
   el informe y este protocolo.

## 8. De dónde sale cada cambio (trazabilidad)

Hallazgos de la revisión del 08/12/2026 y pendientes conocidos, con la etapa que los resuelve:

| Hallazgo / pendiente | Etapa |
|---|---|
| Claude exige clave y ya no usa la sesión de `ant`; `ANTHROPIC_AUTH_TOKEN` se manda como API key | E0 |
| La proyección a 10 años usa el aporte del perfil y no el del mes | E0 |
| `ESTADO.md` dice que las claves están en una rama, pero están en `main` | E0 |
| Reglas del proyecto repartidas (CLAUDE.md) y sin archivo para Gemini | E0 |
| Sin pruebas de caracterización antes de reestructurar | E1 |
| Módulos grandes, capas mezcladas, SQL y HTTP junto al cálculo | E2 |
| Perfil sin validar `bonos`, `pesos`, `backtest`, `proyecciones` | E3 |
| Pesos y dólares mezclables por error (sin tipos de moneda) | E3 |
| Yahoo baja toda la historia en cada corrida | E4 |
| La copia de respaldo de una fuente no dice de qué fecha es | E4 |
| Rezago de publicación de datos (inflación, REM) no modelado en las pruebas históricas | E4, E5 |
| Rango probable mal calibrado (cubre ~50% en vez de 80%) | E5 |
| Simulación en Python puro (lenta) | E5 |
| Servidor con cadena de `if`, sin contrato tipado | E6 |
| Progreso por sondeo; corrida perdida si se cierra el programa | E6 |
| Bóveda con preguntas de seguridad, PIN de 4 caracteres, sin límite de intentos | E8a |
| IA con HTTP propio; sin tope de gasto mensual | E8a |
| `app.js` de 860 líneas con HTML armado a mano | E9, E10 |
| Motor de planes duplicado en JavaScript (`motor.js`) | E10 |
| Pantalla de carga del informe (etapa 11 del plan v2) | E10 |
| Edición del perfil a mano en un JSON | E10 |
| Ventana de Edge que se agrupa como Edge en la barra de tareas; latidos para saber si sigue abierta | E7a |
| Tenencias reales sin cargar | E12 |
| Órdenes por PPI | E13 |

Pedidos de la persona del 08/12/2026, sumados después de la revisión:

| Pedido | Etapa |
|---|---|
| Que no parezca un servidor que se abre por terminal; instalador propio y actualizaciones automáticas, como un programa de primera línea | E7a, E7b |
| Un lugar en el menú para leer el informe completo con IA y saber cómo se recalcula | E6, E8b, E10 |
| El análisis con IA tarda mucho y no se sabe si está colgado; más rapidez sin bajar la calidad | E6, E8b |
| Una consola dentro de Inversor para ver qué está haciendo la parte determinista | E6, E10 |
| Elegir los brokers con los que opera (los seis principales) y que los cálculos incluyan sus comisiones para ver la rentabilidad neta | E5b, E10 |
| Pasarela de IA con varios proveedores (Gemini, Claude, OpenAI, OpenRouter, local), niveles gratuito y pago, límites, reintentos, respaldo, caché y telemetría | E8a |
| Nuevo aspecto visual en todas las pantallas nuevas | E9, E10, E11 |

Hallazgos de la auditoría previa del 08/12/2026 (`16_auditoria_y_contratos.md`), con la etapa que los resuelve:

| Hallazgo | Etapa |
|---|---|
| `uv` no está instalado; el entorno trae `httpx2` y no `httpx`; riesgo de compatibilidad con Python 3.14 (D-01 a D-03) | E0 |
| El golden no tenía ninguna corrida con IA (D-31) | E1 |
| El servidor actual entrega el token de sesión y las preguntas de recuperación sin cookie (S-01 a S-03) | E6 |
| Disparadores de historia incompatibles con `guardar_corrida` y con `aprobar` (D-07, D-08) | E6 |
| Tablas del análisis de IA creadas recién en E8b pero usadas desde E6 (D-06) | E6 |
| Doble refactor de los casos de uso de IA entre E6 y E8a (D-21) | E6 |
| Cookie compartida entre puertos (D-36, S-16) | E6 |
| Contratos sin cerrar: errores, trabajos, eventos, informe, secciones, variante, pasarela, sesión, PIN, actualización, costos, órdenes (§2) | E6 a E13 |
| La migración de la bóveda reescribía `ia.bin` y no distinguía "PIN incorrecto" de "DPAPI roto" (S-04, S-05) | E8a |
| Contador de intentos del PIN en una tabla expuesta y efectos de "Olvidé mi PIN" sin definir (S-06, S-07) | E8a |
| Backend de `keyring` sin fijar en el ejecutable (D-38) | E7b, E8a |
| Proveedor pago sin precio que saltaba el tope de gasto (D-25) | E8a |
| Órdenes: estados, duplicados, reinicio a mitad de envío, previsualización vencida (S-18 a S-24) | E13 |
