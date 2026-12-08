# 12 · Etapas y prompts para Gemini

## 1. Mapa de etapas

| Etapa | Nombre | Depende de | Cambia resultados (golden) | Tamaño |
|---|---|---|---|---|
| E0 | Preparación, reglas y correcciones urgentes | — | (no hay golden todavía) | Chico |
| E1 | Pruebas de caracterización (golden master) | E0 | Crea el golden | Mediano |
| E2 | Reestructuración en capas | E1 | **No** | Grande |
| E3 | Configuración tipada, núcleo y monedas | E2 | **No** | Mediano |
| E4 | Fuentes, caché fechada y calidad | E3 | **No** (con `--sin-bajar`) | Grande |
| E5 | Motor numérico, calibración y criterio de reglas | E4 | **Sí**, solo lo listado | Grande |
| E5b | Brokers, comisiones y rentabilidad neta | E5 | **Sí**, solo costos y netos | Mediano |
| E6 | API FastAPI, sesión, trabajos y actividad | E5b | Solo con IA simulada: ajustes como variante | Grande |
| E7a | Ventana nativa e instancia única | E6 | No | Mediano |
| E7b | Instalador, actualizaciones y datos fuera del repositorio | E7a + SDK de .NET instalado | No | Grande |
| E8a | Secretos en Windows y pasarela de IA con varios proveedores | E7b | No | Grande |
| E8b | Análisis con IA rápido, por secciones y medido | E8a | Solo texto de IA simulada | Mediano |
| E9 | Base de la interfaz nueva | E8b | No | Grande |
| E10 | Pantallas nuevas y retiro de la interfaz vieja | E9 | No | Muy grande |
| E11 | Terminación visual, íconos, accesibilidad y regresión visual | E10 | No | Mediano |
| E12 | Cartera real | E11 | No | Mediano |
| E13 | Órdenes a PPI (entorno de prueba) | E12 + decisión de la persona | No | Grande |
| E14 | Cierre: manual, firma opcional y versión 3.0.0 | E13 o E12 | No | Chico |

E10 es muy grande: el agente PUEDE partirla en E10a (inicio, generar, progreso, Informe, Actividad, sistema) y
E10b (resto de las pantallas y retiro de lo viejo), cada una con su rama e informe.

Las etapas E5b, E7a, E7b, E8a y E8b se sumaron el 08/12/2026 a pedido de la persona (instalador y actualizaciones,
brokers y comisiones, IA rápida y visible, varios proveedores con cuotas). **Desde E7b, cada etapa termina en una
actualización:** después de unir la rama, la persona corre `scripts/publicar.ps1` y la app instalada se
actualiza sola (`10` §7.6).

La auditoría del 08/12/2026 (`16_auditoria_y_contratos.md`) cerró las decisiones abiertas (D-01 a D-39), los
contratos de datos (§2), los blindajes de seguridad (S-01 a S-24), el orden con sus riesgos (§4) y el comando
que demuestra cada etapa (§5). Antes de E0 la persona instala `uv` (D-01); antes de E7b, el SDK de .NET.

## 2. Prompt base (se pega antes del prompt de cada etapa)

```text
Sos el ingeniero responsable de construir Inversor 3 en la carpeta D:\trading. Trabajás siguiendo al pie de la
letra el protocolo de instrucciones/13_estado_del_arte/. No improvisás: si algo no está definido, es ambiguo o
choca con el código, parás y preguntás.

Antes de tocar cualquier archivo:
1. Leé completos AGENTS.md (si existe) e instrucciones/13_estado_del_arte/00_LEEME_PRIMERO.md.
2. Leé la sección de tu etapa en instrucciones/13_estado_del_arte/12_etapas_y_prompts.md y todos los
   documentos que esa sección lista en "Leer antes". Leé además, en 16_auditoria_y_contratos.md, las
   decisiones (D-..), contratos (§2), blindajes (S-..) y la fila de §5 que tu etapa nombra. Donde 16 decide
   algo, manda sobre los documentos 00 a 15.
3. Confirmá el punto de partida: git status limpio, rama main, verificación en verde
   (powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1; antes de que exista, las pruebas
   actuales desde codigo/: python -m unittest discover -s tests -t .). Si no está en verde, pará e informá.

Cómo trabajás:
- Rama nueva v3/eNN-nombre. Nunca commits en main. Nunca unís la rama: lo hace la persona.
- Primero escribís el plan de la etapa en instrucciones/planes/AAAA-MM-DD-v3-eNN-nombre.md (tareas de 2 a 15
  minutos, archivos, pruebas).
- Pruebas primero: escribís la prueba, la ves fallar, implementás lo mínimo, la ves pasar. Commits chicos en
  español.
- Reglas que nunca rompés: las de AGENTS.md y 00_LEEME_PRIMERO.md §4. En especial: no tocar software/datos/,
  software/informes/, %APPDATA%\Inversor\ ni la instalación real; no publicar en publicaciones/; no llamar a IA
  paga ni a brokers reales; no desactivar TLS; no agregar dependencias fuera de las listas cerradas sin ADR
  aprobado; no cambiar resultados del golden master salvo lo que tu etapa autoriza.
- Al terminar: scripts\verificar.ps1 en verde y el comando de tu etapa de 16_auditoria_y_contratos.md §5
  terminando en 0 (la salida resumida de los dos va al informe), ESTADO.md y documentación al día, revisión de
  seguridad (09_seguridad.md §12), revisión de tu propio diff (11_calidad_y_pruebas.md §11) e informe de la
  etapa con la plantilla de 00_LEEME_PRIMERO.md §6, con evidencia de cada criterio de aceptación. Después parás.

Escribís todo (código, mensajes, documentación) en español rioplatense con voseo.
```

## 3. Etapas

---

### E0 · Preparación, reglas y correcciones urgentes

**Objetivo:** dejar las reglas en un solo lugar para cualquier agente, corregir los dos errores encontrados en la
revisión del 08/12/2026 y preparar las herramientas, sin cambiar la arquitectura.

**Leer antes:** `00`, `01` §4, `03` §1 a §3, `06` §7.1, `11` §2 y §9, `16` D-01 a D-05 y §5 (fila E0).

**Antes de empezar (lo hace la persona, no el agente):** instalar `uv` con
`winget install --id astral-sh.uv -e` (o el instalador de su página oficial) y abrir una terminal nueva. El
agente empieza con `uv --version`; si falla, para y lo pide (`16` D-01). El agente no instala herramientas del
sistema.

**Entregables:**

0. **ADR del cliente HTTP** (`16` D-02): qué paquete HTTP usan, en las versiones que se fijen, `anthropic`,
   `openai` y `google-genai` (verificado en PyPI, con cita). Ese es el único cliente HTTP del proyecto. Si
   `respx` no lo soporta, las pruebas de contrato usan el transporte simulado del propio cliente y `respx` sale
   de la lista cerrada; si no hay ninguno de los dos, parar y preguntar.
1. **`AGENTS.md`** en la raíz con el contenido del §4 de este documento. `CLAUDE.md` y `GEMINI.md` pasan a
   contener solo la línea `@AGENTS.md` (ambas herramientas importan archivos con esa sintaxis). Si la herramienta
   en uso no lee `GEMINI.md`, el prompt base ya le pide leer `AGENTS.md`.
2. **Corrección 1 — credenciales de Claude** (`codigo/inversor/proveedores.py`): hoy `crear("claude")` exige una
   clave y `ANTHROPIC_AUTH_TOKEN` se pasa como API key. Debe quedar: clave de la bóveda o `ANTHROPIC_API_KEY` →
   `api_key`; `ANTHROPIC_AUTH_TOKEN` → `auth_token`; nada → `anthropic.Anthropic()` sin argumentos (usa la sesión
   de `ant`). `estado()` marca Claude como listo si el paquete está instalado, con origen y aviso correctos.
   Pruebas que fallan antes del arreglo y pasan después.
