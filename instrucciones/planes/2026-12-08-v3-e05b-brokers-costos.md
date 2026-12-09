# Plan etapa E5b · Brokers, comisiones y rentabilidad neta

**Rama:** `v3/e05b-brokers-costos` (desde `main`)
**Referencias:** `13_brokers_y_comisiones.md`, `05_motor_financiero.md` §5.2, §6.1, §7.3 y §8, `06_ia.md` §4 y §5, `12_etapas_y_prompts.md` §3 (E5b), `16_auditoria_y_contratos.md` D-13, D-32 a D-35 y §2.10.

## Objetivo
Incorporar un catálogo trazable de comisiones por broker (`codigo/config/comisiones.json`), el cálculo puro en `Decimal` de costos de operación, ida y vuelta, custodia y broker más barato (`dominio/costos/`), su integración en planes, compras (incluida la regla de compra chica cara), backtest, proyecciones y marcas privadas de IA (`{{broker.*}}`, `{{costos.*}}`), y el comando `inversor costos`, garantizando **0 diferencias** en el golden master cuando la persona no tiene brokers elegidos y cumpliendo todas las propiedades de `13` §6.

## Tareas (TDD)
1. **Plan y decisión autónoma:** crear el plan y registrar que ningún porcentaje de broker ni derecho de mercado se inventa (`null` / `s/d` con URL oficial hasta verificación de la persona; solo `iva_pct = 21` por Ley 23.349 Art. 28).
2. **Pruebas primero:**
   - `codigo/tests/propiedades/test_costos.py`: las 6 propiedades de `13` §6 con Hypothesis (cero costos = bruto, catálogo genérico reproduce golden exacto, neto <= bruto, costo % no sube al subir monto, broker sugerido <= principal, `s/d` nunca produce neto numérico).
   - `codigo/tests/unidad/test_costos_ejemplos.py`: ejemplos calculados a mano en `Decimal` por clase, compra/venta distinta (`D-34`), `incluye_derechos`/`incluye_iva`/`iva_sobre_derechos` en `null` (`D-33` `incierto=True`), operación en USD con/sin MEP (`D-35`), compra chica cara, reparto por costo, proyección a 10 años, modelos Pydantic (`CatalogoComisiones` + `Perfil.brokers`).
   - `codigo/tests/seguridad/test_ia_minimizacion.py`: ni nombres reales de brokers ni montos de comisión en pesos ni montos personales salen en la foto ni marcas hacia la IA (`13` §7).
3. **Configuración (`codigo/config/` y `codigo/inversor/config/`):**
   - `codigo/config/comisiones.json` + modelo Pydantic `CatalogoComisiones` (`extra="forbid"`, `Decimal`) + `Perfil.brokers` (incluye `comisiones_propias` temporal hasta migración 6).
   - Exportar `codigo/config/esquemas/comisiones.schema.json` y actualizar `perfil.schema.json`.
4. **Dominio puro de costos (`codigo/inversor/dominio/costos/`):** `modelos.py` y `calculo.py`.
5. **Integración y CLI:** integrar en `asignacion.py`, `planes`, `mercado.py`, `ia.py` (marcas privadas sin fugas) y `inversor costos` en `__main__.py`, manteniendo 0 diffs en golden cuando no hay brokers elegidos.
6. **Verificación y cierre:** `propiedades/test_costos.py --hypothesis-profile=completo`, `-m golden`, `inversor costos`, `seguridad/test_ia_minimizacion.py`, `mypy --strict`, `scripts\verificar.ps1`, informe + `ESTADO.md` + `avance_v3.md` y merge `--ff-only` a `main`.


## Informe de la etapa E5b

### Qué quedó implementado
- **Catálogo (`codigo/config/comisiones.json`) y esquemas:**
  - `CatalogoComisiones` Pydantic (`extra="forbid"`, `Decimal` en porcentajes/mínimos, soporte `comision_pct_venta` y `minimo_ars_venta` según `16` D-34, verificación de fuentes citadas).
  - Sección `brokers` en `Perfil` (`seleccionados`, `principal`, `planes`, `otros`, `repartir_compras_por_costo`, `evitar_compras_chicas_caras`, `umbral_costo_alto_pct`, `comisiones_propias` temporal hasta migración 6 en E6).
  - `codigo/config/esquemas/comisiones.schema.json` exportado y `perfil.schema.json` actualizado.
- **Dominio puro (`codigo/inversor/dominio/costos/`):**
  - `modelos.py`: `ClaseCosto`, `ParteCosto`, `DesgloseCosto` con `Decimal` y `Procedencia`.
  - `calculo.py`: `costo_operacion` (comisión + derechos BYMA + IVA, manejo `incierto` D-33 cuando `incluye_*`/`iva_sobre_derechos` es `null`, y `s/d` si falta dato o falta MEP para montos en USD D-35), `ida_y_vuelta`, `broker_mas_barato`, `rendimiento_neto` (bruto vs neto rotulado).
  - `aplicacion_costos.py`: `costos_grupos_para_planes`, `aplicar_costos_a_compras` (regla de compra chica cara y ahorro repartiendo entre brokers), `costo_proyeccion_mensual` y `resumen_costos_para_ia` (marcas privadas `{{broker.*}}` y `{{costos.*}}`).
- **Integración y CLI:**
  - Integrado en `planes/mercado.py`, `aplicacion/planes.py`, `aplicacion/corrida_mensual.py` y `aplicacion/ia.py`.
  - Sin brokers elegidos, el sistema conserva el comportamiento genérico actual con **0 diferencias** en el golden master.
  - Subcomando `uv run inversor costos` implementado.

### Preguntas para la persona (datos dejados en `null` / `s/d` según `13` §4.1 y §4.3)
- **IVA (`mercado.iva_pct`):** `21%` (Ley de IVA 23.349 Art. 28).
- **Derechos BYMA (`mercado.derechos.*` e `iva_sobre_derechos`):** en `null` hasta confirmar las alícuotas vigentes en `https://www.byma.com.ar/productos/derechos-de-mercado/`.
- **Aranceles de brokers (`balanz`, `cocos`, `iol`, `bull`, `ppi`, `ieb`):** todos en `null` (`s/d`) con sus URLs oficiales citadas; ningún valor se inventó ni copió de memoria. Se pueden completar en `comisiones.json` o como `comisiones_propias` en perfil/UI (E10).

### Seguridad (`09_seguridad.md` §12)
- `test_ia_minimizacion.py` confirma que la foto enviada a la IA oculta (`[reservado]`) el nombre real de los brokers y nunca incluye montos en pesos ni comisiones monetarias.

### Verificación ejecutada
- `uv run pytest codigo/tests/propiedades/test_costos.py --hypothesis-profile=completo` → `6 passed in 1.38s` (500 ejemplos).
- `uv run pytest -m golden` → `8 passed` con **0 diferencias**.
- `uv run inversor costos` → exit `0`.
- `uv run pytest codigo/tests/seguridad/test_ia_minimizacion.py` → `1 passed in 0.03s`.
- `scripts\verificar.ps1` → exit `0`: `ruff` (`145`), `mypy` (`13/13`), `lint-imports` (`5 kept, 0 broken`), `pytest` (`329 passed, 1 skipped, 1 deselected, 11 subtests passed`), `pip-audit` (`0` vulns) y JS (`7/7`).
