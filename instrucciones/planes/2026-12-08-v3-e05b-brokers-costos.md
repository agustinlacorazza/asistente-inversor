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
