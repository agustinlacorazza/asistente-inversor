# 11 · Calidad y pruebas

## 1. Estrategia

| Tipo | Dónde | Herramienta | Qué asegura | Meta |
|---|---|---|---|---|
| Unidad | `codigo/tests/unidad/` | pytest | Fórmulas y funciones del dominio y núcleo | Cobertura ≥ 90% de líneas y ramas en `nucleo` y `dominio` |
| Propiedades | `codigo/tests/propiedades/` | Hypothesis | Invariantes (`05` §10) para entradas al azar | Todas las de `05` §10 |
| Caracterización | `codigo/tests/golden/` | pytest + instantáneas | Que reestructurar no cambia resultados | Ver §4 |
| Contrato de fuentes | `codigo/tests/contratos/` | pytest + respx (o el transporte simulado del cliente HTTP que fije el ADR de E0, `16` D-02) | Cada adaptador ante respuestas normales y raras | Los 7 casos de `04` §11 por fuente |
| Integración | `codigo/tests/integracion/` | pytest + cliente de pruebas de FastAPI | Base, migraciones, casos de uso, API | Cada ruta: éxito, validación, sesión, error, con los códigos de `16` §2.2 |
| Seguridad | `codigo/tests/seguridad/` | pytest | Cada control de `09` §4 | Una prueba por amenaza |
| Interfaz: unidad y componentes | `interfaz/src/**/*.test.tsx` | Vitest + Testing Library + MSW | Formato, componentes, pantallas en carga/vacío/error | ≥ 90% en `formato/` y `funciones/`; ≥ 70% en el resto |
| Extremo a extremo | `interfaz/pruebas/e2e/` | Playwright (Chromium) | Recorridos reales contra el servidor con base sintética | Los recorridos del §7 |
| Accesibilidad | `interfaz/pruebas/a11y/` | axe-core en Playwright | WCAG 2.2 AA automatizable | 0 violaciones |
| Regresión visual | `interfaz/pruebas/visual/` | `toHaveScreenshot` | Que el diseño no cambie sin querer | Pantallas del §8 |
| Rendimiento | `codigo/tests/rendimiento/` (marca `lento`) | pytest con tiempos | Presupuestos de `01` §7 | Con margen ×2 para máquinas lentas |
| Escritorio | Manual con capturas | Lista del §10.1 | Ventana, instancia única, ícono | En E7a, E7b, E11 y E14 |
| Empaquetado y actualización | `scripts/probar_actualizacion.ps1` | PowerShell + `Inversor.exe --autoprueba` | Instalar, actualizar conservando datos, desinstalar | §10.2, en E7b y en cada publicación |

## 2. Reglas para todas las pruebas

- **Sin red**: un `fixture` automático (en `conftest.py`) reemplaza `socket.socket.connect` y falla ante cualquier
  conexión que no sea a `127.0.0.1`. Las pruebas marcadas `red` lo desactivan y nunca corren en
  `verificar.ps1`.
