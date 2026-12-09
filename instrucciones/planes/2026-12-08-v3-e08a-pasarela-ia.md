# Plan E8a · Secretos en Windows y pasarela de IA multiproveedor

- **Rama:** `v3/e08a-pasarela-ia` (desde `main` `b21df5c`)
- **Especificación:** `15_pasarela_ia.md` (§1-§15), `06_ia.md`, `09_seguridad.md` (§7), `16_auditoria_y_contratos.md` (D-15, D-22..D-30, S-04..S-14, migración 8).

## Bloques
1. **B0:** Dependencias runtime (`keyring>=25`, `openai>=1.60,<3`, `google-genai>=1.0,<2`, `anthropic`), `pip-audit` limpio, `__version__ = "2.8.0"` y `NOVEDADES.md`.
2. **B1 · Almacén de Windows, migración `ia.bin`, PIN y Migración 8:**
   - `adaptadores/secretos/almacen_windows.py` (`WinVaultKeyring` explícito `D-38`, servicio `Inversor`, nombres `ia.<prov>`, `app.pin`, `ppi.*`, sin espacios/saltos, longitud `8..1000`, `S-09`, lectura sin caché global, limpieza total).
   - `aplicacion/seguridad_pin.py` (`scrypt(n=2**15, r=8, p=1)`, sal 16 bytes, `hmac.compare_digest`, bloqueo exponencial `30 s -> 15 min` sobre tabla `contadores_seguridad`, nunca en `preferencias` `S-06`, olvido con `"BORRAR"` `S-07`) y migración de `secretos/ia.bin` en solo lectura (`S-04`, `S-05`: verifica legibilidad DPAPI de preguntas antes de contar intentos, descifra sin reescribir, valida en `keyring`, borra solo tras `"BORRAR"`).
   - Migración 8 en `adaptadores/base/migraciones.py` (columnas nuevas de `llamadas_ia` con `respuesta` siempre `NULL` `D-09`, tablas `cuota_ia` y `cache_ia` `STRICT`) + repositorio (`telemetria_repo.py`).
   - Pruebas `test_migracion_boveda.py` + `seguridad/test_pin_y_boveda.py`.
3. **B2 · Contratos, configuración `ia.json` y núcleo de pasarela:**
   - Ampliar `aplicacion/modelos_ia.py` (`LimitesInformados`, `ReinicioDiario`, `EstadoProveedor`, `Estimacion`, `IntentoFallido`) y `config/modelos_ia.py` (`ConfigIA`, `ProveedorConfig`, `ModeloConfig`, `Precios`, `Limites`, `Ruta`, `Destino`, `PoliticaReintentos`, `Cortacircuito` + `codigo/config/ia.json` con fuentes citadas o `null` + migración desde `perfil.json -> ia` con copia).
   - `adaptadores/ia/pasarela/`: `errores.py`, `limitador.py` (RPM, TPM, RPD persistente en `cuota_ia`, concurrencia, espaciado mínimo, valores de arranque, reinicio configurable), `reintentos.py` (jitter completo sobre `Reloj`, `Retry-After` <= 90s), `circuito.py` (cerrado/abierto/semiabierto, 3 fallos, enfriamiento hasta 30m), `enrutador.py` (filtros §5 1..6, respaldo gratuito/pago, `sin_precio`, tope mensual), `cache.py` (deduplicación en vuelo + ventana memoria/`cache_ia`), `telemetria.py` (filas sin contenido `D-09`, agregados `24h`/`30d`), `pasarela.py` (`PasarelaIA` con `generar`, `transmitir` sin respaldo tras 1.er fragmento, `estado`, `estimar`, `probar` 10s throttle).
   - Pruebas en `codigo/tests/pasarela/` (limitador, esperas, circuito, cuota diaria, caché, deduplicación, tope, transmisión, telemetría).
4. **B3 · Adaptadores de los 5 proveedores + retiro HTTP propio en `aplicacion/ia.py`:**
   - `adaptadores/ia/proveedores/`: `simulado.py`, `gemini.py` (`google-genai`, cabecera `x-goog-api-key` nunca `?key=` `S-11`, `http_options`, clasificación 429/cuota/`RetryInfo`), `claude.py` (`anthropic`, `max_retries=0`, `BETA_RESPALDO` apagado `D-28`, `sesion_ant` `D-29`, `529` sobrecarga), `openai.py` (`openai`, Responses API, `store=False`, `max_retries=0`), `openrouter.py` (`openai` con `url_base` `https://`, `402` -> `CUOTA_AGOTADA`, cabecera genérica `Inversor`), `local.py` (`openai` con `url_base` solo `127.0.0.1`/`::1`/`localhost` `S-10`/`S-17`, timeout 2 s -> `sin_conexion`).
   - Migrar `aplicacion/ia.py` / `analisis_ia.py` a `PasarelaIA` pura (retirar HTTP propio y `ESPERAS = (5, 20, 45)` legado manteniendo golden en 0 diferencias).
   - Pruebas de formas de error, `url_base`, minimización e inyección para los 5 proveedores (`codigo/tests/seguridad/test_pasarela_seguridad.py`).
5. **B4 · API, OpenAPI, interfaz actual mínima, verificación y cierre E8a:**
   - Rutas nuevas (`15` §14 tarea 24, `16` §2.7, §2.9) y rutas compatibles de IA sobre el almacén nuevo + `--autoprueba` verificando `WinVaultKeyring`.
   - Exportar/verificar `codigo/openapi.json`, actualizar UI mínima en `software/web/`, correr `pytest codigo/tests/pasarela codigo/tests/seguridad codigo/tests/integracion/test_migracion_boveda.py` + `scripts\verificar.ps1`, informe E8a, `ESTADO.md`, `avance_v3.md`, y unir `--ff-only` a `main`.
