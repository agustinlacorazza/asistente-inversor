# Informe final · Ampliación «Observatorio económico» (E24–E30)

Cierre de toda la ampliación especificada en `instrucciones/15_observatorio_economico/` (no se sube a
git; 8 documentos, `00` a `07`), construida en modo autónomo bajo la autorización del 08/12/2026
(`instrucciones/planes/modo_autonomo.md`, reproducida en `AGENTS.md` §"Modo autónomo").

## Qué se construyó

El Observatorio lee noticias y comunicados oficiales por RSS (BCRA, Fed, BLS, BEA, EIA, BCE, Banco
Central de Brasil y fuentes propias que agregue la persona), los agrupa en 17 ejes económicos y, con
IA, arma una lectura propia de la situación (panorama, lectura por eje, 3 escenarios, señales medibles)
en vez de solo resumir lo que pasó. El código valida cada hecho contra su cita textual antes de que la
IA lo use, y un seguimiento sin IA mide después si las señales se cumplieron.

| Etapa | Qué agregó |
|---|---|
| E24 | Catálogo de 7 fuentes RSS oficiales verificadas, descargador con chequeos de seguridad (XML seguro, tamaño, host privado), migración `12`, CLI `inversor noticias`, trabajo en segundo plano |
| E25 | Clasificador determinista por 17 ejes, agenda de eventos, historias agrupadas por 72h/similitud, intensidad por eje, armado del dossier (con neutralización de etiquetas tipo `<sistema>`), migración `13` |
| E26 | Lector de noticias con IA (`TipoTarea.LECTOR_NOTICIAS`), verificación de citas textuales y cifras citadas, reutilización por huella, migración `14`, evaluación simulada del lector |
| E27 | Pensador y crítico (tesis con panorama/ejes/escenarios/señales), migración `15`, grafo integrado con los analistas existentes, estratega con evidencia obligatoria |
| E28 | Seguimiento de señales sin IA y sin mirar el futuro, tablero de aciertos, migración `16`, gancho en la corrida mensual |
| E29 | API REST `/api/v1/observatorio/*` (12 rutas) y pantalla `Observatorio.tsx` con 6 pestañas |
| E30 | Modelo local en perfil compacto, 6 casos de evaluación, medición de tiempos, documentación y este cierre |

## Números reales de la migración

- **198 archivos modificados, +23.272/-3.640 líneas** entre el inicio de la ampliación y el cierre de
  E29 (`git diff --shortstat` sobre el rango completo de commits `observatorio`).
- **5 migraciones de base de datos nuevas:** `12` (fuentes/documentos), `13` (dossiers), `14` (hechos),
  `15` (tesis), `16` (señales/evaluaciones_senal). Todas con copia idempotente, ninguna pisa datos
  existentes.
- **7 etapas, 7 ramas `v3/eNN-...`, 7 `git merge --ff-only` a `main`**, todas con `scripts\verificar.ps1`
  completo en verde antes de unir.
- Pruebas: la batería completa de `pytest` creció de forma continua a lo largo de la ampliación
  (alrededor de 560 casos a 622+ hacia el final de E29), sin que ninguna etapa aflojara ni borrara una
  prueba para que pasara.

## Decisiones tomadas

El detalle completo, con su justificación y cómo revertir cada una, está en
`instrucciones/planes/decisiones_autonomas.md`, bajo una sección por etapa (`E24` a `E30`). Resumen de
las de mayor impacto:

- **Neutralización de instrucciones inyectadas en texto de terceros** (E25): cualquier etiqueta tipo
  `<sistema>`/`<assistant>` dentro de un documento descargado se neutraliza antes de armar el dossier,
  ademas de que el prompt ya trata ese contenido como datos, nunca como instrucciones.
- **Reutilización por huella de bloque** (E26): un lector no se vuelve a llamar si el bloque de texto
  no cambió desde la última corrida, para no gastar cuota de IA de nuevo en lo mismo.
- **Evidencia obligatoria del estratega cuando hay tesis** (E27): el estratega debe citar
  `[[codigo_de_hecho]]` para cada ajuste si hay una tesis vigente; si la contradice, se marca
  `contradice_tesis` de forma informativa, sin bloquear la recomendación (las bandas del código siguen
  siendo el único límite duro).
