# Informe final · Inversor 3 (`3.0.8`)

**Estado:** Terminado, actualizado con parches `3.0.1` a `3.0.8`, y publicado en `D:\trading\publicaciones\Inversor-estable-Setup.exe`.  
**Orden ejecutado:** `E0, E1, E2, E3, E4, E5, E5b, E6, E7a, E7b, E8a, E8b, E9, E10, E11, E12, E14` (**E13 excluida**).

---

## 1. Qué quedó hecho

1. **Base sólida, configuración tipada y motor financiero (`E0`–`E5b`)**
   - Respaldo inicial en `D:\respaldo_inversor_20261208-1836`, sin tocar `software/datos/`, `software/informes/` ni `%APPDATA%\Inversor\`.
   - Código separado en 7 capas (`nucleo`, `config`, `dominio`, `aplicacion`, `adaptadores`, `api`, `escritorio`) validado automáticamente con `import-linter`, `mypy --strict`, `ruff` y reglas de tamaño de dominio (`<= 400` líneas).
   - Dinero exacto en `Decimal`, fechas de Buenos Aires (`tzdata`), cliente HTTP único (`httpx2`), caché fechada en SQLite (`STRICT`) con controles de calidad y rezagos de publicación.
   - Simulación vectorizada (`numpy`/Politis-Romano, calibrada fuera de muestra), renta fija con `scipy`, reglas con ajuste estadístico de Holm, pruebas de propiedades Hypothesis (`500` ejemplos) y catálogo de costos/brokers (`Balanz`, `Cocos`, `IOL`, `Bull`, `PPI`, `IEB`) sin valores inventados.

2. **Servidor local seguro, aplicación de escritorio e instalador (`E6`–`E7b`)**
   - API FastAPI en `127.0.0.1` con canje único de arranque `#k=` → cookie `HttpOnly; SameSite=Strict`, protección CSRF, límites de cuerpo, registros redactados, auditoría encadenada SHA-256 e historia protegida contra borrados/modificaciones en SQLite.
   - Ventana nativa WebView2 (`pywebview`), instancia única con mutex de Windows, modo seguro ante cierres anómalos y `--autoprueba` en `1,54 s`.
   - Empaquetado PyInstaller + instalador/actualizaciones diferenciales Velopack (`vpk 1.2.161`) probadas en entorno aislado (`3.0.0-prueba.1 → 3.0.0-prueba.2`) con respaldo previo automático y protección ante bases de versiones más nuevas.

3. **Pasarela de IA multiproveedor paralela y segura (`E8a`–`E8b`)**
   - Almacenamiento de claves en el **Administrador de credenciales de Windows** (`WinVaultKeyring` + DPAPI), PIN opcional con `scrypt` y migración de bóveda anterior en solo lectura.
   - Enrutamiento unificado entre Gemini, Claude, OpenAI, OpenRouter y modelos locales (Ollama / LM Studio) con límites, respaldo automático, caché, tope mensual en dólares, telemetría 24h/30d y ejecución en paralelo por secciones (incluida **Costos**).
   - Evaluador objetivo `inversor evaluar-ia --simulada` (`10/10` casos aprobados).

4. **Interfaz nueva React 19 + TypeScript y terminación visual (`E9`–`E11`)**
   - Panel nuevo completo en `interfaz/` (compilado en `software/web/`), retirando por completo `motor.js`, `legado.py` y los archivos anteriores.
   - Modo claro y oscuro, paleta validada en OKLab para daltonismo (`scripts/validar_paleta.py`), gráficos interactivos D3 con **Ver como tabla**, exportación CSV con BOM para Excel en español, hoja de impresión `@media print`, paleta de comandos (`Ctrl+K`) y accesibilidad WCAG 2.2 AA comprobada con `axe-core`.
   - Íconos refinados en `scripts/iconos.py` (`.ico` de 10 tamaños, glifo monocromo, `inversor-maskable-512.png`, `empaquetado/instalador.png` y lámina `iconos-revision.png`), CSP estricta con Trusted Types obligatorio y `20` instantáneas de regresión visual (`visual.spec.ts`).

