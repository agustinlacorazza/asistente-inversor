# E27 · Pensador, crítico y grafo integrado

Rama `v3/e27-pensador-critico-grafo` desde `main` (`b924ba2`). Especificación: `15/03` §6,§7,§9,§10,§12;
`15/04` §1-§4; `15/05` T37,T47,S-37,S-40,§5.3-§5.4,§6; `15/06` §1,§2.4,§3 tesis.

## Qué hace

Agrega el pensador económico (tesis mensual con diagnóstico por eje, tres escenarios y señales propuestas) y el
crítico (una corrección máxima), integrados al grafo de `analisis_ia.ejecutar()`. Sin Observatorio activo o sin
hechos válidos, el grafo corre igual que hoy y la sección nueva `vision` queda `no_disponible` (regla de `04`
§2.4). El golden del grupo 8 (sin documentos) solo puede ganar esa sección y cambiar huellas derivadas (`05` §6).

## Decisión de diseño (a registrar en `decisiones_autonomas.md`)

"Material del Observatorio" para decidir si corre el pensador = al menos un hecho válido tras los lectores
(no alcanza con que el tablero tenga series). Así el golden 8 (sin documentos → 0 hechos) nunca llama a
`entregar_tesis`/`revisar_tesis`, y `ClienteIASimulado` (que no las conoce) no se rompe.

## Pasos

1. `nucleo/tipos_ia.py`: agregar `TipoTarea.PENSADOR`, `TipoTarea.CRITICO_TESIS`, `SeccionIA.VISION`.
2. `ia.json`: rutas `pensador` y `critico_tesis`, ambas `{"proveedor": "claude", "modelo": "principal"}` (no
   `"economico"`, que es `null`).
3. `aplicacion/ia.py`: `HERRAMIENTAS["entregar_tesis"]` / `["revisar_tesis"]` vía `esquema_strict_de_modelo`;
   entradas en `PLAZOS_TAREA_S`/`ESPERADOS_TAREA_S`/`MAX_TOKENS_SALIDA_TAREA` (`03` §8: pensador 240s/4000 tok,
   crítico 120s/1500 tok); `_TAREA_POR_ROL`/`_SECCION_POR_ROL` (`pensador`→VISION, `critico_tesis`→VISION);
   `completar_con_notas` ya soporta `[[codigo]]`, no toca; quitar el filtro que excluye `entregar_hechos` de
   `calcular_huellas_analisis()` y sumar `huella_dossier`/`huella_tesis_anterior` a `foto_pura`, rutas nuevas +
   `observatorio.json` a `cfg_pura`.
4. `dominio/observatorio/tesis.py` (nuevo): controles automáticos de `03` §10 — valida contra Pydantic,
   `completar_con_notas` sobre textos, descarta `a_favor`/`en_contra` sin referencia, valida 3 escenarios con
   nombres distintos y `base=mas_probable`, valida `implicancias[].clase` (una por clase), valida
   `senales[].serie` contra claves del tablero (si no existe, descarta con motivo `serie_no_evaluable`), valida
   ids de eje sin repetir. Si quedan <3 ejes o 0 señales tras limpiar, estado `parcial` con motivo.
5. `aplicacion/observatorio_ia.py`: agregar `SISTEMA_PENSADOR`/`SISTEMA_CRITICO` versionados, `huella_textos_*`,
   y `pensar_dossier()` + `criticar_tesis()` siguiendo el patrón de `_llamar_o_reparar_lector`/
   `leer_dossier_con_lectores` (una reparación, un aviso de corte de contexto Ollama, sin IA real en pruebas).
6. `adaptadores/base/migraciones.py`: migración 15 — `CREATE TABLE tesis` (STRICT + triggers inmutables,
   patrón de `hechos`/`dossiers`) y reconstrucción de `secciones_ia` (patrón `trabajos_m12` de la migración 12)
   para ampliar `seccion` con `'vision'` y `estado` con `'parcial'`.
7. `adaptadores/base/observatorio_repo.py`: `guardar_tesis()`, `leer_ultima_tesis(corrida_id)` (última tesis
   guardada de una corrida **anterior**, para memoria entre meses).
8. `adaptadores/base/analisis_repo.py`: `SECCIONES_FIJAS` 7→8 (agregar `"vision"`), `secciones_total` 7→8 (dos
   lugares); `api/esquemas/informes.py` `Literal[7]`→`Literal[8]` (dos lugares).
9. `aplicacion/analisis_ia.py`: nuevo orden de `ejecutar()` (`04` §2): t0 lectores (si `repo_obs`/`base`/
   `dossier` disponibles) + `explicar_planes` + analistas ya en paralelo; t1 pensador en paralelo con analistas
   si hay hechos válidos; t2 crítico + 1 corrección + controles → sección `vision`; t3 estratega (con evidencia
   y coherencia **solo si hay tesis guardada**, `04` §2.2) → código acota → revisor (+ escenario adverso si hay
   tesis) → 1 corrección; t4 redactores + verificador (sin cambios de forma en esta etapa: `argentina`/`mundo`
   ganan contexto de la tesis solo si existe, sin romper el material de hoy).
10. Tests primero (`codigo/tests/`): modelos Tesis/RevisionTesis (válidos e inválidos), controles de
    `dominio/observatorio/tesis.py`, `pensar_dossier`/`criticar_tesis` con cliente simulado (tesis válida,
    cifra suelta, marca inexistente, referencia inexistente, 2/4 escenarios, base no `mas_probable`, señal de
    serie inexistente, implicancia de clase inexistente, sin `cambios_vs_anterior` con tesis anterior),
    migración 15 (datos preservados, CHECK ampliado), grafo integrado (con y sin Observatorio, estratega con
    evidencia/coherencia, revisor con escenario adverso), inyección de punta a punta (`05` §5.3), prueba
    "sin documentos → grafo idéntico a hoy, `vision=no_disponible`, golden 8 sin otras diferencias".
11. `uv run pytest codigo/tests -k "pensador or critico or tesis or analisis_ia or migracion"`.
12. `uv run pytest -m golden` (solo grupo 8 puede diferir: `vision` nueva + huellas derivadas; adjuntar diff en
    el informe de la etapa). `scripts\verificar.ps1` completo.
13. Informe de cierre de etapa, actualizar `avance_v3.md`, `ESTADO.md`, `decisiones_autonomas.md`. Commit.
    `git merge --ff-only` a `main`.
