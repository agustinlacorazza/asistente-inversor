# Plan · E29 · API e interfaz (Observatorio económico)

Rama: `v3/e29-api-e-interfaz` (desde `main` en `9339f00`, cierre de E28).
Protocolo: `instrucciones/15_observatorio_economico/` (`00` §8; `04` §6.3; `05` §5.7; `07` E29).

## Decisiones aplicadas

Registradas en `instrucciones/planes/decisiones_autonomas.md` bajo «E29 · API e interfaz del Observatorio»:

- `GET /tesis` siempre devuelve la vigente, sin parámetro de versión (el historial ya tiene su propio
  endpoint).
- `DocumentoDetalleAPI.extracto` se corta parejo a 500 caracteres.
- `GET /historias` devuelve como máximo 50 historias, sin paginación.
- `POST /fuentes` arma el `id_fuente` de una fuente propia a partir del host de su URL.
- El e2e del Observatorio siembra datos directo por funciones de repositorio (documento → dossier →
  hecho → tesis) en `interfaz/e2e/servidor_prueba.py`, porque no existe ningún adaptador de "ingesta
  simulada" real (`INVERSOR_FUENTES=simuladas` es una variable muerta).
- La cascada de 10 capturas visuales preexistentes que cambiaron al sumar el grupo de navegación
  "Observatorio" es correcta y se verificó visualmente (mismo patrón que E26).
- Las 9 integraciones de `04 §6.3` en pantallas existentes (EsteMes, ArgentinaMundo, Bonos/Acciones/
  Fondos, Planes/Proyecciones, InformeMes, Historial, Actividad, PanelGenerarInforme, Sistema→IA)
  quedan **pendientes**: varias requieren una capacidad de consulta en el backend (filtrar documentos
  por instrumento) que no estaba construida y que esta etapa no improvisó sin especificación.

## Tareas (TDD primero)

| # | Tarea | Entregables principales | Pruebas |
|---|---|---|---|
| 1 | Rutas y esquemas de la API | `api/rutas/observatorio.py`, `api/esquemas/observatorio.py`, capa de dependencias (`api/dependencias.py`) | `test_api_observatorio.py` (9 casos) |
| 2 | Consultas de repositorio para la API | Lectura de estado, historias, tesis, señales, aciertos, agenda, fuentes | `test_consultas_api_repo_observatorio.py` |
| 3 | Validación de fuente propia (S-38) | `agregar_fuente_usuario` + validación SSRF (`validar_url_publica_https`, `host_de_url`) | `test_validacion_fuente_propia.py` |
| 4 | OpenAPI + tipos TS | `codigo/openapi.json`, `interfaz/src/api/esquema.d.ts` | `scripts/exportar_openapi.py --verificar` |
| 5 | Pantalla `Observatorio.tsx` (6 pestañas) | Hoy, Visión de la IA, Escenarios y señales, Agenda, Historial, Fuentes; nav + ruta | `Observatorio.test.tsx` (Vitest + MSW, 3 casos) |
| 6 | Recorridos e2e, a11y y visual | Seeding de datos del Observatorio, recorrido 18, a11y WCAG 2.2 AA claro/oscuro, 8 instantáneas de pestañas | Playwright (`a11y`, `e2e`, `visual`) |
| 7 | Cierre E29, verificación completa y merge a `main` | docs (`ESTADO.md`, `avance_v3.md`, este informe) | `scripts\verificar.ps1` completo |

## Informe de la etapa E29

**Estado:** Completada y unida a `main` (`git merge --ff-only`).

### Qué se construyó

**Backend**
- `api/rutas/observatorio.py`: rutas `GET /estado`, `GET /historias`, `GET /documentos/{id}`,
  `GET /tesis`, `GET /tesis/historial`, `GET /escenarios` (vía tesis), `GET /senales`, `GET /aciertos`,
  `GET /agenda`, `GET /fuentes`, `PATCH /fuentes/{id}`, `POST /fuentes`, `POST /ingesta`, `GET /ejes`.
  Todas importan solo `deps.*` (sin importar adaptadores directo), cumpliendo el contrato `"API solo
  importa adaptadores en dependencias"` (`lint-imports`: 6/6 contratos mantenidos).
- `api/esquemas/observatorio.py`: `EstadoObservatorioAPI`, `HistoriaAPI`, `DocumentoDetalleAPI`,
  `TesisAPI`/`HechoAPI`/`CitaAPI`/`EfectoAPI`/`EjeLecturaAPI`/`EscenarioAPI`, `SenalAPI`,
  `TableroAciertosAPI`, `EventoAgendaAPI`, `FuenteAPI`/`FuentePostPedido`/`FuentePatchPedido`,
  `ResumenTesisAPI`.
- `POST /fuentes` valida la URL con `validar_url_publica_https` (S-38: solo https, rechaza hosts
  privados/loopback/metadata) y responde `422` con el mensaje del catálogo ante una URL inválida.

**Frontend**
- `pantallas/Observatorio.tsx`: pantalla nueva con 6 pestañas (Radix `Pestanas`), cada una con su
  propio `useQuery`/`useMutation`; diálogo "Nota de hecho" con cita, fuente, fecha y enlace externo
  seguro (`EnlaceExterno`, ya valida https); formulario "Agregar una fuente propia".
- Navegación: grupo "Observatorio" nuevo en la barra lateral (entre "Mercados" y "Estrategia"), ruta
  `/observatorio`, textos e ícono (`Newspaper`).
- `Observatorio.test.tsx`: 3 casos Vitest + MSW (pestaña Hoy con estados vacíos y `s/d`, Visión sin
  tesis, Visión con tesis completa incluyendo apertura de la nota de hecho y el enlace externo).

**Pruebas end-to-end**
- `servidor_prueba.py`: función `_sembrar_observatorio()` que inserta un documento, dossier, hecho y
  tesis reales vía funciones de repositorio, para que los recorridos de Playwright tengan contenido.
- `e2e.spec.ts`: recorrido 18 (ver historias → abrir nota de hecho → enlace externo en pestaña nueva
  → agregar fuente propia inválida → mensaje claro).
- `a11y.spec.ts`: chequeo WCAG 2.2 AA (axe-core) de `/observatorio` en claro y oscuro, recorriendo las
  6 pestañas.
- `visual.spec.ts`: instantáneas de las 4 pestañas (Hoy, Visión, Escenarios, Historial) en 1280×820 y
  1024×680, más la entrada ya existente de "Observatorio" en el recorrido principal de pantallas clave.

### Verificación

`scripts\verificar.ps1` completo, `12/12 OK` (383.14s): `uv sync`, `ruff`, `mypy`, `lint-imports`
(6/6), `622 passed, 1 skipped` pytest (186.5s, sin cambios de golden), `pip-audit`, OpenAPI verificado,
verificación de interfaz (`tsc` + `eslint` + `prettier` + Vitest `26/26`), build, Playwright `9/9`
(incluye los 3 casos nuevos de Observatorio), `npm audit` (0 vulnerabilidades), paleta validada.

### Pendiente explícito (no bloquea el cierre de E29)

Las 9 integraciones de `04 §6.3` en pantallas existentes quedan sin implementar (ver decisión
registrada arriba); varias requieren una capacidad de consulta nueva en el backend. Se deja para una
etapa futura o como mejora posterior a E30, fuera del modo autónomo actual salvo indicación en
contrario.
