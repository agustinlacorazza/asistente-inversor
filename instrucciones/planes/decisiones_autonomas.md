# Decisiones autónomas — Inversor 3

Registro de las decisiones conservadoras y reversibles tomadas durante la ejecución autónoma del protocolo `instrucciones/13_estado_del_arte/`.

| Fecha | Etapa | Tema | Decisión | Motivo y cómo revertir |
|---|---|---|---|---|
| 2026-12-08 | E2 | Puerta de `mypy` en `scripts/verificar.ps1` | Cambiar la condición del paso `[3]` de `(Test-Path "codigo/inversor/nucleo") -or (Test-Path "codigo/inversor/config")` a `Test-Path "codigo/inversor/nucleo/dinero.py"`. | En E2 se crean `nucleo/` y `config/` moviendo funciones existentes antes de tipar; `mypy --strict` sobre `nucleo` y `config` es criterio de E3 (`16` §5), etapa que crea `dinero.py`. Reversible cambiando la línea en `scripts/verificar.ps1`. |
| 2026-12-08 | E2 | `allow_indirect_imports` en contratos `forbidden` de `api`/`escritorio` | Activar `allow_indirect_imports = true` en los contratos de `api` (con `ignore_imports` para `api.dependencias -> adaptadores.*`) y `escritorio`, y `include_external_packages = true` en `[tool.importlinter]`. | Sin `allow_indirect_imports = true`, `escritorio -> api.servidor -> aplicacion -> dominio` falla por transitividad aunque `escritorio` nunca importe `dominio` ni `adaptadores`; con `include_external_packages = true`, `import-linter` verifica los módulos externos prohibidos en `dominio`/`nucleo`. Reversible en `pyproject.toml`. |
