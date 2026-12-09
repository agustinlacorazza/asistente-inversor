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

## Informe de la etapa E24

**Estado:** Completada y lista para unir a `main` (`git merge --ff-only`).

### Qué se construyó
- **Configuración y esquemas:** `codigo/inversor/config/modelos_observatorio.py`, `carga.py`, `ejes_economicos.json` (17 ejes `AR-*`/`MU-*`), `observatorio.json`, `fuentes_noticias.json` y sus tres esquemas JSON en `codigo/config/esquemas/`.
- **Dominio puro y saneamiento (`S-35`):** `dominio/observatorio/texto.py` (`sanear_texto`, `normalizar`, `neutralizar_delimitadores`, `recortar_oracion`, `huella_texto`), `documento.py` (`DocumentoNormalizado`) y `clasificacion.py` (ponderación `3x` en título, `excluir` por oración, bonus de eje sugerido, detección de tickers/alias desde `universo.json` y `bonos.json`).
- **Transporte y lectura XML/HTML endurecidos (`S-33`, `S-34`, `S-42`):**
  - `nucleo/errores.py` (`ErrorNoticias`, `XmlRechazado`, `ExpatVieja`, `HostNoPermitido`, `RobotsProhibe`).
  - `adaptadores/fuentes/http.py` (`ClienteHttp.solicitar_bytes`: `https`/443 únicamente, lista blanca de hosts, redirecciones manuales hasta 3 saltos validadas por destino, limpieza de cookies, tope 2 MB por streaming y validador previo a caché).
  - `adaptadores/fuentes/noticias/` (`xml_seguro.py`, `urls.py`, `feeds.py`, `robots.py`, `extractores.py`, `adaptador.py`).
- **Persistencia (`M-O1 = migración 12`) y caso de uso:** `adaptadores/base/migraciones.py` (tablas `documentos`, disparadores anti-edición salvo purga, `clasificaciones`, reconstrucción de `trabajos` agregando `ingesta_noticias` sin usar la migración `11`), `adaptadores/base/observatorio_repo.py`, `adaptadores/fuentes/calidad.py` (`evaluar_calidad_noticias`) y `aplicacion/observatorio.py` (`ingestar`, `estado_noticias`, `purgar_textos_antiguos`).
- **Trabajo en dos carriles, CLI y OpenAPI/TS:** `ingesta_noticias` en `aplicacion/trabajos.py`, `api/esquemas/trabajos.py`, `api/dependencias.py`, `api/servidor.py`; CLI `inversor noticias actualizar [--fuente ID] [--completo]` e `inversor noticias estado`; `codigo/openapi.json` e `interfaz/src/api/esquema.d.ts` regenerados.

### Verificación de URLs del catálogo (`09/12/2026`, `1 GET` por URL candidata, fuera de `pytest`)
| Fuente | Oficial | Resultado HTTP (`User-Agent: Inversor/3 (uso personal)`) | Estado final en catálogo |
|---|---|---|---|
| `bcra_comunicaciones_a` | Sí | `200` en `https://www.bcra.gob.ar/buscador-de-comunicaciones/` (`text/html`, 4551 chars útiles) | `activa: true` |
| `fed_prensa` | Sí | `200` en `https://www.federalreserve.gov/feeds/press_all.xml` (`text/xml`, RSS válido) | `activa: true` |
| `bls` | Sí | `200` en `https://www.bls.gov/feed/bls_latest.rss` (`application/rss+xml`, RSS válido) | `activa: true` |
| `bea` | Sí | `200` en `https://apps.bea.gov/rss/rss.xml` (redirige desde `www.bea.gov`; ambos hosts habilitados) | `activa: true` |
| `eia` | Sí | `200` en `https://www.eia.gov/rss/todayinenergy.xml` (`text/xml`, RSS válido) | `activa: true` |
| `bce` | Sí | `200` en `https://www.ecb.europa.eu/rss/press.html` (`application/rss+xml`, RSS válido) | `activa: true` |
| `bcb_brasil` | Sí | `200` en `https://www.bcb.gov.br/api/feed/sitebcb/sitefeeds/noticias` (`application/atom+xml`, Atom válido) | `activa: true` |
| `ambito` | No | `200` en `https://www.ambito.com/rss/economia.xml` (`text/xml`, RSS válido) | `activa: false` (`DO-07` por términos) |
| `iprofesional` | No | `200` en `https://www.iprofesional.com/rss/economia` (`application/xml`, RSS válido) | `activa: false` (`DO-07` por términos) |
| `cnbc` | No | `200` en `https://www.cnbc.com/id/20910258/device/rss/rss.html` (`application/xml`, RSS válido) | `activa: false` (`DO-07` por términos) |
| `infobae_economia` | No | `200` (`application/xml`), pero rechazado por `xml_seguro` (`DOCTYPE`/`ENTITY`) | `url: null`, `activa: false` |
| `bcra_prensa`, `mecon_finanzas`, `cnv`, `byma`, `cronista`, `lanacion_economia`, `bloomberg_linea` | Varias | `404` en las URLs candidatas | `url: null`, `activa: false` |
| `indec_informes`, `boletin_oficial` | Sí | `200` pero devuelven HTML en vez de feed RSS | `url: null`, `activa: false` |
| `fmi`, `ap_economia` | Sí / No | `403` | `url: null`, `activa: false` |

### Pendientes humanos de E24
- Revisar términos de uso de medios con feed válido (`ambito`, `iprofesional`, `cnbc`) si querés activarlos bajo tu criterio (`DO-07`).
- Verificar manualmente en navegador si existen rutas nuevas de RSS para `bcra_prensa`, `indec_informes`, `mecon_finanzas`, `boletin_oficial`, `cnv`, `byma` o `fmi`, o darlas de alta como `pagina_oficial` / fuentes propias en E29.
- Correr una prueba real fuera de `pytest` (`uv run inversor noticias actualizar`) en tu máquina para confirmar en vivo las 7 fuentes oficiales activas.