- **Sin reloj real**: `time-machine` congela la fecha (por defecto 2026-12-08 15:00 en Buenos Aires).
- **Sin datos de la persona**: `INVERSOR_DATOS` y `INVERSOR_INFORMES` apuntan a carpetas temporales en cada
  prueba (como hoy en `tests/__init__.py`, que se conserva). Una prueba falla si algo intenta abrir
  `software/datos/` o `%APPDATA%\Inversor\` (los datos reales del modo instalado).
- **Sin IA ni broker reales**: clientes simulados.
- **Deterministas**: semillas fijas; nada de `sleep` mayor a 0,1 s; esperas por condición.
- **Rápidas**: la suite de Python sin `lento` en ≤ 120 s; cada prueba en ≤ 5 s salvo marca `lento`.
- **Pruebas inestables: cero tolerancia.** Una prueba que falla a veces se arregla o se borra en la misma etapa;
  nunca se reintenta automáticamente.

## 3. Datos sintéticos

`codigo/tests/datos_sinteticos/generar.py` (amplía el `base_de_prueba.py` actual) arma, con semilla fija, una base
con:

- 15 años de precios diarios para todo el universo (caminata aleatoria con volatilidades y correlaciones
  realistas por clase, un split, un salto falso de una sola rueda, huecos de feriados);
- dólar CCL, MEP y oficial con bandas; riesgo país; reservas; inflación mensual; REM; tasas;
- bonos del universo con sus cronogramas reales de `bonos.json` y precios coherentes con una TIR;
- letras con vencimientos futuros, cauciones, plazos fijos, fondos de las 4 categorías;
- una serie trampa para la prueba de rezago de publicación;
- feriados.

Se genera en ≤ 10 s y se guarda en caché de la sesión de pruebas. Lo usan las pruebas de integración, el golden
master y el servidor de e2e (`inversor app --base-sintetica --sin-ventana`).

## 4. Golden master (caracterización)

Se construye en E1, **antes** de mover código, y protege todas las etapas siguientes.

**Qué se congela** (con la base sintética y la fecha congelada):

1. `pipeline.mensual(actualizar=False, ia=False, guardar=True)` → el JSON completo de la corrida (sin campos de
   momento de ejecución ni rutas).
2. El paquete de planes y `calcular` para la grilla {largo plazo, moderado, alto} × {3, 6} × {aporte chico,
   normal, enorme} × {sin tope, tope ajustado}.
3. `proyecciones.simular` y `estres` para 3 repartos.
4. `backtest.correr` completo.
5. Métricas de renta fija de todos los bonos a 3 fechas.
6. El informe en Markdown y HTML (texto normalizado: sin fechas de generación).
7. Respuestas de la API actual para `/api/estado` y `/api/plan/paquete`.
8. `pipeline.mensual(actualizar=False, ia=True, guardar=True)` con el cliente simulado determinista de las
   pruebas actuales: la corrida con IA completa (ajustes, redacción, verificación). Es la referencia que E6 y E8b
   usan cuando cambian "las corridas con IA simulada" (`16` D-31).

**Cómo se compara:** `codigo/tests/golden/comparar.py` recorre ambos JSON; las cadenas y enteros deben ser
idénticos; los decimales, iguales con tolerancia relativa 1e-9 (absoluta 1e-12). Las diferencias se listan con su
ruta (`recomendacion.filas[3].peso`), valor viejo, nuevo y diferencia.

**Cómo se actualiza:** solo en una etapa que lo autorice, con `uv run pytest -m golden --actualizar-golden`, que
además escribe `diferencias_golden.md` para pegar en el informe de la etapa. Prohibido actualizar instantáneas
"para que pase" sin explicar cada diferencia.

**Prueba de que el golden sirve:** en E1, el agente cambia a propósito una fórmula (por ejemplo, la duración) en un
commit temporal, muestra que el golden falla con una diferencia clara, y revierte. La evidencia va al informe.

## 5. Cobertura

`pytest-cov` con mínimo global 80%, y 90% en `inversor.nucleo` e `inversor.dominio` (por paquete, con
`--cov-fail-under` y un chequeo propio por paquete). Vitest con umbrales del §1. La cobertura no reemplaza a las
pruebas de propiedades ni al golden.

## 6. Interfaz: pruebas de componentes

- MSW con manejadores que devuelven respuestas **tipadas** con el esquema generado (si el contrato cambia, las
  pruebas no compilan).
- Cada pantalla: estado de carga (esqueleto), vacío, error (con reintento) y con datos.
- Formato: la tabla de casos compartida con Python (`07` §7) pasa idéntica.
- Interacciones con `user-event` (teclado incluido), nunca disparando eventos a mano.

## 7. Recorridos de extremo a extremo

Servidor real con base sintética, fuentes simuladas (`INVERSOR_FUENTES=simuladas`), IA simulada
(`INVERSOR_IA=simulada`) y broker simulado. Chromium de Playwright (mismo motor que WebView2).

1. Primer uso: asistente completo → generar el primer informe → ver "Este mes".
2. Generar informe con progreso en vivo, cancelar a mitad, volver a generar.
3. Cambiar el aporte, el plan y el plazo → la lista de compras se recalcula; guardar el plan.
4. Ver la procedencia de una cifra con mouse y con teclado.
5. Ver un gráfico como tabla; cambiar el plazo; cambiar el tema.
6. Editar el perfil con un error (asignación que no suma 100), ver el error en el campo, corregir, guardar.
7. Agregar una clave de IA (proveedor simulado), probarla, borrarla; la clave nunca aparece en el DOM después de
   enviarla (se verifica).
8. Generar con IA simulada: bloque de IA visible con proveedor, costo y fuentes; texto inyectado mostrado como
   texto.
9. Navegar todas las pantallas solo con teclado y la paleta de comandos.
10. Historial: abrir una corrida anterior; exportar CSV.
11. Respaldo: hacer copia y restaurar.
12. (E12) Importar tenencias desde CSV con mapeo de columnas.
13. (E13) Orden en entorno de prueba simulado: previsualizar, confirmar, ver estados; intentar superar un límite.
14. Seguridad: la página sin cookie recibe 401; un pedido con `Origin` ajeno recibe 403; no hay violaciones de
    CSP en la consola.
15. Informe y actividad: generar con IA simulada lenta → el informe determinista se lee antes de que termine la
    IA; abrir Actividad desde la tarjeta de progreso, filtrar por paso, ver el latido; las secciones de IA
    aparecen una por una en Informe del mes; una sección que falla muestra "No se pudo generar" y las demás
    siguen (`14`).
16. Brokers y costos: elegir dos brokers en la bienvenida, marcar uno como principal, corregir una comisión
    propia en Costos y brokers → la lista de compras muestra el costo y el rendimiento neto cambia; un valor sin
    dato se ve como "s/d" (`13`).
17. Proveedor saturado: con la IA simulada devolviendo `429` de cuota en el preferido, el análisis termina con el
    respaldo, el aviso aparece una sola vez y Sistema → IA muestra el estado y los contadores (`15`).

## 8. Regresión visual

Capturas a 1280 × 820 y 1024 × 680, en claro y oscuro, densidad cómoda, de: Este mes (con datos, vacío, parcial),
panel Generar informe, progreso, Bonos, Planes, Proyecciones, Estrategias, Sistema → Perfil, Sistema → IA, diálogo
de confirmación de orden (E13). Umbral `maxDiffPixelRatio: 0.01`. Las referencias se guardan en git y se
actualizan solo a propósito, con la captura vieja y la nueva en el informe de la etapa.

## 9. `scripts/verificar.ps1`

Un solo comando que corre todo, en orden, se detiene en el primer fallo y termina con un resumen y código de
salida distinto de 0 si algo falló. Se invoca siempre así, desde la raíz del repositorio, para no depender de la
política de ejecución de la máquina (`16` D-05):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1
```