- **Seguimiento sin mirar el futuro** (E28): `evaluar_senal` solo usa datos con fecha anterior a la
  fecha de la tesis que evalúa, ventana por ventana, para que el tablero de aciertos no se autoengañe.
- **Alcance reducido de `04 §6.3`** (E29): las 9 integraciones en pantallas existentes (EsteMes,
  ArgentinaMundo, Bonos/Acciones/Fondos, Planes/Proyecciones, InformeMes, Historial, Actividad,
  PanelGenerarInforme) quedaron sin implementar porque varias necesitan una capacidad de consulta en el
  backend (filtrar documentos por instrumento) que no estaba construida y que esta ampliación no
  improvisó sin especificación.
- **Evaluación con cliente simulado, límite reconocido** (E30): los 6 casos de evaluación del
  Observatorio (incluido uno de inyección de instrucciones) prueban que el *pipeline* no se rompe con
  texto adversarial o mal formado; no prueban que un modelo real *resistiría* una instrucción inyectada
  dentro de su propio razonamiento — eso solo lo mide una corrida real.

## Verificación final

- `scripts\verificar.ps1` completo: **ver resultado adjunto al commit de cierre de `E30`** (se corrió
  antes de mergear; detalle completo en `2026-12-10-v3-e30-modelo-local-y-cierre.md`).
- `uv run inversor evaluar-ia --simulada`: `10/10` casos del informe mensual + `6/6` casos nuevos del
  Observatorio, `adoptar=SI` en ambos bloques.
- Ninguna llamada real (pagada o gratuita) a un proveedor de IA ni a ningún broker en ningún momento de
  la ampliación: todo con clientes simulados, tal como exige el modo autónomo.
- `E13` (órdenes a PPI) permaneció completamente fuera de esta ampliación, sin código que hable con un
  broker.

## Pendientes para la persona

- **Probar el modelo local de verdad:** instalar Ollama, bajar un modelo de 12 a 20 mil millones de
  parámetros, configurar `OLLAMA_CONTEXT_LENGTH=16384` y correr una vez con el lector en local y otra
  con todo en local; comparar calidad y tiempos contra el proveedor principal (`inversor evaluar-ia`
  real, solo con permiso y costo a la vista).
- **Medir la latencia real** de `lector_noticias`/`pensador`/`critico_tesis` contra los presupuestos de
  `15/03`§8 (90s/240s/120s en perfil compacto) con una corrida real; el pipeline propio (sin contar la
  llamada al proveedor) tardó entre 0 y 16 milisegundos por paso con clientes simulados, así que toda
  la latencia que importa es la del proveedor de IA elegido.
- **Revisar manualmente** si una fuente RSS marcada `activa: false` en E24 (`ambito`, `iprofesional`,
  `cnbc`) se puede activar — tienen feed RSS válido, solo falta revisar sus términos de uso.
- ~~Revisar rutas alternativas para las fuentes oficiales en `url: null`~~ — **resuelto el 10/12/2026**:
  se volvió a investigar `bcra_prensa`, `indec_informes`, `mecon_finanzas`, `boletin_oficial`, `cnv`,
  `byma` y `fmi` y se sacaron del catálogo (ninguna tiene un RSS oficial verificable hoy).
- **Las 9 integraciones de `04 §6.3`** en pantallas existentes (ver arriba), si se quieren implementar,
  requieren primero diseñar la capacidad de consulta por instrumento en el backend.
- **Revisión legal/profesional** del aviso legal del repositorio (`14_perfil_y_gestion/08...md`, fuera
  de esta ampliación) sigue pendiente desde antes, no relacionada con el Observatorio.

## Cómo seguir desde acá

La ampliación «Observatorio económico» queda completa y unida a `main`. No hay ninguna etapa de
`instrucciones/15_observatorio_economico/07_etapas_y_prompts.md` pendiente. El modo autónomo de
`AGENTS.md` cubría específicamente `E24`-`E30`; cualquier trabajo nuevo (las integraciones de `04 §6.3`,
una corrida con IA real, o cualquier etapa fuera de esta lista) necesita una autorización nueva de la
persona.
