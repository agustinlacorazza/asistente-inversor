# Plan · E24 · Fuentes e ingesta de noticias (ampliación «Observatorio económico»)

Rama: `v3/e24-fuentes-noticias` (desde `main` en `741ed32`, versión 3.0.8).
Protocolo: `instrucciones/15_observatorio_economico/` (`00`, `01`, `02` §2, `05` §1–§2 y §5.1, `06` §0, §2.1, §3 M-O1, §4, §6, `07` E24) sobre
`instrucciones/13_estado_del_arte/` (`04`, `09` §9, `16`).
Autorización de la persona (chat del 09/12/2026): ejecutar E24 y unir a `main` con `git merge --ff-only`.

## Alcance

Bajar, sanear, deduplicar y guardar noticias y comunicados por RSS/Atom, **sin IA**, como trabajo `ingesta_noticias` y por
línea de comandos (`inversor noticias actualizar|estado`). Nada de dossier, historias ni agenda (E25).

## Lectura del código actual (divergencias spec ↔ código, anotadas para el informe)

1. `trabajos.tipo` tiene un `CHECK` cerrado de 4 valores: guardar un trabajo `ingesta_noticias` exige reconstruir esa tabla
   dentro de la migración (SQLite no altera `CHECK`). `TipoTrabajo` de la API es un enum cerrado: se le agrega el valor.
2. `ClienteHttp` solo sabe JSON (`solicitar_json`), sigue redirecciones solo y conserva cookies: se agrega `solicitar_bytes`
   con control manual de redirecciones por host, tope de tamaño en streaming, validador previo al guardado en caché y
   política de cookies que no guarda nada (S-33, S-34, S-42).
3. La capa `aplicacion` no puede importar `adaptadores` (import-linter): el caso de uso recibe el descargador inyectado y
   `api/dependencias.py` lo arma. `dominio` y `nucleo` no pueden importar `urllib`: la URL canónica vive en el adaptador.
4. Eventos: `TipoEvento` es cerrado (sin `fuente_lista`): el avance por fuente va como `detalle` con `metricas`.
5. Las migraciones llegan a la 10 y la 11 está reservada: la de esta etapa es la **12**. Pruebas viejas que cortaban con
   `MIGRACIONES[:-1]` se adaptan a seleccionar por número (misma intención).

## Decisiones (conservadoras, ver `decisiones_autonomas.md`)

DO-01 texto completo solo de oficiales con `texto_completo`; DO-03 sin ingesta automática al abrir; DO-05 36 meses;
DO-06 XML estándar endurecido; DO-07 solo fuentes oficiales o medios con términos que no prohíben el uso personal y URL
verificada; DO-02/DO-04/DO-08 no se tocan en esta etapa (se anotan igual).

## Tareas (pruebas primero; commit chico por tarea)

| # | Tarea | Archivos | Pruebas |
|---|---|---|---|
| 1 | Modelos de configuración y archivos `fuentes_noticias.json` (URLs en `null`), `ejes_economicos.json`, `observatorio.json` + esquemas | `config/modelos_observatorio.py`, `config/carga.py`, `codigo/config/*.json`, `config/esquemas/` | `tests/observatorio/test_config_noticias.py` |
| 2 | `sanear_texto`, `normalizar`, `recortar_oracion`, `neutralizar_delimitadores` | `dominio/observatorio/texto.py` | `test_sanear_texto.py` (tabla + Hypothesis S-35) |
| 3 | XML endurecido (corpus de XML maliciosos primero) | `adaptadores/fuentes/noticias/xml_seguro.py` | `contratos/noticias/test_xml_seguro.py` |
| 4 | URL canónica, fechas, feeds RSS 2.0/1.0/Atom, normalización a `DocumentoCandidato` | `noticias/urls.py`, `noticias/feeds.py`, `dominio/observatorio/documento.py` | `test_feeds_noticias.py` |
| 5 | Transporte: `solicitar_bytes` (304, 429, 500, redirecciones, host, tamaño, cookies) | `fuentes/http.py` | `test_transporte_noticias.py` |
| 6 | `robots.txt` y extractores de comunicados | `noticias/robots.py`, `noticias/extractores.py` | `test_robots_extractores.py` |
| 7 | Migración 12 (documentos, clasificaciones, `trabajos` ampliado), repositorio, disparadores | `base/migraciones.py`, `base/observatorio_repo.py`, `base/adaptador.py` | `test_migracion_observatorio.py`, adaptar `test_cartera_e12` |
| 8 | Clasificación mínima (ejes, instrumentos, entidades) | `dominio/observatorio/clasificacion.py` | `test_clasificacion_noticias.py` |
| 9 | Adaptador + caso de uso `ingestar` (dedup, correcciones, aislamiento por fuente, ventana, tope, purga, calidad) | `noticias/adaptador.py`, `aplicacion/observatorio.py`, `fuentes/calidad.py` | `test_ingesta_noticias.py`, `test_privacidad_noticias.py` |
| 10 | Trabajo `ingesta_noticias`, enum de la API, OpenAPI, CLI `noticias actualizar|estado` | `aplicacion/trabajos.py`, `api/servidor.py`, `api/dependencias.py`, `api/esquemas/trabajos.py`, `__main__.py` | `test_trabajo_ingesta_noticias.py`, `test_cli_noticias.py` |
| 11 | Catálogo verificado con un GET por URL (User-Agent del proyecto) y notas de términos | `codigo/config/fuentes_noticias.json` | `test_config_noticias.py` (catálogo) |
| 12 | Guardia de datos ampliada, arquitectura, `ESTADO.md`, `avance_v3.md`, `decisiones_autonomas.md`, informe | docs | `verificar.ps1` + comando de la etapa |

Comando de la etapa:
`uv run pytest codigo/tests -k "noticias or xml_seguro or ingesta_noticias or sanear or migracion" --hypothesis-profile=completo`.
Todos los archivos de prueba nuevos llevan «noticias», «xml_seguro», «sanear» o «migracion» en el nombre para quedar dentro de ese filtro.