5. **Cartera real, importación CSV y rebalanceo por flujo (`E12`)**
   - Migración `10` (`tenencias` ampliada, `importaciones_tenencias` con huella SHA-256 sin guardar nombres de archivo ni datos de titular/cuenta, `mapeos_importacion`).
   - Carga manual y asistente CSV de 3 pasos con detección de separador y descarte automático de columnas personales.
   - Valuación con procedencia (señalando instrumentos fuera del universo sin análisis), gráfico divergente en `pp`, **Aporte inteligente** con interruptor **Rebalancear también vendiendo** (apagado por defecto) y resultados históricos a 1, 3, 6 y 12 meses.
   - Verificado con Hypothesis (`500` ejemplos) que el aporte nunca aumenta el desvío de clases sobreponderadas, y verificado en prueba de seguridad que tenencias/montos nunca salen hacia la IA ni a registros.

6. **Documentación y publicación `3.0.0` + parches `3.0.1` a `3.0.8` (`E14`)**
   - Manual de uso en [`instrucciones/07_manual_de_uso.md`](../07_manual_de_uso.md), documento técnico en [`instrucciones/14_como_quedo_v3.md`](../14_como_quedo_v3.md), `NOVEDADES.md`, `README.md` y `ESTADO.md` actualizados a `3.0.8`.
   - Publicado con `scripts\publicar.ps1` (incluyendo paquetes delta) e instalado en `%LOCALAPPDATA%\Inversor\current\Inversor.exe` (`ExitCode = 0`), sin completar la bienvenida ni tocar datos reales.
   - El parche `3.0.1` corrigió la pantalla negra al iniciar una corrida/análisis con IA (causa raíz: `TarjetaProgreso` usaba `<Link>` fuera de `RouterProvider` al lanzarse un trabajo) y sumó seguimiento encadenado a la IA, reconexión ante trabajos en curso y `LimiteErrores`.
   - El parche `3.0.2` blindó `GET /api/v1/informes/ultimo` ante corridas vacías (`{}`), fechas legadas, listas nulas o `NaN`/`Inf`; agregó la vista en vivo **Sistema → Registros** respaldada por `GET /api/v1/sistema/registros` con redacción automática; y pasó la interfaz visible de enfoque mensual a ejecución a demanda (**Resumen actual**, **Informe completo**, **Generar informe a demanda**).
   - El parche `3.0.3` corrigió la aparición de errores en pantallas sin datos tratando `404 no_encontrado`/`sin_informe` como estado vacío en `useUltimoInforme()`, **Resumen actual** y **Planes**, agregó manejo HTTP `422` para `ErrorConfiguracion`, toleró BOM/JSON inválido en `comisiones_repo.migrar_desde_perfil`, aplicó `a_fecha_segura` en `listar_informes`/`analisis` y toleró paquetes de planes sin `huella`.
   - El parche `3.0.4` corrigió la ejecución real de Gemini (`GoogleSearch` separado de `response_mime_type="application/json"`, `ThinkingConfig` solo en `gemini-3`/`4`, autoajuste y recuperación `404` hacia modelos reales, logs detallados en `inversor.ia` y motivo real en `ErrorIA`) y quitó el spinner giratorio infinito de pasos interactivos en **Importar CSV** y **Bienvenida**.
   - El parche `3.0.5` cargó precios oficiales de Google AI en `codigo/config/ia.json` para los modelos Gemini en `paid_tier`, priorizó `gemini-2.5-flash` en `listar_modelos()` con tope `[:30]`, registró el detalle de `motivos_descarte` en `PasarelaUnificada` y priorizó el proveedor pedido en `crear_pasarela_ia` propagando el modelo efectivo a `Sesion`.
   - El parche `3.0.6` automatizó la carga de modelos en `IaTab.tsx` (`GET /api/v1/ia/proveedores/{proveedor}/modelos`) y combinó modelos en vivo con los del catálogo de `ia.json`.
   - El parche `3.0.7` corrigió `exceptions must derive from BaseException` en los 5 adaptadores (`ExcepcionLLM`) y `probar(generar=True)`, sumó descubrimiento y persistencia automática de modelos vigentes con precios citados de Google AI en `codigo/config/ia.json` + botón **Actualizar modelos**, y habilitó la captura completa de errores HTTP/IA/frontend (`POST /api/v1/sistema/registros/cliente`) ordenada cronológicamente en **Sistema → Registros**.
   - El parche `3.0.8` resolvió el corte por `MAX_TOKENS` en Gemini `2.5`/`3.x`/`4` (`max_output_tokens >= 16384/24576`, `thinking_level` `LOW`/`MEDIUM`, reintento con doble tope y log detallado de tokens de pensamiento) y agregó el motivo de fallo y enlace directo a **Registros técnicos** desde **Actividad**.