3. **Corrección 2 — aporte de la proyección** (`codigo/inversor/pipeline.py`): la proyección a 10 años usa
   `perfil["aporte_mensual_ars"]` y debe usar el aporte del mes (el que cargó la persona, o el del perfil si no
   cargó). Prueba con un aporte del mes distinto al del perfil.
4. **`ESTADO.md`**: corregir que las claves de IA "están en la rama claves-ia-panel" (están en `main`) y agregar la
   sección "Versión 3" con el mapa de etapas.
5. **Herramientas**: `pyproject.toml` ampliado (dependencias de desarrollo de `03` §2: pytest, pytest-cov,
   pytest-timeout, hypothesis, ruff, mypy, import-linter, pip-audit), `uv.lock`, `.python-version`.
   - **Versión de Python**: el `.venv` actual usa 3.14. Verificar que todas las dependencias de ejecución de la
     lista cerrada tengan versión para 3.14 (en especial `pythonnet`, que `pywebview` usa en Windows, `numpy` y
     `scipy`). Si todas la tienen: 3.14. Si alguna no: 3.13, y anotarlo en el informe.
   - Recrear el entorno con `uv sync` y comprobar que los accesos directos del escritorio siguen funcionando (usan
     `.venv\Scripts\pythonw.exe`).
6. **`ruff format`** sobre todo el código y las reglas base de lint (`E`, `F`, `W`, `I`) corregidas. El conjunto
   completo de reglas de `03` §3 se activa paquete por paquete a medida que se migra (E2, E3). mypy estricto solo
   sobre código nuevo.
7. **`scripts/verificar.ps1`** con los pasos que ya aplican (1, 2, 5, 6 y la verificación de la interfaz vieja), y
   la opción `-Rapido`.
8. **`pytest`** corriendo la suite actual de `unittest` sin cambios, más el `fixture` que bloquea la red (`11` §2).
9. **Prueba de humo de factibilidad** (`16` D-03): `scripts/humo_factibilidad.py`, que trabaja en
   `%TEMP%\inversor-humo\` sin tocar código de producción: (a) abre una ventana de `pywebview` con una página
   local y la cierra sola a los 3 s; (b) guarda, lee y borra con `keyring` (backend `WinVaultKeyring` explícito,
   `16` D-38) la credencial `InversorPrueba/humo` con un valor al azar; (c) empaqueta con PyInstaller un "hola"
   que importa `numpy`, `scipy`, `keyring` y `webview`, y lo ejecuta. Escribe `resultado.json` con
   `{ventana, keyring, empaquetado}` en `ok` o con el error. Si algo falla con 3.14, se elige 3.13 acá y se
   repite. Las dependencias de la prueba (`pywebview`, `keyring`, `pyinstaller`) entran al grupo de desarrollo
   desde E0; a ejecución pasan en E7a y E8a.

**Criterios de aceptación:**

- [ ] `uv --version` responde; el ADR del cliente HTTP está escrito y citado.
- [ ] `uv run python scripts/humo_factibilidad.py` termina en 0 con las tres comprobaciones en `ok` y la
      credencial de prueba borrada (evidencia: `resultado.json` y la lista de credenciales sin `InversorPrueba`).
- [ ] Las 218 pruebas actuales pasan con `pytest`, más las nuevas de las correcciones.
- [ ] Las pruebas de las correcciones fallan en el commit anterior al arreglo (evidencia: salida).
- [ ] `scripts/verificar.ps1` en verde.
- [ ] `AGENTS.md` contiene todas las reglas de la versión anterior de `CLAUDE.md` (ninguna se perdió) más las
      nuevas.
- [ ] La app abre desde el ícono del escritorio con el entorno recreado (captura).

**Revisión humana:** abrir Inversor desde el ícono; en "Actualizar informe", ver que Claude figura listo si tenés
la sesión de `ant` o la clave cargada.

**Prompt:**

```text
[prompt base]
Etapa E0 · Preparación, reglas y correcciones urgentes. Seguí la sección E0 de 12_etapas_y_prompts.md.
Atención:
- Escribí AGENTS.md exactamente con el contenido del §4 de ese documento; después CLAUDE.md y GEMINI.md quedan
  con solo "@AGENTS.md". Compará con el CLAUDE.md anterior y confirmá en el informe que no se perdió ninguna regla.
- Las dos correcciones van con prueba primero; mostrá la prueba fallando antes del arreglo.
- Verificá la compatibilidad de las dependencias con Python 3.14 consultando sus páginas oficiales (PyPI) antes de
  decidir 3.14 o 3.13; citá lo que encontraste. La prueba de humo decide: si falla con 3.14, pasá a 3.13.
- Empezá por `uv --version`. Si falla, pará y pedile a la persona que instale uv; no lo instales vos.
- El cliente HTTP es uno solo (ADR, 16 D-02). Hoy el entorno tiene httpx2 (lo trajo anthropic); no supongas
  httpx sin verificarlo.
- No cambies la lógica de ningún cálculo fuera de la corrección 2.
- Comando de cierre: la fila E0 de 16 §5.
```

---

### E1 · Pruebas de caracterización (golden master)

**Objetivo:** congelar el comportamiento actual antes de mover código.

**Leer antes:** `11` completo, `05` §1 y §10, `16` D-31 y §5 (fila E1).

**Entregables:** generador de datos sintéticos (`11` §3); instantáneas de los 8 grupos de `11` §4 (el 8 es la
corrida con IA simulada, `16` D-31); comparador con tolerancia; opción `--actualizar-golden` y
`diferencias_golden.md`; congelamiento de reloj; prueba que demuestra que el golden detecta un cambio de fórmula;
`codigo/tests/test_guardia_datos.py` (falla si algo abre `software/datos/` o `%APPDATA%\Inversor\`).

**Criterios de aceptación:**

- [ ] Correr el golden dos veces seguidas da cero diferencias (determinismo).
- [ ] Cambiar a propósito la duración modificada hace fallar el golden con una diferencia legible (evidencia) y el
      cambio se revierte.
- [ ] Ningún archivo de `software/datos/` se leyó (la prueba de guardia lo verifica).
- [ ] Tiempo total del golden ≤ 60 s.
- [ ] Ninguna línea del código de `codigo/inversor/` cambió en esta etapa (salvo inyección de reloj o semilla si
      hiciera falta, explicada en el informe).

**Prompt:**

```text
[prompt base]
Etapa E1 · Golden master. Seguí la sección E1 de 12_etapas_y_prompts.md y 11_calidad_y_pruebas.md §3 y §4.
Atención:
- Esta etapa NO cambia el código de producción. Si para congelar algo necesitás inyectar el reloj o una semilla,
  hacelo con el cambio mínimo y explicalo.
