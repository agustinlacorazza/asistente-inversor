# Avance de construcción — Inversor 3 (Modo autónomo)

- **Commit base en `main`:** `7258ddb`
- **Respaldo inicial de datos/informes:** `D:\respaldo_inversor_20261208-1836`
- **Orden configurado:** `E0, E1, E2, E3, E4, E5, E5b, E6, E7a, E7b, E8a, E8b, E9, E10, E11, E12, E14` (`E13` excluida)

## Estado actual
- **Etapa en curso:** transición `E1 -> E2`
- **Última etapa completada:** `E1` (cerrada en `v3/e01-golden` y lista para `--ff-only` a `main`)
- **Pendientes para la persona:**
  - (E0) Probar manualmente doble clic en el ícono **Inversor** del escritorio y confirmar en "Actualizar informe" que Claude figura listo si tenés sesión `ant` o clave cargada.

## Registro de etapas
| Etapa | Rama | Commit final | Pruebas | Estado |
|---|---|---|---|---|
| E0 | `v3/e00-preparacion` | `8603e4f` | `220` pytest + `7/7` JS + humo `3.14.6` (`ok`) + `pip-audit` (`0` hallazgos) | Hecha |
| E1 | `v3/e01-golden` | cerrado en `v3/e01-golden` | `230` pytest (`8/8` golden en `9.1s`, `2/2` guardia) + `7/7` JS | Hecha |