El comando propio de cada etapa (lo que demuestra que esa etapa quedó terminada) está en `16` §5.

```text
[ 1] uv sync --frozen
[ 2] ruff format --check · ruff check
[ 3] mypy
[ 4] lint-imports (límites de capas)
[ 5] pytest (sin `red`) con cobertura y umbrales
[ 6] pip-audit
[ 7] OpenAPI exportado = OpenAPI del código; tipos TS al día
[ 8] interfaz: npm ci --ignore-scripts · tsc --noEmit · eslint · prettier --check · vitest con cobertura
[ 9] interfaz: npm run build
[10] Playwright: e2e + accesibilidad + visual
[11] npm audit --omit=dev --audit-level=high
[12] validar_paleta.py
```

- Parámetro `-Rapido`: solo pasos 2 a 5 sin las pruebas `lento` (para el ciclo de desarrollo).
- Hypothesis con dos perfiles registrados en `codigo/tests/conftest.py`: `rapido` (50 ejemplos, el de `-Rapido`
  y el que se carga si no se elige otro) y `completo` (500 ejemplos, el de la corrida entera). Se eligen con la
  opción `--hypothesis-profile=<nombre>` del complemento de pytest de Hypothesis. Sin base de ejemplos guardada
  (`database=None`), para que el resultado no dependa de corridas anteriores.
- Los pasos que dependen de algo que todavía no existe (por ejemplo, la interfaz antes de E9) se saltean con el
  mensaje "omitido: todavía no existe `interfaz/`". Mientras exista la interfaz vieja, se corre `node --check`
  sobre `software/web/*.js` y la prueba actual del motor JS.
