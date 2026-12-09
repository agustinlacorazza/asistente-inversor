# Diferencias autorizadas en Golden Master · Etapa E6

Según `instrucciones/13_estado_del_arte/12_etapas_y_prompts.md` § E6 y `16_auditoria_y_contratos.md` D-06, D-20, la única modificación autorizada en E6 corresponde al **grupo 8 (`08_corrida_ia_simulada.json`)** por el desacople del análisis con IA:

- **Grupos 1 a 7 (`01`..`07`):** **0 diferencias** (incluyendo `/api/estado` y `/api/plan/paquete` a través de las rutas de compatibilidad).
- **Grupo 8 (`08_corrida_ia_simulada.json`):**
  1. `raiz.estado`: pasa de `'parcial'` a `'ok'` porque la corrida determinista ya no espera ni depende del texto de IA.
  2. `raiz.avisos`: queda con el aviso determinista (`"Algunos cronogramas de bonos no están verificados contra el prospecto."`), sin incluir el antiguo aviso de fallo en corrida acoplada.
  3. `raiz.ia`: permanece en `null`; la cartera principal (`recomendacion.filas`) queda exactamente como cartera por reglas.
  4. `raiz.analisis_ia`: agrega el análisis persistido en las 7 secciones fijas (`planes`, `resumen`, `argentina`, `mundo`, `que_vigilar`, `costos = no_disponible`, `propuesta`) y `variante` recalculada por código (`bonos_usd +2.0 pp` acotado, compras y proyección `p10/p50/p90`), sin recalcular planes a 3 y 6 meses.
