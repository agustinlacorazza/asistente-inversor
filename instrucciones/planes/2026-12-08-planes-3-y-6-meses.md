# Plan de construcción · doc 12 (etapas P1 a P9)

Rama `planes`, en `.worktrees/planes` (la copia principal sigue en `main`: los iconos no cambian hasta unir).

## Módulos nuevos

| Archivo | Etapa | Contenido |
|---|---|---|
| `config/planes.json`, `inversor/planes_config.py` | P1 | Configuración y validación |
| `inversor/riesgo.py`, `inversor/escenarios.py` | P2 | VaR, CVaR, matriz de escenarios |
| `inversor/expectativas.py` | P3 | Rendimiento esperado por instrumento |
| `inversor/planificador.py` | P4 | Instrumentos, límites, grilla, frontera, elección, paquete |
| `inversor/validacion.py` | P5 | Prueba histórica sin ver el futuro |
| `inversor/planes.py`, migración 3 en `db.py` | P6 y P9 | Orquestación, guardado, huella, cierre y disparadores |
| `web/motor.js` | P7 | Cálculo del inicio, puro, con paridad contra Python |
| `web/planes.js` | P8 | Inicio interactivo y pestaña Planes |

## Decisiones que precisan el doc 12

- **Riesgo Argentina** = bonos, pesos y acciones argentinas, como lista el §2. La liquidez (caución) no entra.
- **Rotación y tendencia** inclinan la expectativa de la clase (τ); no cambian los instrumentos.
- **Costos sin fuente aprobada** (`null`): se usa el costo ya declarado del perfil (`backtest.costo_por_operacion_pct`,
  ida y vuelta) y el plan lo avisa.
- **Acciones argentinas sin historia en una ventana**: promedio de las que sí tienen.
- **Avisos propios de los planes** (prima sin fuente, etc.) van en el plan, no en los avisos del informe mensual.
- **Abanico mes a mes**: interpolado desde el horizonte (centro proporcional al tiempo, dispersión a su raíz).
