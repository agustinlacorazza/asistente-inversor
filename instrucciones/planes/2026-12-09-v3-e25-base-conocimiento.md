# Plan · E25 · Base de conocimiento y dossier (Observatorio económico)

Rama: `v3/e25-base-conocimiento` (desde `main` en `96c6ea3`).
Protocolo: `instrucciones/15_observatorio_economico/` (`02` completo, `01` §9–§10, `05` §5.2 y §6, `06` §2.5 y §3 `dossiers`, `07` E25).

## Decisiones aplicadas
- Migración **13** (`dossiers` + `_triggers_inmutable`, continuando tras `12` de E24 sin tocar el hueco reservado `11`).
- `codigo/config/agenda.json`: inicia con `"eventos": []` validado contra `agenda.schema.json` (sin inventar fechas futuras sin fuente verificada), combinando en tiempo de ejecución los vencimientos verificados de `codigo/config/bonos.json`.
- Permutación-invariante en `historias.py`: componentes conexos sobre pares con eje en común, diferencia de tiempo `<= ventana_horas` (72 h) y Jaccard de palabras significativas `>= jaccard_minimo` (0.5), ordenados luego por clave canónica determinista.
- Medios (`oficial: false`) sin eje superando `umbral_eje` se descartan antes de guardar (`15/02` §8) contabilizando el descarte en salud.
- Aislamiento del golden previo: `corrida_mensual`/`correr_mensual` guarda el dossier en tabla `dossiers` sin alterar las claves del informe ni las salidas congeladas de los grupos `01..08`; se crea el grupo `observatorio` (`09_observatorio.json`) con feeds `"ejemplo inventado"`.

## Tareas (TDD primero)

| # | Tarea | Entregables principales | Pruebas |
|---|---|---|---|
| 1 | `agenda.json`, `EventoAgenda`/`CatalogoAgenda`, esquema, función pura `agenda()` | `modelos_observatorio.py`, `carga.py`, `agenda.json`, `esquemas/agenda.schema.json`, `dominio/observatorio/agenda.py`, validación series vs `tablero.py` | `test_agenda_noticias.py` |
| 2 | Clasificación completa (`sin_eje` medios, series verificadas) e `historias.py` (clustering 72h, Jaccard, relevancia) | `dominio/observatorio/clasificacion.py`, `historias.py` | `test_historias_noticias.py` (incl. Hypothesis permutaciones) |
| 3 | `intensidad.py` (`alta`/`normal`/`baja`/`sin_referencia`, sin mirar futuro) | `dominio/observatorio/intensidad.py` | `test_intensidad_noticias.py` (incl. Hypothesis bordes/anti-lookahead) |
| 4 | `dossier.py` (armado 17 ejes, bloques `<documento>`, neutralización S-35, presupuesto greedy, huella SHA-256) | `dominio/observatorio/dossier.py` | `test_dossier_noticias.py` (incl. Hypothesis presupuesto y delimitación `</documento>`) |
| 5 | Migración `13` (`dossiers`) y consultas SQLite en `observatorio_repo.py` (`documentos`, `documentos_de_instrumento`, `dossier`) | `adaptadores/base/migraciones.py`, `observatorio_repo.py` | `test_migracion_dossier_observatorio.py` |
| 6 | Caso de uso `preparar_dossier`, descarte de medios `sin_eje` en `ingestar`, gancho con `espera_ingesta_s` en corrida mensual, CLI `inversor noticias dossier` | `aplicacion/observatorio.py`, `corrida_mensual.py`, `api/dependencias.py`, `__main__.py` | `test_dossier_aplicacion_noticias.py`, `test_cli_noticias.py` |
| 7 | Grupo Golden `observatorio` (`09_observatorio.json`), cierre de docs (`ESTADO.md`, `avance_v3.md`, informe E25) y verificación completa | `tests/golden/test_golden.py` (`test_09_observatorio`), `instantaneas/09_observatorio.json` | Comando E25 (`--hypothesis-profile=completo` + 2x `pytest -m golden`) + `scripts\verificar.ps1` |

## Informe de la etapa E25

**Estado:** Completada y lista para unir a `main` (`git merge --ff-only`).

### Qué se construyó
- **Agenda y esquemas (`agenda.json`, `agenda.py`):** `EventoAgenda` y `CatalogoAgenda` en `config/modelos_observatorio.py`, `cargar_agenda()` y `agenda.schema.json` en `config/carga.py` verificando las series de `ejes_economicos.json` contra `dominio/mercado/tablero.py`, y función pura `construir_agenda()` (`dominio/observatorio/agenda.py`) combinando eventos oficiales configurados y pagos próximos derivados de `bonos.json`.
- **Base de conocimiento determinista (`dominio/observatorio/`):**
  - `clasificacion.py`: marca `sin_eje` para medios privados sin coincidencia con ejes.
  - `historias.py`: componentes conexos por `(eje, 72 h, Jaccard >= 0.5)` completamente invariantes a permutaciones del orden de entrada, más puntaje determinista de relevancia (`oficial`, fuentes únicas, instrumentos, eje fuerte, recencia).
  - `intensidad.py`: `baja` / `normal` / `alta` / `sin_referencia` (`semanas_minimas: 4`, `semanas_base: 12`) con filtro estricto anti-lookahead (`publicado <= hasta` y `obtenido <= hasta`).
  - `dossier.py`: armado de 17 ejes en perfiles `normal` (`1800` tok) y `compacto` (`1000` tok) con recorte progresivo sin partir bloques `<documento>`, neutralización ampliada en `texto.py` (`<documento`, `</documento`, `<sistema`, `</sistema`, `{{`, `}}`) y huella SHA-256 canónica (`D{huella_url[:10]}`).
- **Persistencia (`Migración 13`) y aplicación:** tabla `dossiers` `STRICT` + `_triggers_inmutable` en `migraciones.py`, consultas `buscar_documentos`, `documentos_de_instrumento`, `guardar_dossier`, `leer_dossier`, `leer_dossier_por_huella` en `observatorio_repo.py`; descarte de medios `sin_eje` en `ingestar()`, caso de uso `preparar_dossier()`, gancho no bloqueante con `espera_ingesta_s` en `corrida_mensual.py` / `dependencias.py` y CLI `inversor noticias dossier [--corrida N] [--perfil normal|compacto] [--json]`.
- **Golden `observatorio`:** nuevo `test_09_observatorio` en `tests/golden/test_golden.py` e instantánea congelada `09_observatorio.json` comprobando invarianza de huella ante orden inverso de inserción; instantáneas `01..08` sin cambios.

### Pendientes humanos de E25
- Revisar `inversor noticias dossier --corrida N` luego de correr una actualización real de noticias y juzgar si las historias priorizadas reflejan lo importante del mes.
- Si querés ver reuniones próximas del FOMC/BCRA/INDEC en Agenda además de los vencimientos automáticos de bonos, cargar los eventos en `codigo/config/agenda.json` con su URL oficial verificada.
