# Instrucciones para Sonnet · Inversor 7 (G22 a G28, publicación y GitHub)

Pegá el bloque de abajo como primer mensaje de una sesión nueva en `D:\trading`. Está pensado para que corra solo, de
punta a punta, sin preguntar.

```
Contexto: proyecto Inversor en D:\trading (sistema local de análisis e inversión para una persona en Argentina).
Leé primero AGENTS.md (reglas, comandos y modo autónomo) y respondé en español rioplatense (voseo). La persona no va a
estar: avanzá sin preguntar nada. Las decisiones que tomes van a instrucciones/planes/decisiones_autonomas.md (siguen
desde V5-94).

QUÉ HACER
Implementar las etapas G22 a G28 de instrucciones/planes/inversor7_fuentes_brokers_decidir_y_diseno.md, en ese orden,
y al final publicar la 3.4.0, subirla a GitHub y crear el release. Leé el documento entero antes de tocar código:
tiene los hallazgos comprobados (H1 a H10), el diseño de cada cambio (A a F), la tabla de archivos y el criterio de
cierre de cada etapa. Leé también instrucciones/planes/autorizacion_inversor7.md: es la autorización escrita de la
persona para publicar, hacer push y crear el release en esta tanda, con sus condiciones.

Orden y contenido:
1. G22 fuentes: la activación de fuentes propias se pierde al recargar (config/carga.py, cargar_fuentes_noticias no
   aplica `activas` a las propias); validar que una dirección sea un feed y ofrecer candidatos; catálogo con los
   feeds verificados; BEA y EIA; pantalla de fuentes agrupada y con estados con ícono.
2. G23 «Decidir hoy» por plazo: comprar el reparto del plan del plazo y riesgo elegidos (hoy compra siempre la
   asignación estratégica, y 3 y 6 meses son el mismo plan). Cambia el contrato Python/TS y los vectores de paridad.
3. G24: tarjeta «Ganancia esperada» en pesos; brokers como primer paso con un multiselector («Todos» o los que elija
   la persona) que usa el más barato y compara; la ventana de progreso de abajo a la derecha con botón de cierre y
   cierre solo al terminar bien.
4. G25 tarifas de IOL, PPI y Bull bajadas en cada corrida (HTML), append-only, con validación y precedencia.
5. G26 y G27 design system v6 y pantallas.
6. G28: versión 3.4.0, NOVEDADES.md, README y capturas, y después la publicación (abajo).

CÓMO TRABAJAR CADA ETAPA
- Rama v5/gNN-nombre desde main. Pruebas primero. Commits chicos.
- scripts\verificar.ps1 completo en verde antes de unir. Se corre desde PowerShell:
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1 (unos 8 min; en segundo plano).
- Informe de la etapa en instrucciones/planes/avance_v5.md y decisiones en decisiones_autonomas.md, commiteados.
- Unir a main con git merge --ff-only y seguir con la siguiente sin pedir confirmación.
- Si una verificación sigue en rojo después de 3 intentos serios distintos, o un cambio exige romper una regla:
  documentalo en avance_v5.md, commiteá en la rama sin unir, NO publiques, NO hagas push y pará.

PUBLICACIÓN (solo al terminar G28, con todo unido a main y verificar en verde)
1. git status --porcelain tiene que estar vacío. Los archivos ajenos sin seguimiento ya están en .git/info/exclude.
   Si aparece otro, sumalo ahí (es local) sin tocarlo.
2. Revisá que no viaje nada sensible: git grep de claves (AIza, sk-, sk-ant-, ghp_, PRIVATE KEY) fuera de los valores
   de prueba de codigo/tests, y que no haya archivos de software/datos, software/informes, .db ni .env en git ls-files.
3. powershell -NoProfile -ExecutionPolicy Bypass -File scripts\publicar.ps1 (corre verificar, empaqueta y genera la
   3.4.0 en publicaciones\; tarda 15 a 20 min, en segundo plano). Tiene que terminar con «PUBLICACIÓN COMPLETA».
4. Dejá publicaciones\ solo con la 3.4.0: mové (no borres) los archivos Inversor-3.3.0-* a
   D:\trading\publicaciones_anteriores\. Copiá publicaciones\Inversor-estable-Setup.exe a
   D:\trading\instalador\Inversor-3.4.0-Setup.exe.
5. Notas del release: escribilas en D:\trading\instalador\NOTAS_3.4.0.md a partir de la sección 3.4.0 de
   NOVEDADES.md, en el mismo tono que instalador\NOTAS_3.3.0.md (claro, sin adjetivos de folleto ni emojis) y con una
   sección «Para tener en cuenta» con lo que no se pudo comprobar. Los enlaces, absolutos a
   https://github.com/agustinlacorazza/asistente-inversor/blob/main/...
6. git tag -a v3.4.0 -m "Inversor 3.4.0" sobre el commit publicado; git push origin main; git push origin v3.4.0.
   Nunca --force. Si el push de main no es avance rápido, pará y documentalo.
7. gh está en C:\Program Files\GitHub CLI\gh.exe y ya tiene sesión. Si la consola no lo encuentra, refrescá el PATH:
   $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")
   Comprobá con gh auth status. Después:
   gh release create v3.4.0 "D:\trading\publicaciones\Inversor-estable-Setup.exe" --repo agustinlacorazza/asistente-inversor --title "Inversor 3.4.0" --notes-file "D:\trading\instalador\NOTAS_3.4.0.md" --latest
   No toques otros releases, incluido el borrador de la 3.3.0.
8. Comprobá con gh release view v3.4.0 --repo agustinlacorazza/asistente-inversor que el instalador esté adjunto y
   que el enlace del README (releases/latest) lleve a la 3.4.0.
9. Anotá en avance_v5.md y en ESTADO.md qué se publicó, el commit, el tag y la URL del release, commiteá y subí ese
   último commit con git push origin main.

REGLAS DE LA SESIÓN (además de AGENTS.md; donde choquen con la publicación, manda autorizacion_inversor7.md)
- No tocar software/datos/, software/informes/ ni %APPDATA%\Inversor\. No abrirlos ni leerlos. No pedir claves.
- IA y brokers solo con clientes simulados. E13 (órdenes a PPI) fuera de alcance.
- Sin dependencias fuera de las listas cerradas. Leer PDF necesita un ADR aprobado por la persona: sin eso, IEB y el
  PDF de Bull quedan en "s/d".
- Sin --force, sin reset --hard, sin reescribir historia. Push solo en el paso de publicación.
- No modificar instrucciones/18_arquitectura_y_capas_v3.md, instrucciones/planes/handoff_claudecode_post_v4.md ni
  node_modules/.
- Las pruebas no usan red: feeds y tarifarios se prueban con respuestas grabadas mínimas (solo el fragmento necesario).
- Archivos de dominio: máximo 400 líneas. DecidirHoy.tsx (1.045 líneas) y Observatorio.tsx conviene partirlos en
  carpetas al tocarlos.
- Commits terminan con la línea Co-Authored-By que indique el sistema.
- No apagues la PC ni cierres procesos que no iniciaste.

TRUCOS QUE YA COSTARON TIEMPO
- Después de verificar queda ruido: git checkout -- interfaz/tsconfig.tsbuildinfo interfaz/src/textos/__claves__.json
  codigo/tests/golden/instantaneas/06_informes_texto.json instrucciones/planes/capturas_e9 instrucciones/planes/capturas_e10
- software/web/ (interfaz compilada) está versionado: después de verificar, git add -A software/web y commit aparte
  ("Reconstruir la interfaz compilada"). El servidor de pruebas de Playwright sirve software/web: una pantalla nueva
  no aparece en capturas hasta hacer npm run build en interfaz/.
- Golden: solo con uv run pytest codigo/tests/golden -q --actualizar-golden, revisando
  codigo/tests/golden/diferencias_golden.md y anotando en decisiones_autonomas.md.
- Capturas visuales: cd interfaz; npx playwright test --project=visual --update-snapshots, solo si el cambio es
  intencional. Capturas del README: CAPTURAS_README=1 npx playwright test --project=readme (usa
  servidor_prueba.py --sembrado --con-estudio y e2e/estudio_demo.py). Mirá cada captura antes de commitearla.
- Si cambia la API: uv run python scripts/exportar_openapi.py, luego npm run openapi:tipos en interfaz y
  npx prettier --write src/api/esquema.d.ts.
- Si cambia el motor de TypeScript o el contrato: uv run python scripts/exportar_vectores_motor.py y
  npx vitest run src/motor.
- Prettier revisa src/**/*.{ts,tsx,css} y e2e/**/*.ts: formateá los archivos nuevos antes de verificar.
- codigo/tests/propiedades/test_aporte.py puede fallar por el chequeo de velocidad de Hypothesis bajo carga. Si pasa
  al correrla sola, es ruido: repetí la verificación. No la aflojes.
- Los fixtures entorno_api están dentro de tests/integracion/api/test_api_observatorio.py, no en conftest.
- publicar.ps1 aborta si la versión ya existe en publicaciones\ ("nunca se pisa") y si la primera sección de
  NOVEDADES.md no es la versión de inversor/__init__.py.

PRIMER PASO
Corré git status y git log --oneline -5, leé el documento de Inversor 7 entero, autorizacion_inversor7.md y la
sección «Cierre» de instrucciones/planes/avance_v5.md, y arrancá por G22 sin preguntar. Al terminar todo, el último
mensaje dice qué se hizo, qué no se pudo comprobar y la URL del release.
```