- Los datos son sintéticos y deterministas. Nunca copies datos de software/datos/.
- Incluí en el informe la lista exacta de lo que quedó congelado y lo que no (y por qué).
```

---

### E2 · Reestructuración en capas

**Objetivo:** llevar el código a la estructura de `02` §3 sin cambiar ningún resultado.

**Leer antes:** `02` completo, `03` §3 a §5 y §7.

**Entregables:** paquetes `nucleo`, `config`, `dominio`, `aplicacion`, `adaptadores`, `api` (con el servidor actual
movido tal cual), `escritorio`; mapa de migración de `02` §4 aplicado; contratos de import-linter activos; pruebas
reubicadas en `unidad/` e `integracion/`; estado global mutable eliminado (`fuentes.viejos` pasa a ser un valor de
retorno); `python -m inversor ...` con los mismos comandos.

**Cómo hacerlo con poco riesgo:** un área por commit (primero `nucleo`, después `renta_fija`, después `cartera`,
etc.), corriendo el golden y las pruebas en cada commit. Sin cambios de lógica: si se ve un error, se anota para
otra etapa, no se arregla acá.

**Criterios de aceptación:**

- [ ] Golden: **cero** diferencias.
- [ ] Todas las pruebas pasan; ninguna se borró (se movieron; el informe lista origen → destino).
- [ ] `lint-imports` en verde con los contratos de `03` §3.
- [ ] Ningún archivo del dominio supera 400 líneas (o está justificado).
- [ ] El panel actual y el ícono del escritorio siguen funcionando (captura).

**Prompt:**

```text
[prompt base]
Etapa E2 · Reestructuración en capas. Seguí E2 de 12_etapas_y_prompts.md y el mapa de 02_arquitectura.md §4.
Atención:
- Es un movimiento de código, no una reescritura. El golden debe dar cero diferencias en cada commit.
- Separá lectura de base de cálculo: el dominio recibe datos, no abre la base. Lo que hoy mezcla las dos cosas
  (por ejemplo analitica.py) se divide en un repositorio (adaptadores/base) y funciones puras (dominio).
- Si encontrás un error de lógica, no lo arregles: anotalo en el informe con archivo y línea.
```

---

### E3 · Configuración tipada, núcleo y monedas

**Objetivo:** validar toda la configuración y dar tipos al dinero, las fechas y la procedencia.

**Leer antes:** `03` §5 y §6, `05` §1, `07` §7 (formato compartido).

**Entregables:** modelos Pydantic de perfil, universo, bonos y planes con validación completa y mensajes en
español; esquemas JSON exportados; `nucleo/fechas.py` con `zoneinfo` (+ `tzdata`), `dinero.py`, `procedencia.py`,
`errores.py`, `formato.py`, `huella.py`; errores de configuración en la línea de comandos sin traza (código 2);
tabla de casos de formato compartida; mypy estricto en `nucleo` y `config`; pruebas de propiedades de formato y
fechas.

**Criterios de aceptación:**

- [ ] Golden: cero diferencias.
- [ ] Un perfil con cada tipo de error posible (suma ≠ 100, vehículo inexistente, límite negativo, clave mal
      escrita, sección `bonos` inválida) da un mensaje claro que nombra archivo, campo y qué hacer.
- [ ] No queda ningún `datetime.now()` ni `timezone(timedelta(hours=-3))` fuera de `nucleo/fechas.py` y
      adaptadores.
- [ ] mypy estricto en verde en `nucleo` y `config`.

**Prompt:**

```text
[prompt base]
Etapa E3 · Configuración tipada, núcleo y monedas. Seguí E3 de 12_etapas_y_prompts.md, 03_backend.md §5 y §6.
Atención:
- El perfil de ejemplo y los archivos de usuario existentes deben seguir siendo válidos. Si un archivo del usuario
  real pudiera quedar inválido con las reglas nuevas, la validación avisa pero no impide abrir la app: decí en el
  informe qué casos encontraste en el perfil de ejemplo y cuáles podrían afectar a la persona.
- Los tipos de dinero se introducen en las firmas del dominio sin cambiar resultados (golden en cero).
```

---

### E4 · Fuentes, caché fechada y calidad

**Objetivo:** fuentes robustas, incrementales y con procedencia.

**Leer antes:** `04` completo, `03` §7.2 (migración 4), `09` §4 (T10, T11).

**Entregables:** `httpx` y cliente común (`04` §4); un adaptador por fuente con su modelo de respuesta; caché en
`respuestas_fuente` (migración 4) con migración de la caché de archivos; descarga incremental y relectura mensual;
salud de fuentes; feriados; rezago de publicación declarado en `universo.json` y función `disponible_en` (se usa en
E5); controles de calidad de `04` §7; pruebas de contrato con `respx`; eventos de progreso por fuente (aunque
todavía nadie los muestre).

**Permitido en esta etapa:** probar una descarga real de las fuentes gratuitas con `INVERSOR_DATOS` apuntando a una
carpeta temporal fuera del repositorio (nunca a `software/datos/`).

**Criterios de aceptación:**

- [ ] Golden con `--sin-bajar`: cero diferencias.
- [ ] Segunda descarga seguida baja ≤ 10% de los bytes de la primera (evidencia del registro).
- [ ] Con una fuente caída (simulada), el informe dice de qué fecha es la copia usada.
- [ ] Cada fuente tiene los 7 casos de contrato y ninguno rompe la corrida.

**Prompt:**

```text
[prompt base]
Etapa E4 · Fuentes, caché fechada y calidad. Seguí E4 de 12_etapas_y_prompts.md y 04_datos_y_fuentes.md.
Atención:
- Los formatos de respuesta salen de lo que el código actual ya interpreta y de las respuestas reales que
  observes en una descarga a carpeta temporal. No inventes campos.
- Si una fuente devuelve algo que no sabés interpretar con seguridad, pará y preguntá.
- Yahoo, data912 y BYMA no son APIs oficiales: respetá los límites de concurrencia de 04 §4.
```

---

### E5 · Motor numérico, calibración y criterio de reglas

**Objetivo:** simulación vectorizada, rangos calibrados honestamente, criterio estadístico de reglas y compras con
`Decimal`.

**Leer antes:** `05` completo, `04` §9, `16` §2.11 (migración 5) y §5 (fila E5).

**Entregables:** `numpy` y `scipy`; riesgo y simulación vectorizados; bootstrap estacionario; procedimiento de
calibración de `05` §7.3 con comando `inversor calibrar` que imprime el informe; criterio de aprobación de `05`
§6.2 con tabla `pruebas_reglas` (migración 5); rezagos aplicados en las pruebas históricas; compras con `Decimal` y
lotes; pruebas de propiedades de `05` §10; pruebas de rendimiento.

**Cambios autorizados en el golden (y ninguno más):** proyecciones y estrés (método y generador nuevos); rangos de
los planes; métricas de pruebas históricas por los rezagos; estados de aprobación de reglas (se espera que no
cambien: hoy ninguna aprueba); compras por el redondeo con `Decimal` y lotes. La TIR y las métricas de renta fija no
pueden cambiar más de 1e-8.

**Criterios de aceptación:**

- [ ] Cada diferencia del golden está explicada en `diferencias_golden.md`.
- [ ] Equivalencia estadística: los percentiles 10, 50 y 90 de la simulación nueva están a ≤ 2% relativo de los
      viejos con la misma configuración (antes de agregar incertidumbre de parámetros).
- [ ] Presupuestos: simulación ≤ 300 ms; `calcular` de un plan ≤ 50 ms p95.
- [ ] Todas las propiedades de `05` §10 pasan con 500 ejemplos cada una.
- [ ] `inversor calibrar` corre sobre la base sintética y muestra cobertura dentro y fuera de muestra.

**Revisión humana:** correr `inversor calibrar` con tus datos reales y pegar el resultado en `ESTADO.md` (el
agente no puede usar tus datos).

**Prompt:**

```text
[prompt base]
Etapa E5 · Motor numérico, calibración y criterio de reglas. Seguí E5 de 12_etapas_y_prompts.md y
05_motor_financiero.md.
Atención:
- Los criterios de calibración y de aprobación están fijados de antemano en 05 §6.2 y §7.3. Prohibido ajustar
  parámetros para mejorar la cobertura o para que una regla apruebe.