---

## 2. Qué no se hizo

- **E13 (órdenes a PPI):** quedó excluida explícitamente según tu instrucción (`AGENTS.md` §"Modo autónomo"). Inversor 3 no envía órdenes a ningún broker ni tiene código de conexión con brokers.
- **Llamadas reales a APIs de IA o envío a repositorios remotos (`git push`):** todas las pruebas corrieron con clientes simulados y en commits locales sobre `main`.
- **Firma digital con certificado (`10` §12):** opcional y sin certificado provisto (Smart App Control estaba apagado en el equipo).
- **Edición o lectura de tus datos reales (`software/datos/`, `software/informes/`, `%APPDATA%\Inversor\`):** nunca se abrieron ni modificaron.

---

## 3. Qué decisiones se tomaron en modo autónomo

Todas están detalladas con motivo y forma de revertir en [`decisiones_autonomas.md`](decisiones_autonomas.md):
- Uso de `httpx2` (`ADR-001`) y separación de límites de arquitectura `import-linter` / `mypy`.
- Catálogo `comisiones.json` e `ia.json` con IVA 21% citado por ley y tarifas/precios pagados en `null` (`"s/d"`) donde faltaba fuente verificable sin sesión o red.
- Manejo en `scripts/empaquetar.ps1` para usar Defender cuando está activo y advertir cuando Bitdefender lo reemplaza.
- Política `default` estricta en `interfaz/src/main.tsx` para permitir únicamente el `<style>` estático interno de `@radix-ui/react-select` bajo `require-trusted-types-for 'script'; trusted-types default`.
- Reglas del validador de paleta `scripts/validar_paleta.py` preservando intacta la paleta de `08_diseno_visual.md` §2.3.

---

## 4. Qué te queda pendiente

1. **Abrir Inversor `3.0.0`** desde el acceso directo recién instalado en tu Escritorio / Menú Inicio, completar la **Bienvenida** e importar (si querés) tu carpeta anterior de datos por copia segura.
2. **Cargar tus claves reales de IA** en **Sistema → Configuración → IA** y validar una conexión real (o Ollama/LM Studio local).
3. **Confirmar comisiones propias** de tus brokers en **Costos y brokers**, revisar las tarifas en `codigo/config/comisiones.json` y, si operás con un broker, cargar referencias reales de bonos en `referencias_broker.json` o probar el importador CSV de 3 pasos con un archivo real en **Mi cartera**.
4. **Revisión visual/accesibilidad en Windows:** confirmar con **Narrador**, zoom al `200%`, **Alto contraste** y correr un análisis opcional de **Bitdefender** sobre `%LOCALAPPDATA%\Inversor` o `publicaciones\Inversor-estable-Setup.exe`.
