# Plan E7b · Instalador, actualizaciones y datos fuera del repositorio

- **Rama:** `v3/e07b-empaquetado-velopack` (desde `main` `f7de34f`)
- **Prueba previa R-3:** verificado con `velopack==1.2.161` y `vpk 1.2.161` (`--runtime win-x64`) que `velopack.UpdateManager(carpeta_local)` detecta y descarga paquetes `.nupkg` desde una carpeta local sin internet.

## Pasos
1. **B0:** Fijar `velopack==1.2.161`, grupo `empaquetado` (`pyinstaller>=6.10`, `keyring>=25`, `anthropic>=2`), `.config/dotnet-tools.json` (`vpk 1.2.161`), contrato `import-linter` prohibiendo `velopack`/`pyinstaller` en `aplicacion`, subir `__version__ = "2.7.0"` y crear `NOVEDADES.md`.
2. **B1:** Protección de esquema futuro (`ErrorEsquemaFuturo`), `PuertoActualizaciones` + `aplicacion/actualizaciones.py` + `aplicacion/importacion.py`, adaptador `adaptadores/actualizaciones/velopack_adaptador.py`, `empaquetado/actualizaciones.json`, `lista_saltos.py`, `--autoprueba` y `--actualizar-prueba` en `principal.py`.
3. **B2:** Rutas API de actualizaciones/importación/borrado total en `api/rutas/actualizaciones.py`, esquemas Pydantic, OpenAPI actualizado, interfaz mínima segura y pruebas unitarias/integración (`test_actualizaciones.py`).
4. **B3:** `scripts/terceros.py`, `empaquetado/` (`entrada.py`, `inversor.spec`, `instalador.png`, `version_info.plantilla`), `scripts/empaquetar.ps1`, `scripts/publicar.ps1` y `scripts/probar_actualizacion.ps1` (`11` §10.2).
5. **B4:** Correr todos los comandos de `16` §5 E7b + `MpCmdRun.exe -ScanType 3` + `scripts\verificar.ps1`, escribir informe E7b, actualizar `ESTADO.md` y `avance_v3.md`, y unir `--ff-only` a `main`.