- La prima de las acciones sigue en null (decisión del 08/12/2026).
- Solo podés actualizar el golden en lo que autoriza la sección E5; cada diferencia, explicada.
```

---

### E5b · Brokers, comisiones y rentabilidad neta

**Objetivo:** que los cálculos usen las comisiones reales de los brokers de la persona, con fuente, y que todo
rendimiento diga si es bruto o neto.

**Leer antes:** `13` completo, `05` §5.2, §6.1, §7.3 y §8, `06` §4 y §5, `16` D-13, D-32 a D-35 y §2.10.

**Entregables:** `codigo/config/comisiones.json` con el modelo `CatalogoComisiones`; sección `brokers` del
modelo `Perfil` (con `comisiones_propias` hasta E6); `dominio/costos/` (`DesgloseCosto`, ida y vuelta, costo de un
plan y de la proyección, broker más barato); uso en planes, compras (incluida la regla de compra chica cara),
prueba histórica y proyecciones según `13` §5.3; marcas de costos y brokers en la foto de la IA (`13` §7);
comando `inversor costos` que imprime la tabla de costos por broker y clase.

**Cómo llenar el catálogo:** `13` §4.3. Cada valor con dirección, fecha y el texto exacto del cuadro en el
informe de la etapa. Lo que no se pudo leer queda `null` y va a "Preguntas para la persona".

**Cambios autorizados en el golden (y ninguno más):** campos de costos y rendimientos netos; compras afectadas por
la regla de compra chica cara; métricas de la prueba histórica por el costo nuevo. Con el catálogo configurado
como el costo genérico actual, el golden tiene que salir idéntico (propiedad 2 de `13` §6).

**Criterios de aceptación:**

- [ ] Las seis propiedades de `13` §6 pasan con 500 ejemplos cada una.
- [ ] Un ejemplo calculado a mano por broker y clase con datos, convertido en prueba.
- [ ] Ningún valor del catálogo sin fuente; ningún `s/d` convertido en número.
- [ ] La prueba de minimización de la IA confirma que no salen nombres de brokers ni montos de comisión.

**Revisión humana:** revisar el catálogo contra los cuadros oficiales que citó el agente y confirmar o corregir
cada valor; elegir tus brokers en `perfil_usuario.json` (la pantalla llega en E10).

**Prompt:**

```text
[prompt base]
Etapa E5b · Brokers, comisiones y rentabilidad neta. Seguí E5b de 12_etapas_y_prompts.md y
13_brokers_y_comisiones.md.
Atención:
- Ninguna comisión se escribe de memoria ni se copia de otro broker o de notas de prensa: solo del cuadro
  tarifario oficial, citado con dirección, fecha y texto. Si no lo podés leer, null y preguntás.
- La IA no calcula costos; recibe porcentajes y los nombres de brokers como marcas (13 §7).
- Solo podés cambiar el golden en lo que autoriza E5b; con el catálogo igual al costo genérico de hoy, el golden
  tiene que salir idéntico.
```

---

### E6 · API FastAPI, sesión y trabajos

**Objetivo:** reemplazar el servidor `http.server` por FastAPI con contrato, sesión segura, trabajos persistentes y
progreso en vivo.

**Leer antes:** `03` §8 a §10, `09` §4 y §5, `02` §5, y en `16`: D-04, D-06 a D-21, D-36, D-37; §2.1 a §2.5,
§2.7, §2.9 a §2.11 (migraciones 6 y 7); S-01 a S-03, S-11, S-12, S-15 y S-16.

**Entregables:** `fastapi` y `uvicorn`; `api/` con fábrica, dependencias, seguridad, errores `problem+json` con el
catálogo de códigos de `16` §2.2, rutas de `03` §9.2 que ya tienen caso de uso con los modelos de `16` §2; SSE
con `: ping` cada 15 s; trabajos (migración 6, `16` §2.11) y disparadores de historia (migración 7, con las
excepciones de `16` D-07 y D-08); auditoría encadenada; preferencias; `codigo/openapi.json` y
`scripts/exportar_openapi.py --verificar` (`16` D-04); registro JSON con redacción; mensajes del servidor en
voseo; cookie `inversor_sesion_<puerto>` (`16` D-36); **rutas de compatibilidad** (`api/rutas/legado.py`) para
que la interfaz y el escritorio actuales sigan funcionando: `/api/estado`, `/api/plan/paquete`, `/api/planes*`,
`/api/ia*`, `/api/salud`, `/api/progreso` (leyendo la tabla de trabajos), `/api/latido`, `/api/adios`,
`/api/abrir`, `/api/cerrar`, `/api/actualizar`, `/api/aprobar`, `/api/aporte`, `/api/simular`. **Todas exigen la
cookie nueva** (salvo `/api/salud`, que no devuelve nada privado) y `/api/sesion` deja de entregar el token
(`16` D-37, S-01 a S-03). El escritorio actual abre la URL con `#k=`; la interfaz vieja suma un bloque mínimo
que, antes de cualquier otro pedido, lee `#k=`, hace `POST /api/v1/sesion`, borra el fragmento con
`history.replaceState` y recién entonces arranca.

**Puerto de IA desde E6 (`16` D-21):** `aplicacion/puertos.py` define `PasarelaIA` (`15` §3) y
`adaptadores/ia/legado.py` implementa `PasarelaLegada`, que envuelve el `proveedores.py` actual (solo `generar`,
sin limitador ni caché). Los casos de uso hablan solo con el puerto; E8a cambia la implementación sin tocarlos.

**Comisiones propias:** la migración del perfil a `comisiones_persona` (`16` D-14), idempotente y con copia.

**También en E6 (pedido del 08/12/2026, `14`):** dos carriles de trabajos (`calculo` e `ia`); el paso `ia` sale de
la corrida y pasa a un trabajo `analisis_ia` encadenado, con el flujo de agentes actual sin cambios de contenido;
los ajustes de la IA quedan como variante (`14` §2); eventos con tipo, latidos cada 2 s y vigilante (`14` §4);
rutas de Actividad, variante y brokers/comisiones (`14` §8, `13` §9) con la tabla `comisiones_persona`; y en la
**interfaz actual**, la tarjeta de progreso con el paso, la última línea, "Último movimiento: hace N s" y "Ver
actividad", que abre una lista simple en vivo (todo con `esc`, `14` §7.1).

**Cambios autorizados en el golden:** solo en las corridas con IA simulada (grupo 8), que la cartera final pase a
ser la de reglas, el bloque `ia` salga de la corrida y los ajustes queden como variante en `analisis_ia`
(`16` D-06, D-20). El resto del golden, idéntico.

**Criterios de aceptación:**

- [ ] Todas las pruebas de `tests/seguridad/` de esta etapa (T1 a T8, T14, T17, T25) pasan.
- [ ] Pruebas de S-01 a S-03: sin cookie, `GET /api/sesion`, `/api/ia/preguntas`, `/api/estado` y el resto de
      las rutas viejas (salvo `/api/salud`) responden `401 sesion_requerida`; con cabecera `Host` correcta y sin
      cookie, tampoco se obtiene el token; ninguna respuesta contiene el token ni las preguntas de recuperación.
- [ ] Pedir un informe con IA con el carril `ia` ocupado responde `409 carril_ocupado` y no crea filas
      (`16` D-17); aprobar dos veces la misma corrida responde `409 ya_aprobada` (`16` D-08).
- [ ] `UPDATE corridas SET json = …` sobre una corrida con JSON distinto de `'{}'` falla por el disparador; el
      `guardar_corrida` actual (insertar `'{}'` y completar) sigue funcionando (`16` D-07).
