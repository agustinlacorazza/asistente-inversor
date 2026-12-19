# Instrucciones para Sonnet · Inversor 7 (G22 a G28)

Pegá el bloque de abajo como primer mensaje de la sesión.

```
Contexto: proyecto Inversor en D:\trading (sistema local de análisis e inversión para una persona en Argentina).
Leé primero AGENTS.md (reglas, comandos y modo autónomo) y respondé en español rioplatense (voseo). La persona
prefiere que avances sin preguntarle; las decisiones que tomes van a instrucciones/planes/decisiones_autonomas.md
(siguen desde V5-92). Lo único que nunca hacés es publicar.

ESTADO (19/12/2026)
- main está en el commit que agregó instrucciones/planes/inversor7_fuentes_brokers_decidir_y_diseno.md, sin push
  (origin/main quedó en f774dd3). Versión 3.3.0 publicada localmente. En GitHub hay un borrador de release 3.3.0 que la persona
  completa a mano: no lo toques.
- main ya tiene el arreglo de la pestaña «Estudio» del Observatorio (no está en el instalador 3.3.0).
- scripts\verificar.ps1 dio 13/13 en el último commit de código.

QUÉ HACER
Implementar las etapas G22 a G28 del documento instrucciones/planes/inversor7_fuentes_brokers_decidir_y_diseno.md,
en ese orden. Leelo entero antes de tocar código: tiene los hallazgos comprobados (H1 a H9), el diseño de cada
cambio (A a E), la tabla de archivos y el criterio de cierre de cada etapa.

Resumen de prioridades:
1. G22: fuentes. La activación de fuentes propias se pierde al recargar (config/carga.py, cargar_fuentes_noticias
   no aplica `activas` a las propias). Validar que una dirección sea un feed al agregarla y ofrecer candidatos.
   Completar el catálogo con los feeds verificados y sacar los que no tienen feed.
2. G23: «Decidir hoy» tiene que comprar el reparto del plan del plazo elegido (hoy compra siempre la asignación
   estratégica; 3 y 6 meses son el mismo plan). Cambia el contrato Python/TS y los vectores de paridad.
3. G24: tarjeta «Ganancia esperada» en pesos y broker como primer paso, arrancando en el broker principal.
4. G25: tarifas de IOL, PPI y Bull bajadas en cada corrida (HTML), append-only, con validación y precedencia.
5. G26 y G27: design system v6 (escalas de 12 pasos en OKLCH, contraste, estados con ícono, cifras compactas,
   «Decidir hoy» en tres zonas, DS6 a DS13).
6. G28: versión 3.4.0, NOVEDADES.md, README y capturas regeneradas. No publicar.

REGLAS DE LA SESIÓN (además de AGENTS.md)
- No tocar software/datos/, software/informes/ ni %APPDATA%\Inversor\. No abrirlos ni leerlos. No pedir claves.
- IA y brokers solo con clientes simulados. E13 (órdenes a PPI) fuera de alcance.
- Sin dependencias fuera de las listas cerradas. Leer PDF necesita un ADR aprobado por la persona: sin eso, IEB y el
  PDF de Bull quedan en "s/d".
- Sin git push, sin --force, sin reset --hard. No tocar el release de GitHub.
- No modificar instrucciones/18_arquitectura_y_capas_v3.md, instrucciones/planes/handoff_claudecode_post_v4.md ni
  node_modules/.
- Las pruebas no usan red: los feeds y tarifarios se prueban con respuestas grabadas mínimas (solo el fragmento
  necesario, no páginas enteras).
- Pruebas primero; scripts\verificar.ps1 en verde antes de cada commit. Se corre desde PowerShell:
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1 (unos 8 min; en segundo plano).
- Archivos de dominio: máximo 400 líneas. DecidirHoy.tsx (1.045 líneas) y Observatorio.tsx conviene partirlos en
  carpetas al tocarlos.
- Ramas v5/gNN-nombre; unir a main solo con git merge --ff-only cuando verificar esté en verde y esté documentado.
- Commits terminan con la línea Co-Authored-By que indique el sistema.

TRUCOS QUE YA COSTARON TIEMPO
- Después de verificar queda ruido: git checkout -- interfaz/tsconfig.tsbuildinfo interfaz/src/textos/__claves__.json
  codigo/tests/golden/instantaneas/06_informes_texto.json instrucciones/planes/capturas_e9 instrucciones/planes/capturas_e10
- software/web/ (interfaz compilada) está versionado: después de verificar, git add -A software/web y commit aparte
  ("Reconstruir la interfaz compilada"). Ojo: el servidor de pruebas de Playwright sirve software/web, así que una
  pantalla nueva no aparece en las capturas hasta hacer npm run build en interfaz/.
- Golden: solo con uv run pytest codigo/tests/golden -q --actualizar-golden, revisando
  codigo/tests/golden/diferencias_golden.md y anotando en decisiones_autonomas.md.
- Capturas visuales: cd interfaz; npx playwright test --project=visual --update-snapshots, solo si el cambio es
  intencional. Capturas del README: CAPTURAS_README=1 npx playwright test --project=readme (usa
  servidor_prueba.py --sembrado --con-estudio y e2e/estudio_demo.py).
- Si cambia la API: uv run python scripts/exportar_openapi.py, luego npm run openapi:tipos en interfaz y
  npx prettier --write src/api/esquema.d.ts.
- Si cambia el motor de TypeScript o el contrato: uv run python scripts/exportar_vectores_motor.py y
  npx vitest run src/motor.
- Prettier revisa src/**/*.{ts,tsx,css} y e2e/**/*.ts: formateá los spec nuevos antes de verificar.
- La prueba de propiedades codigo/tests/propiedades/test_aporte.py puede fallar por el chequeo de velocidad de
  Hypothesis bajo carga. Si pasa al correrla sola, es ruido. No la aflojes.
- Para probar una ruta con el entorno aislado, los fixtures entorno_api están dentro del módulo de prueba
  (tests/integracion/api/test_api_observatorio.py), no en conftest.

PRIMER PASO
Corré git status y git log --oneline -5, leé el documento de Inversor 7 entero y la sección «Cierre» de
instrucciones/planes/avance_v5.md, y arrancá por G22 sin preguntar.
```

## Notas para la persona

- Si querés una 3.3.1 solo con el arreglo de «Estudio» antes de todo esto, decilo al empezar. Sonnet no publica.
- El borrador del release 3.3.0 en GitHub espera que le adjuntes `D:\trading\instalador\Inversor-3.3.0-Setup.exe` y lo
  publiques.