- El resumen final muestra tiempo por paso y cantidad de pruebas.

## 10. Escritorio, empaquetado y actualizaciones

### 10.1 Verificación manual (con capturas en el informe)

- [ ] Doble clic en el ícono: ventana con contenido en ≤ 2,5 s (medido con cronómetro del registro).
- [ ] Ícono correcto en la ventana, la barra de tareas y Alt+Tab; no se agrupa con Python ni con Edge.
- [ ] Anclar a la barra de tareas y abrir desde ahí.
- [ ] Segundo doble clic: trae la misma ventana al frente, no abre otra.
- [ ] Cambiar un archivo `.py` (rama de prueba, modo desarrollo) y abrir: reemplaza la instancia vieja.
- [ ] Cerrar con un informe generándose: pregunta; "Seguir esperando" no cierra.
- [ ] Tema oscuro: barra de título oscura, sin destello blanco al abrir.
- [ ] Enlace externo (fuente de la IA): se abre en el navegador del sistema.
- [ ] Exportar CSV: aparece en Descargas\Inversor y "Abrir carpeta" funciona.
- [ ] (Desde E7b) En ningún paso de instalar, abrir, actualizar, cerrar o desinstalar aparece una consola.
      Después de cerrar, el Administrador de tareas no muestra ningún proceso `Inversor.exe`.
- [ ] (Desde E7b) Inversor figura en Configuración → Aplicaciones → Aplicaciones instaladas con ícono y versión.
- [ ] (Desde E7b) Clic derecho sobre el ícono anclado: aparece "Generar informe del mes" y funciona.

### 10.2 Prueba automática de empaquetado (`scripts/probar_actualizacion.ps1`)

Nunca toca la instalación real ni los datos reales: usa `--packId InversorPrueba`, canal `prueba` en una carpeta
temporal, `INVERSOR_DATOS` en otra carpeta temporal y base sintética. Pasos:

1. Construir la versión `X.Y.Z-prueba.1` y empaquetarla en el canal temporal.
2. `Inversor.exe --autoprueba` sobre la carpeta construida: importa todos los módulos (incluidos `numpy`,
   `scipy`, los SDKs de IA y `keyring`), carga la zona horaria de Buenos Aires, encuentra los certificados de
   `certifi`, la interfaz (`web/index.html`), la configuración de ejemplo y `NOVEDADES.md`; arranca la API sin
   ventana, responde `/salud` y sale con 0 en ≤ 15 s.
3. Instalar en silencio el instalador de prueba en una carpeta temporal (opciones de instalación silenciosa y
   carpeta de destino del `Setup.exe` de Velopack; se verifican en su documentación).
4. Crear datos sintéticos en la carpeta de datos temporal (una corrida, un plan).
5. Construir `X.Y.Z-prueba.2` con una migración de prueba y publicarla en el mismo canal: tiene que generarse un
   paquete de diferencias.
6. Pedirle a la versión instalada que busque, descargue y aplique (modo sin ventana para pruebas). Verificar: la
   versión instalada es la 2; los datos siguen; la migración corrió; existe el respaldo
   `antes-de-actualizar-a-X.Y.Z-prueba.2`; la auditoría tiene `app.actualizada`.
7. Protección de esquema: abrir los datos de la versión 2 con el ejecutable de la versión 1 → no los abre y lo
   explica.
8. Desinstalar: la carpeta del programa y los accesos de prueba desaparecen; la carpeta de datos temporal
   sigue intacta.
9. Limpiar todo lo temporal (aunque falle un paso).

Corre en E7b, en `scripts/publicar.ps1` (paso de autoprueba; la prueba completa con `-Completa`) y en cualquier
etapa que cambie dependencias, migraciones o el empaquetado. No corre en `scripts/verificar.ps1` (tarda varios
minutos).

## 11. Revisión de código

Antes de dar una etapa por terminada, el agente revisa su propio cambio completo (`git diff main...`) buscando:
errores de lógica, casos borde (`None`, listas vacías, fechas de fin de mes, feriados), reglas de `AGENTS.md`,
secretos, SQL armado a mano, textos sin voseo, componentes sin estados de carga/vacío/error, y código muerto. Lo
que encuentre lo corrige o lo anota en el informe.