- [ ] `aplicacion/` no importa `proveedores.py` ni ningún SDK de IA (contrato de import-linter).
- [ ] Golden de la API (`/api/estado`, `/api/plan/paquete`) idéntico por las rutas de compatibilidad.
- [ ] La interfaz actual funciona entera sobre el servidor nuevo (recorrido manual con capturas de cada pantalla).
- [ ] Cerrar el programa a mitad de un informe deja el trabajo `interrumpido` al volver a abrir.
- [ ] El OpenAPI exportado coincide con el del código.
- [ ] Con IA simulada lenta, el informe determinista se ve antes de que termine la IA, y nunca pasan más de 5 s
      sin un evento (prueba con reloj falso).
- [ ] Un paso detenido a propósito en la prueba termina marcado `colgado` con su motivo, y el trabajo sigue o
      cierra en orden.

**Prompt:**

```text
[prompt base]
Etapa E6 · API FastAPI, sesión y trabajos. Seguí E6 de 12_etapas_y_prompts.md, 03_backend.md §8 a §10 y
09_seguridad.md §4 y §5.
Atención:
- La interfaz y el escritorio actuales tienen que seguir funcionando sin cambios visibles: por eso existen las
  rutas de compatibilidad. Se borran en E10.
- Escribí una prueba por cada control de seguridad antes de implementarlo.
- Los disparadores de historia no pueden romper lo que el código actualiza hoy: revisá cada UPDATE existente.
- Sacar la IA de la corrida no cambia lo que la IA hace ni lo que se le manda: solo cuándo corre y dónde queda
  el resultado (14 §2). Las secciones y su origen en el flujo de hoy están en 16 §2.5.
- Hoy el servidor entrega el token de sesión y las preguntas de recuperación sin cookie (16 S-01 a S-03): las
  rutas viejas pasan a exigir la cookie nueva y la interfaz vieja hace el canje de #k=. Prueba primero.
- Los modelos, rutas y códigos de error salen de 16 §2; si te falta uno, pará y preguntá en vez de inventarlo.
- Comando de cierre: la fila E6 de 16 §5.
```

---

### E7a · Ventana nativa e instancia única

**Objetivo:** reemplazar Edge en modo aplicación por una ventana propia, sin latidos ni consola.

**Leer antes:** `10` §2, §3, §4 y §8 a §15, `09` §6, `11` §10.1, `16` §2.8 (`Salud`, `Instancia`) y S-15.

**Entregables:** `pywebview`; `nucleo/rutas.py` (`10` §4, en modo desarrollo); `escritorio/` con ventana y
pantalla de carga, instancia única (mutex por carpeta de datos + `instancia.json`), reemplazo de versión vieja
(comportamiento y pruebas de `test_reemplazo.py` conservados), ícono de ventana, barra de título oscura,
confirmación al cerrar con trabajo, tamaño y posición recordados, modo seguro tras tres caídas,
`/api/v1/app/mostrar`, `/api/v1/app/cierre`, `/api/v1/app/abrir-descargas`; lanzador de desarrollo
`software/Inversor.pyw` (`10` §13; la parte de interfaz se activa cuando exista `interfaz/`); eliminación de
`vigia.py` y del uso de Edge; íconos actuales copiados a `software/iconos/` (en git, porque `software/web/` se
reemplaza en E10). Los accesos del escritorio siguen apuntando al lanzador hasta E7b.

**Criterios de aceptación:**

- [ ] La lista de `11` §10.1, salvo los puntos marcados "Desde E7b", completa y con capturas.
- [ ] Las pruebas de reemplazo y de instancia única pasan entre procesos reales (sin ventana, con base temporal).
- [ ] Arranque ≤ 2,5 s medido. Ninguna consola en ningún momento.

**Revisión humana:** abrir desde el ícono, anclar a la barra de tareas, abrir dos veces, cerrar y ver en el
Administrador de tareas que no quedó nada corriendo.

**Prompt:**

```text
[prompt base]
Etapa E7a · Ventana nativa. Seguí E7a de 12_etapas_y_prompts.md y 10_escritorio.md.
Atención:
- Leé la documentación oficial vigente de pywebview para Windows (WebView2) antes de implementar: ícono de
  ventana, enlaces externos, carpeta de almacenamiento, contenido HTML inicial y evento de cierre. Citá lo que
  usaste.
- La ventana muestra la interfaz actual (todavía no existe la nueva): tiene que funcionar entera.
- Probá con la app real y adjuntá capturas de la barra de tareas y Alt+Tab.
```

---

### E7b · Instalador, actualizaciones y datos fuera del repositorio

**Objetivo:** que Inversor se instale, se actualice solo y se desinstale como un programa de primera línea, sin
terminal ni "servidor" a la vista. Desde acá, cada etapa le llega a la persona como una actualización.

**Leer antes:** `10` completo, `02` ADR-017 a ADR-020, `09` T19 a T22 y T26, `11` §10, `16` D-05, D-39, §2.8,
S-24 y riesgos R-3 y R-4.

**Antes de empezar (parar y pedir si falta):** SDK de .NET 8 o posterior en la computadora (hoy solo está el
runtime; lo instala la persona). Verificar primero, con una prueba chica, que `velopack` de Python acepte una
carpeta local como origen (`10` §7.1); si no, parar y preguntar.

**Entregables:** dependencias `velopack` y `pyinstaller` (grupo `empaquetado`) y `vpk` fijado en
`.config/dotnet-tools.json`; `empaquetado/` completo (`10` §5); `Rutas` con modo instalado (`%APPDATA%\Inversor`
para datos); `scripts/empaquetar.ps1`, `scripts/publicar.ps1`, `scripts/probar_actualizacion.ps1`,
`scripts/abrir_desarrollo.ps1`, `scripts/terceros.py`; `NOVEDADES.md` con `2.7.0`; `aplicacion/actualizaciones.py`
y `adaptadores/actualizaciones/` con las condiciones de `10` §7.3; protección de esquema; bienvenida con
importación de datos y reemplazo de accesos viejos (`10` §11.2 y §13); lista de saltos con "Generar informe del
mes"; "Borrar mis datos y claves"; rutas de `03` §9.2 para actualización, importación y borrado; versión mínima de
la bienvenida, del aviso de actualización y de Sistema → Actualizaciones en la **interfaz actual** (con `esc`;
E10 las reemplaza por el diseño de `08` §7.14 y §7.16); `publicaciones/`, `dist/` y `build/` en `.gitignore`.

**Criterios de aceptación:**

- [ ] `scripts/probar_actualizacion.ps1` completo en verde (`11` §10.2), pegado en el informe.
- [ ] La lista de `11` §10.1 completa, incluidos los puntos "Desde E7b", con capturas.
- [ ] Análisis de Defender sin hallazgos; instalador y paquete de diferencias con su tamaño en el informe.
- [ ] Ninguna prueba ni script del agente tocó `%APPDATA%\Inversor` ni la instalación real.

**Revisión humana:** unir la rama, correr `scripts/publicar.ps1`, instalar con `publicaciones\…Setup.exe`,
importar tus datos en la bienvenida, abrir desde Inicio y desde la barra de tareas, y desinstalar y reinstalar
para ver que los datos siguen.

**Prompt:**

```text
[prompt base]
Etapa E7b · Instalador y actualizaciones. Seguí E7b de 12_etapas_y_prompts.md y 10_escritorio.md.
Atención:
- Leé la documentación oficial vigente de Velopack (Python, vpk pack, hooks, canales, instalación silenciosa) y de
  PyInstaller antes de implementar. Citá lo que usaste. Si algo de 10 no se puede hacer con la versión fijada,
  pará y preguntá.
- Nunca instales sobre la instalación real ni toques %APPDATA%\Inversor: las pruebas usan InversorPrueba y
  carpetas temporales.
- No publiques en publicaciones/: eso lo hace la persona después de unir la rama.
- Prohibido apagar Defender, SmartScreen o Smart App Control, o agregar exclusiones.
```

