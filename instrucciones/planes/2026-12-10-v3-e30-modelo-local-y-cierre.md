# Plan · E30 · Modelo local, rendimiento y cierre (Observatorio económico)

Rama: `v3/e30-modelo-local-y-cierre` (desde `main` en `154a5f5`, cierre de E29).
Protocolo: `instrucciones/15_observatorio_economico/` (`03` §8 y §11; `04` §9; `07` E30).

## Decisiones aplicadas

Registradas en `instrucciones/planes/decisiones_autonomas.md` bajo «E30 · Modelo local, rendimiento y cierre»:

- El aviso fijo de Ollama (`AVISO_CONTEXTO_OLLAMA`) se replicó palabra por palabra en
  `EstadoProveedorIA.tsx`, visible solo con el proveedor local activo.
- El caso "contexto cortado" se probó con un cliente simulado dedicado, no con Ollama real (prohibido
  instalarlo en modo autónomo).
- Los 6 casos de evaluación del Observatorio (`04` §9) se implementaron a nivel lector
  (`leer_dossier_con_lectores`), con un único pensador combinado al final para los controles de forma
  de la tesis ("3 escenarios", "señales evaluables", "eje ignorado").
- Límite reconocido: un cliente simulado no puede probar que un modelo real resiste una inyección; el
  caso `inyeccion` solo confirma que el pipeline no se rompe con texto adversarial.

## Tareas (TDD primero)

| # | Tarea | Entregables principales | Pruebas |
|---|---|---|---|
| 1 | Aviso de Ollama en la pantalla de IA | `EstadoProveedorIA.tsx` (constante + `<Alerta>`) | `dominio.test.tsx` (caso nuevo, 6/6) |
| 2 | Modelo local en perfil compacto (16k) y corte de contexto | `test_modelo_local_observatorio.py` | 2 casos (perfil compacto completa; corte agrega el aviso) |
| 3 | 6 casos de evaluación del Observatorio | `aplicacion/evaluacion_observatorio.py`, `tests/evaluacion_ia/observatorio/` | `test_evaluacion_observatorio.py` (3 casos) + CLI |
| 4 | Medición de tiempos con IA simulada | Script de medición (este informe) | — |
| 5 | Documentación para la persona | `07_manual_de_uso.md` §7, `ESTADO.md` | — |
| 6 | Cierre de la ampliación completa | `informe_final_observatorio.md` | `scripts\verificar.ps1` + `evaluar-ia --simulada` |

## Informe de la etapa E30

**Estado:** Completada y unida a `main` (`git merge --ff-only`).

### Qué se construyó

**Modelo local**
- `interfaz/src/dominio/EstadoProveedorIA.tsx`: constante `AVISO_CONTEXTO_OLLAMA` (mismo texto que el
  backend) mostrada en `Sistema → IA → Local` solo cuando el proveedor local está activo.
- `codigo/tests/observatorio/test_modelo_local_observatorio.py`: confirma que `pensar_sobre_dossier`
  completa en perfil compacto (`max_tokens_entrada=9000`) con un cliente simulado `local` sin agregar
  el aviso de contexto cortado, y que un cliente simulado que siempre corta la salida sí agrega ese
  aviso.

**Evaluación del Observatorio**
- `codigo/inversor/aplicacion/evaluacion_observatorio.py`: 6 casos fijos (inyección, cifras, rumor,
  contradictorio entre fuentes, vacío, largo) que ejercitan `leer_dossier_con_lectores` con dossiers
  sintéticos reales (vía `armar_dossier`), más un pensador combinado sobre los hechos válidos de los 5
  casos no vacíos para controlar la forma de la tesis.
- `codigo/tests/evaluacion_ia/observatorio/casos.py`: accesor fino, mismo patrón que
  `tests/evaluacion_ia/casos.py`.
- `inversor evaluar-ia --simulada` ahora corre también estos 6 casos y suma su resultado al código de
  salida.

**Medición de tiempos con IA simulada**
Corriendo los 6 lectores + el pensador combinado con clientes simulados (sin red, sin SDK real):

| Paso | Tiempo medido (simulado) | Presupuesto real (`03` §8) |
|---|---|---|
| `lector_noticias` × 6 casos | 0,0 a 16,3 ms cada uno | ≤ 90 s (perfil compacto) |
| `pensador` combinado | 0,4 ms | ≤ 240 s (perfil compacto) |

El tiempo propio del pipeline (armar dossier, verificar citas, validar con Pydantic) es despreciable
frente a cualquiera de los dos presupuestos: toda la latencia real que importa es la del proveedor de
IA, que un cliente simulado no puede medir. Queda como pendiente humano medir la latencia real con
Ollama (ver más abajo).

**Documentación**
- `instrucciones/07_manual_de_uso.md`: sección nueva "7. Observatorio económico" — qué es cada pestaña,
  qué significa el tablero de aciertos, cómo activar el modelo local para el lector (con el recordatorio
  de `OLLAMA_CONTEXT_LENGTH`).
- `ESTADO.md`: sección de cierre de E30 y punto de retomada actualizado (ampliación completa).
- `instrucciones/planes/informe_final_observatorio.md`: cierre de toda la ampliación E24-E30.

### Verificación

`scripts\verificar.ps1` completo, `12/12 OK` (420,67s): `uv sync`, `ruff`, `mypy`, `lint-imports` (6/6),
`627 passed, 1 skipped` pytest (198,59s, sin cambios de golden), `pip-audit`, OpenAPI verificado,
verificación de interfaz (`tsc` + `eslint` + `prettier` + Vitest `27/27`), build, Playwright `9/9`,
`npm audit` (0 vulnerabilidades), paleta validada.

`uv run inversor evaluar-ia --simulada`: `10/10` casos del informe mensual + `6/6` casos del
Observatorio (inyección, cifras, rumor, contradictorio, vacío, largo) + tesis combinada, `adoptar=SI`
en ambos bloques, código de salida `0`.

### Pendientes humanos (no se pueden completar en modo autónomo)

- Instalar Ollama, bajar un modelo de 12-20B, configurar `OLLAMA_CONTEXT_LENGTH=16384` y correr una vez
  con el lector en local y otra con todo en local; comparar calidad y tiempos reales contra el proveedor
  principal.
- Medir la latencia real de `lector_noticias`/`pensador`/`critico_tesis` contra los presupuestos de
  `03` §8 con una llamada real (pagada, con permiso y costo a la vista) — un cliente simulado no puede
  medir esto.
- Revisar con un modelo real si el caso `inyeccion` se comporta igual que con el cliente simulado (que
  un modelo real ignore una instrucción inyectada en un documento es un comportamiento del modelo, no
  algo que un cliente simulado pueda demostrar).
- Las 9 integraciones de `04 §6.3` en pantallas existentes, pendientes desde E29.
