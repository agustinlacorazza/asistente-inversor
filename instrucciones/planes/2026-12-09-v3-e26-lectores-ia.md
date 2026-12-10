# Plan · E26 · Lector y cifras citadas (Observatorio económico)

Rama: `v3/e26-lectores-ia` (desde `main` en `7aa4b25`).
Protocolo: `instrucciones/15_observatorio_economico/` (`03` §1–§5, §8, §11; `05` T37, T41, S-36, §5.3; `06` §1, §2.4, §3 `hechos`; `07` E26).

## Decisiones aplicadas
- `Cita.doc` admite `^D[0-9a-fA-F]{1,12}$` para validar tanto los IDs numéricos (`D1234`) como los tags canónicos (`D{huella_url[:10]}`) congelados en E25 sin alterar `09_observatorio.json`.
- Ruta `lector_noticias` en `codigo/config/ia.json` utiliza `"modelo": "principal"` en `local`, `claude` y `gemini` para cumplir con la validación estricta de `ConfigIA` mientras `modelo_economico` sea `null`.
- Migración **14** crea la tabla `hechos` (`STRICT` + `_triggers_inmutable` + índice `hechos_por_bloque`).
- Ninguna llamada real a proveedores de IA: todo validado con cliente simulado y `inversor evaluar-ia --simulada`.

## Tareas (TDD primero)

| # | Tarea | Entregables principales | Pruebas |
|---|---|---|---|
| 1 | `TipoTarea.LECTOR_NOTICIAS`, ruta `lector_noticias`, modelos Pydantic y esquema `entregar_hechos` | `nucleo/tipos_ia.py`, `codigo/config/ia.json`, `dominio/observatorio/modelos.py`, `aplicacion/ia.py` | `test_lector_modelos_noticias.py` |
| 2 | Verificación textual de citas, cifras citadas y extensión de `completar()` para `[[...]]` | `dominio/observatorio/citas.py`, `aplicacion/ia.py` | `test_citas_y_cifras_noticias.py` |
| 3 | Migración `14` (`hechos`) y consultas de reutilización por `huella_bloque` | `adaptadores/base/migraciones.py`, `observatorio_repo.py` | `test_migracion_hechos_observatorio.py` |
| 4 | Caso de uso lector (`observatorio_ia.py`), reparación 1 vez, reuso sin re-llamada y `evaluar-ia --simulada` | `aplicacion/observatorio_ia.py`, `aplicacion/evaluacion_ia.py`, `__main__.py`, `openapi.json`, `esquema.d.ts` | `test_lector_aplicacion_noticias.py` |
| 5 | Cierre E26, comando de etapa + `scripts\verificar.ps1` (golden intacto) y merge a `main` | docs (`ESTADO.md`, `avance_v3.md`, informe E26) | `pytest -k "lector or citas or cifras_citadas or completar"`, `evaluar-ia --simulada`, `verificar.ps1` |

## Informe de la etapa E26

**Estado:** Completada y lista para unir a `main` (`git merge --ff-only`).

### Qué se construyó
- **Tipos, configuración y esquemas IA:** `TipoTarea.LECTOR_NOTICIAS` en `nucleo/tipos_ia.py`, ruta `lector_noticias` en `codigo/config/ia.json`, modelos estrictos en `dominio/observatorio/modelos.py` (`Cita`, `HechoCrudo`, `HechosEje`, `HechoValidado`, `Tesis`, `RevisionTesis`, `esquema_strict_de_modelo`), esquema `entregar_hechos` y soporte `object`/`integer`/`anyOf` en `_validar()` de `aplicacion/ia.py`, más `codigo/openapi.json` e `interfaz/src/api/esquema.d.ts` actualizados.
- **Verificación textual y cifras citadas (`dominio/observatorio/citas.py`, `aplicacion/ia.py`):**
  - `verificar_hechos_eje()`: valida pertenencia del documento al eje, subcadena exacta normalizada (`normalizar_para_cita`), presencia literal de cifras compuestas y enteros `>= 2` dígitos en alguna cita válida (`cifra_sin_cita`), degradación de `dato_oficial` de medios a `analisis_de_terceros` y degradación de `confianza` a `baja` ante rumor o fuente única no oficial.
  - `completar()` / `completar_con_notas()`: resuelve `[[id]]`, elimina frases con referencia desconocida o cifra suelta y mantiene intacto el comportamiento previo cuando `hechos_validos is None`.
- **Persistencia (`Migración 14`) y lector (`aplicacion/observatorio_ia.py`):**
  - Tabla `hechos` `STRICT` + `_triggers_inmutable` + índice `hechos_por_bloque`, `guardar_lote_hechos`, `buscar_hechos_reutilizables` y `listar_hechos_analisis` en `observatorio_repo.py`.
  - `leer_dossier_con_lectores()` con constante versionada `SISTEMA_LECTOR`, reutilización sin re-llamada por `(huella_bloque, huella_textos, modelo)`, reparación única con `reparar_salida`, omisión tolerante por eje con aviso `OLLAMA_CONTEXT_LENGTH` cuando corresponde y evaluación simulada integrada en `inversor evaluar-ia --simulada`.

### Pendientes humanos de E26
- Con clave real o Ollama activo (fuera de pruebas), correr una lectura en vivo cuando esté conectado en E27/E30 para inspeccionar hechos extraídos y citas reales sobre noticias descargadas.

### Nota de capturas visuales
- Se actualizaron únicamente las 4 capturas de `sistema-ia-*.png` (+41 px de alto en la lista "Rutas de respaldo por tarea" al sumar `lector_noticias` en `codigo/config/ia.json`); el resto de capturas visuales quedó intacto.