---

### E8a · Secretos en Windows y pasarela de IA con varios proveedores

**Objetivo:** claves en el Administrador de credenciales (cifradas con DPAPI), una sola puerta de entrada a la IA
para Gemini, Claude, OpenAI, OpenRouter y modelos locales, con límites por nivel, reintentos, respaldo, caché,
telemetría, tope de gasto y defensas probadas.

**Leer antes:** `15` completo, `06` completo, `09` §7 y §9, T23 y T24, y en `16`: D-15, D-22 a D-30, D-38,
§2.6, §2.7, §2.11 (migración 8) y S-04 a S-14.

**Entregables:** `keyring`; adaptador `almacen_windows.py`; migración de `ia.bin` (`09` §7.2); PIN de la aplicación
(infraestructura; se usa en E13); `openai` y `google-genai`; **las 27 tareas de `15` §14**, en orden (contratos,
configuración `ia.json`, migración 8, limitador, errores, reintentos, cortacircuito, enrutador, pasarela, caché,
telemetría, cinco adaptadores, API e interfaz actual mínima); credenciales en el orden de `06` §7.1; tope mensual y
estimación (`06` §8) aplicados a todos los proveedores y respaldos; modelos Pydantic de cada herramienta; pruebas
de minimización e inyección; las rutas viejas de IA (`/api/ia`, `/api/ia/probar`, `/api/ia/borrar`,
`/api/ia/desbloquear`, `/api/ia/recuperar`, `/api/ia/preguntas`) siguen funcionando para la interfaz actual sobre
el almacén nuevo (desbloquear y recuperar pasan a significar "migrar").

**Criterios de aceptación:**

- [ ] Los de `15` §15, completos.
- [ ] Ninguna ruta, registro, telemetría ni error contiene una clave (prueba que busca las claves de ejemplo en
      todo).
- [ ] Migración probada con una `ia.bin` creada en la prueba con el código actual: con PIN, con respuestas, con
      PIN incorrecto (no borra nada).
- [ ] Con el tope en 0, la IA no se llama y el informe sale sin IA con el aviso.
- [ ] Prueba de inyección y de minimización en verde con los cinco proveedores.
- [ ] Cero llamadas reales a proveedores. Ningún límite ni precio escrito de memoria: `null` o con fuente.

**Revisión humana:** migrar tus claves con tu PIN; elegir en el panel de IA el nivel (gratuito o pago) y el modelo
económico de cada proveedor que uses y el orden de respaldo; "Probar conexión" con cada uno (no gasta cuota). Si
querés, una primera corrida real con IA (con costo): `inversor mensual --ia claude`.

**Prompt:**

```text
[prompt base]
Etapa E8a · Secretos y pasarela de IA. Seguí E8a de 12_etapas_y_prompts.md, 15_pasarela_ia.md (manda sobre 06 §3
y §7), 06_ia.md y 09_seguridad.md §7 y §9. Hacé las tareas de 15 §14 en orden, cada una con su prueba primero.
Atención:
- No hagas ninguna llamada real a Claude, OpenAI, Gemini ni OpenRouter, ni a un modelo local. Los nombres de
  modelos, cabeceras de cuota, formas de error y respuestas los tomás de la documentación oficial vigente de cada
  SDK o servicio y los citás en el informe.
- Los límites por minuto y por día y los precios no se escriben de memoria: null o con fuente citada.
- No cambies los modelos configurados en perfil.json; el modelo económico lo elige la persona.
- Ningún caso de uso llama a un SDK directo: todo pasa por PasarelaIA. Reintentos internos de los SDK apagados.
- La migración de ia.bin no puede borrar nada si algo falla.
```

---

### E8b · Análisis con IA rápido, por secciones y medido

**Objetivo:** que el análisis con IA tarde mucho menos sin perder calidad, se vea avanzar por secciones y se pueda
leer entero en la pantalla Informe.

**Leer antes:** `14` completo, `15` §5 y §9, `06` §2, §4 y §9, `16` D-18 a D-20, §2.5 y §2.11 (migración 9).

**Entregables:** grafo de tareas de IA en `aplicacion/ia.py` (`14` §3: explicación de planes desde el inicio,
redactor por secciones en paralelo, plazos por tarea); las medidas de `14` §5.1 (foto compacta, prefijo fijo
para la caché del proveedor, búsquedas una vez, reutilización por huella, salidas acotadas); migración 9
(huellas en `analisis_ia` y tabla `resultados_analistas`; `analisis_ia` y `secciones_ia` ya existen desde E6,
`16` D-06 y §2.11); versiones del análisis; rutas de `14` §8; comando `inversor evaluar-ia` (`14` §5.4) que
compara el flujo viejo y el nuevo con IA simulada (`--simulada`, gratis) y, solo con permiso escrito de la
persona, con IA real. Las medidas de `14` §5.3 (modelo económico, menos razonamiento) quedan
apagadas hasta que pasen esa evaluación.

**Cambios autorizados en el golden:** solo el texto y el orden de las secciones de IA en las corridas con IA
simulada. La cartera, los planes y todas las cifras no cambian.

**Criterios de aceptación:**

- [ ] Con IA simulada y latencias programadas (reloj falso), el tiempo total es el del camino más largo del grafo
      y no la suma de las tareas, y la primera señal llega en ≤ 2 s.
- [ ] La primera sección lista aparece antes de que termine la más lenta; una sección que falla no frena las demás.
- [ ] Volver a analizar sin cambios en los datos reutiliza el resultado anterior sin llamar a la IA.
- [ ] Ninguna cifra de una sección sin procedencia: el verificador de `06` §4 corre por sección.
- [ ] `inversor evaluar-ia` con IA simulada en verde; si la persona autorizó la corrida real, su resultado y su
      costo en el informe, con la regla de adopción de `14` §5.4.

**Revisión humana:** generar un informe y mirar en Actividad cómo avanza cada sección; leer el informe completo;
anotar los tiempos reales contra `14` §5.5; decidir si autorizás la evaluación con IA real (tiene costo).

**Prompt:**

```text
[prompt base]
Etapa E8b · Análisis con IA rápido y por secciones. Seguí E8b de 12_etapas_y_prompts.md y
14_informe_ia_y_actividad.md.
Atención:
- La velocidad no se gana bajando la calidad: no achiques el modelo de las tareas de razonamiento ni saques al
  verificador. Si una medida no pasa la evaluación de 14 §5.4, no se adopta.
- La evaluación con IA real tiene costo: sin el permiso escrito de la persona, solo con IA simulada.
- Todo pedido a la IA sale por PasarelaIA (15).
```

---

### E9 · Base de la interfaz nueva

**Objetivo:** el esqueleto completo de la interfaz nueva, sus componentes base y la infraestructura de pruebas.

**Leer antes:** `07` completo, `08` §1 a §6 y §10, `09` §5, `16` §2.1 y §2.2 (la interfaz decide por `codigo`).

**Entregables:** `interfaz/` con Vite, React 19, TypeScript estricto, ESLint, Prettier; tokens de `08` §2 en
`tokens.css` y `@theme`; componentes de `08` §6.1 con pruebas; marco de la ventana (barra lateral, cabecera,
frescura, pie); router con todas las rutas (pantallas provisorias que dicen "En construcción"); cliente generado de
OpenAPI; canje de sesión (`#k=`); preferencias y tema sin parpadeo; formato es-AR con la tabla compartida; catálogo
de textos y glosario; paleta de comandos; Playwright con servidor sintético; CSP en modo informe; construcción a
`software/web3/` servida solo con `INVERSOR_INTERFAZ=3`.

**Criterios de aceptación:**

- [ ] axe: 0 violaciones en el marco y en cada componente (página de muestra `/sistema/muestrario`, solo con
      `INVERSOR_DEPURAR=1`).
- [ ] Navegación completa por teclado del marco y la paleta de comandos.
- [ ] Paquete inicial ≤ 250 KB comprimido.
- [ ] Cero violaciones de CSP registradas en la batería e2e.
- [ ] Capturas del marco y del muestrario en claro y oscuro.

**Prompt:**

```text
[prompt base]
Etapa E9 · Base de la interfaz. Seguí E9 de 12_etapas_y_prompts.md, 07_frontend.md y 08_diseno_visual.md §1 a §6.
Atención:
- Los componentes de shadcn/ui se copian al repositorio y se adaptan a los tokens de 08 §2: ningún color, radio o
  sombra fuera de los tokens.
- La interfaz vieja sigue siendo la que ve la persona; la nueva solo se sirve con INVERSOR_INTERFAZ=3.
- Verificá los nombres de íconos de Lucide en la versión instalada.
```

---

### E10 · Pantallas nuevas y retiro de la interfaz vieja

**Objetivo:** todas las pantallas de `08` §7 en la interfaz nueva; se retira lo viejo.

**Leer antes:** `08` §5 a §9, `07` §4 a §6, `05` §8, `06` §10, `11` §6 y §7.

**Entregables:** las pantallas 7.1 a 7.12 y 7.14 a 7.19 con sus estados; panel Generar informe con estimación de
costo, opciones de recálculo (`14` §6.1) y la tarjeta de progreso (`14` §7.1) en vivo por SSE (incluye lo que era
la "etapa 11" del plan v2); **Informe del mes** (`14` §6) y **Actividad** (`14` §7) con `RegistroActividad`
virtualizado; **Costos y brokers** (`13` §8) y el paso "Tus brokers" de la bienvenida (`13` §3); editor de perfil
y asistente de primer uso; Sistema → IA con nivel, modelos, rutas de respaldo, estado y uso por proveedor (`15`
§9.2), incluida la migración de la bóveda; Sistema → Actualizaciones, Datos y Acerca de; aviso de actualización y
novedades; gráficos (`interfaz/src/graficos/`, portados de `graficos.js` y ajustados a `08` §8); exportaciones;
recálculo de planes contra la API; **borrado** de `software/web/` vieja, `motor.js` (su prueba se reemplaza por
pruebas de la API con los mismos casos), de las versiones mínimas de E6, E7b y E8a en la interfaz vieja, de las
rutas de compatibilidad y de `INVERSOR_INTERFAZ` (la nueva pasa a construirse en `software/web/` y entra en el
paquete de `empaquetado/`); textos unificados en voseo.

**Criterios de aceptación:**

- [ ] Recorridos e2e 1 a 11 y 14 a 17 de `11` §7 en verde.
- [ ] Actividad con 10.000 líneas se desplaza sin saltos (lista virtualizada) y nunca pasan más de 5 s sin una
      señal en la tarjeta de progreso mientras algo corre.
- [ ] axe: 0 violaciones en todas las pantallas.
- [ ] Recalcular un plan: ≤ 200 ms p95 de la tecla a la pantalla (medido en e2e).
- [ ] No queda código de la interfaz vieja ni rutas `/api/` sin `v1` (salvo `salud` si el lanzador la necesita).
- [ ] Toda cifra de mercado en pantalla tiene procedencia (prueba e2e que recorre las cifras de "Este mes").
- [ ] Capturas de cada pantalla en claro y oscuro.

**Revisión humana:** usar la app con tus datos durante un informe completo; revisar "Este mes", Informe del mes,
Actividad, Costos y brokers, planes y perfil.

**Prompt:**

```text
[prompt base]
Etapa E10 · Pantallas nuevas y retiro de la interfaz vieja. Seguí E10 de 12_etapas_y_prompts.md y
08_diseno_visual.md §5 a §9. Podés partirla en E10a y E10b (ver §1).
Atención:
- Cada pantalla con sus estados de carga, vacío y error, y cada gráfico con "Ver como tabla".
- Ninguna cifra sin procedencia. Ningún texto con tuteo: voseo en todo.
- Antes de borrar la interfaz vieja, compará pantalla por pantalla que no se perdió ninguna información que hoy
  se muestra; listá la comparación en el informe.
```

---

### E11 · Terminación visual, íconos, accesibilidad y regresión visual

**Objetivo:** pulir hasta el nivel de un producto terminado.

**Leer antes:** `08` completo, `11` §8 y §10.

**Entregables:** íconos de `08` §4.2 (mover y ampliar `herramientas/iconos.py` a `scripts/iconos.py`, que ya
dibuja los SVG con Edge sin dependencias) con la lámina de revisión; `scripts/validar_paleta.py` (`08` §8.4) en
la verificación; referencias de regresión visual de `11` §8; revisión de accesibilidad completa (teclado, Narrador
de Windows en las pantallas principales, zoom 200%, alto contraste de Windows, movimiento reducido); revisión de
textos contra `08` §5; hoja de impresión del informe; CSP con Trusted Types en modo obligatorio.

**Criterios de aceptación:**

- [ ] `validar_paleta.py` reproduce los valores documentados (≈ 11,8 y ≈ 10,1) y está en `verificar.ps1`.
- [ ] Lámina de íconos revisada (16 px legible, sin bordes borrosos).
- [ ] Prueba manual con Narrador documentada (qué se anunció en "Este mes" y en el progreso).
- [ ] CSP obligatoria sin violaciones.

**Prompt:**

```text
[prompt base]
Etapa E11 · Terminación visual. Seguí E11 de 12_etapas_y_prompts.md y todo 08_diseno_visual.md.
Atención:
- No cambies la paleta de datos: si el validador no reproduce los valores documentados, el error está en el
  validador; revisalo y explicá.
- Toda referencia visual nueva va con la captura en el informe.
```

---

### E12 · Cartera real

**Objetivo:** que el aporte compre lo que está por debajo del objetivo, con las tenencias reales.

**Leer antes:** `05` §9, `08` §7.13, `06` §5, `09` §9, `16` §2.11 (migración 10).

**Entregables:** carga manual e importación CSV con mapeo de columnas (migración 10); valuación con procedencia;
aporte con rebalanceo por flujo; interruptor de ventas (apagado); resultados a 1, 3, 6 y 12 meses; pantalla "Mi
cartera"; pruebas (incluida la de que las tenencias nunca llegan a la IA ni al registro).

**Criterios de aceptación:**

- [ ] Recorrido e2e 12 en verde con un CSV sintético.
- [ ] Propiedad: con tenencias, el aporte nunca aumenta el desvío de ninguna clase que ya estaba por encima.
- [ ] Ninguna tenencia aparece en pedidos a la IA (prueba).

**Prompt:**

```text
[prompt base]
Etapa E12 · Cartera real. Seguí E12 de 12_etapas_y_prompts.md y 05_motor_financiero.md §9.
Atención:
- No uses ni pidas archivos reales de la persona: el CSV de prueba es sintético. La persona probará con el suyo.
- Las tenencias son datos personales: nunca salen de la computadora ni van al registro.
```

---

### E13 · Órdenes a PPI (entorno de prueba)

**Requisito previo:** la persona confirma que tiene cuenta en PPI y credenciales del entorno de prueba, y lo dice
en el chat.

**Objetivo:** enviar órdenes una por una, con confirmación, primero en el entorno de prueba.

**Leer antes:** `09` §7.3 y §8 completo, `08` §7.13, `16` §2.11 (migración 11), §2.12 y S-17 a S-24.

**Entregables:** ADR con la API real de PPI (`09` §8.2); adaptador PPI y adaptador simulado; máquina de estados;
límites, horario, desvío de precio, idempotencia, consulta ante respuesta dudosa; PIN en real; auditoría;
pantalla Órdenes y diálogo de confirmación de `09` §8.4; migración 11; precios de PPI como fuente opcional
(`04` §2) si la persona lo aprueba.

**Criterios de aceptación:**

- [ ] Todas las pruebas de `09` §8.5 con el broker simulado.
- [ ] Recorrido e2e 13 en verde.
- [ ] No existe ningún camino de código que envíe más de una orden por confirmación (revisión y prueba).
- [ ] El entorno real no se puede activar sin PIN y sin una orden de prueba completa previa.
- [ ] Llamadas al entorno de prueba real: solo si la persona lo autorizó por escrito en el chat, y documentadas.

**Prompt:**

```text
[prompt base]
Etapa E13 · Órdenes a PPI en entorno de prueba. Seguí E13 de 12_etapas_y_prompts.md y 09_seguridad.md §8.
Atención:
- Primero leé la documentación oficial vigente de la API de PPI y escribí el ADR; mostralo y esperá aprobación
  antes de implementar el adaptador real.
- Nunca actives ni uses el entorno real. Nunca envíes una orden sin que la persona la confirme en la interfaz.
- Si algo del protocolo no se puede cumplir con la API real de PPI, pará y preguntá.
```

---

### E14 · Cierre: manual, firma opcional y versión 3.0.0

**Objetivo:** cerrar la versión 3.

**Leer antes:** `10` §7.5 y §12, `11` §10.

**Entregables:** manual de uso (`07_manual_de_uso.md`) reescrito para la versión 3, con capturas, que empieza por
"Instalar Inversor" y "Cómo se actualiza"; si la persona lo pide, firma del ejecutable y del instalador (`10` §12;
el certificado lo consigue la persona); `instrucciones/14_como_quedo_v3.md` (arquitectura final, diferencias con
este protocolo, pendientes); `ESTADO.md` final; `README.md` breve; `NOVEDADES.md` con `3.0.0`; lista completa de
`11` §10 y `scripts/probar_actualizacion.ps1` en verde sobre la versión final.

**Revisión humana:** publicar `3.0.0` con `scripts/publicar.ps1`; la app instalada se actualiza sola.

**Prompt:**

```text
[prompt base]
Etapa E14 · Cierre de la versión 3. Seguí E14 de 12_etapas_y_prompts.md.
Atención:
- El manual es para una persona no técnica: pasos numerados, capturas, sin jerga.
- En 14_como_quedo_v3.md listá con honestidad todo lo que no se hizo o se hizo distinto de este protocolo.
- No publiques: la versión 3.0.0 la publica la persona.
```

## 4. Contenido de `AGENTS.md` (lo crea E0)

```markdown
# Inversor

Sistema local de análisis y recomendación mensual de inversiones para una persona en Argentina.
Responder y escribir interfaz, documentación y mensajes en español rioplatense (voseo).

## Mapa

- `codigo/inversor/` motor y servidor (Python; dependencias en `pyproject.toml`, lista cerrada).
- `codigo/config/` perfil, universo, cronogramas de bonos y planes (JSON + esquemas).
- `codigo/tests/` pruebas sin red, sin IA real y sin datos de la persona.
- `interfaz/` interfaz en React + TypeScript (desde la etapa E9); se construye en `software/web/`.
- `software/` lanzador de desarrollo (`Inversor.pyw`) e íconos; `software/datos/` y `software/informes/` son datos
  de la persona (los de la versión anterior a E7b).
- `empaquetado/` ejecutable e instalador (PyInstaller + Velopack); `publicaciones/` versiones publicadas (no va a
  git); `%APPDATA%\Inversor\` datos de la persona en la app instalada (nunca se toca).
- `instrucciones/13_estado_del_arte/` protocolo de la versión 3 (leer `00_LEEME_PRIMERO.md` antes de trabajar).
  Instalador y actualizaciones: `10`. Brokers y comisiones: `13`. Informe con IA y Actividad: `14`. Pasarela de
  IA con varios proveedores, cuotas y respaldo: `15`. Decisiones cerradas, contratos de datos, blindajes de
  seguridad y comando de verificación de cada etapa: `16` (manda donde decide).
- `instrucciones/08_como_quedo_construido.md` y `12_planes_3_y_6_meses.md`: referencia de fórmulas.
- `ESTADO.md`: qué está hecho y qué falta.

## Comandos

- Verificación completa: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1` (rápida:
  agregar `-Rapido`). Comando propio de cada etapa: `16_auditoria_y_contratos.md` §5.
- Pruebas de Python: `uv run pytest`.
- Aplicación en desarrollo: `scripts/abrir_desarrollo.ps1` (o `uv run inversor app`).
- Informe sin descargar: `uv run inversor mensual --sin-bajar`.
- Ejecutable de prueba: `scripts/empaquetar.ps1`. Prueba de instalar y actualizar:
  `scripts/probar_actualizacion.ps1`. Publicar una versión: `scripts/publicar.ps1` (solo la persona).

## Reglas

- El código calcula y pone los límites; la IA solo explica y propone dentro de bandas que el código valida.
- Todo número sale de la base o de una fuente citada y viaja con su procedencia. Si falta un dato: "s/d", nunca
  un valor inventado.
- Una regla de inversión solo se usa si aprueba la prueba histórica; no se ajustan parámetros para que apruebe.
- Mismas entradas, mismo resultado; azar solo con semilla fija.
- Fechas en hora de Buenos Aires (`America/Argentina/Buenos_Aires`). Todo el SQL en `adaptadores/base/`.
- Nunca pisar ni borrar corridas, recomendaciones, planes, órdenes ni auditoría.
- Un fallo de una fuente no detiene la corrida; se usa el último dato guardado y se dice su fecha.
- No desactivar la verificación TLS. No poner datos personales en pedidos a servicios externos.
- A la IA solo van datos de mercado y porcentajes: nunca montos de la persona, tenencias ni datos que la
  identifiquen.
- No hacer llamadas pagas a la API de IA sin permiso: las pruebas usan clientes simulados.
- No enviar órdenes a ningún broker sin confirmación explícita por orden; PPI, primero en su entorno de prueba.
  Sin permiso, no llamar a PPI.
- Claves y secretos: solo en el Administrador de credenciales de Windows; nunca al navegador después de
  enviarlas, al registro, a los informes ni a la IA. Nunca pedir claves en el chat.
- `software/datos/` y `software/informes/` no se suben a git y no se usan en pruebas. `%APPDATA%\Inversor\` y la
  instalación real no se tocan nunca: las pruebas usan carpetas temporales e `InversorPrueba`.
- Nunca publicar una versión sin la persona. Nunca apagar Defender, SmartScreen o Smart App Control ni agregar
  exclusiones.
- Comisiones y límites de los proveedores de IA: nunca inventados; con fuente citada o `null` ("s/d").
- Todo pedido a la IA pasa por `PasarelaIA` (limitador, reintentos, respaldo, tope de gasto); ningún caso de uso
  llama a un SDK directo.
- Textos de la interfaz siempre escapados: prohibido `dangerouslySetInnerHTML` e `innerHTML`.
- Dependencias: solo las de las listas cerradas (`13_estado_del_arte/03_backend.md` §2 y `07_frontend.md` §2);
  otra exige un ADR aprobado.
- Trabajo por etapas en ramas `v3/eNN-...`, pruebas primero, `scripts/verificar.ps1` en verde, informe y parar.
  Nunca unir a `main` sin la persona.
```
