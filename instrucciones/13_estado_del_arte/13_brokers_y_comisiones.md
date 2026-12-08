# 13 · Brokers, comisiones y rentabilidad neta

Pedido de la persona (08/12/2026): elegir con qué brokers opera (varios a la vez) y que los cálculos tengan en
cuenta las comisiones de cada uno para entender la rentabilidad real de su inversión. Lo construye la etapa
**E5b** (cálculo) y lo muestran E6 (API) y E10 (pantallas).

## 1. Situación actual y qué cambia

| Hoy | Problema | Versión 3 |
|---|---|---|
| `planes.json → costos_ida_y_vuelta_pct` en `null` → se usa 2 × `perfil.backtest.costo_por_operacion_pct` (0,6%) = 1,2% para todo, con el aviso "Costos de compra y venta sin fuente propia" | Un número genérico, igual para todos los brokers, montos e instrumentos | Comisiones de **los brokers de la persona**, por tipo de instrumento, con mínimos, IVA y derechos de mercado, cada valor con fuente y fecha |
| La prueba histórica descuenta 0,6% por operación | Una regla puede aprobar con costos que no son los reales | Costo efectivo del broker principal al tamaño típico de orden |
| Las compras muestran "comisión del perfil" | No dice cuánto cuesta cada compra ni dónde conviene hacerla | Desglose por compra, broker sugerido y ahorro |
| Montos chicos | Un mínimo de comisión puede comerse el rendimiento sin que nadie lo vea | Aviso y regla de "compra chica cara" |

La decisión del 08/12/2026 de dejar los planes **sin prima de las acciones** se mantiene. La parte de esa
decisión que dejaba los costos sin fuente propia queda reemplazada por este pedido de la persona.

## 2. Brokers del catálogo

| `id` | Nombre | Órdenes automáticas |
|---|---|---|
| `balanz` | Balanz | No (sin API pública para personas) |
| `cocos` | Cocos Capital | No |
| `iol` | InvertirOnline | No en la versión 3 |
| `bull` | Bull Market Brokers | No |
| `ppi` | Portfolio Personal Inversiones | Sí, solo PPI (E13) |
| `ieb` | IEB (Invertir en Bolsa) | No |
| `otro` | "Otro broker" con el nombre que escriba la persona | No |

- Son los seis más usados por inversores minoristas en Argentina. En E5b el agente confirma la lista con
  fuentes públicas y, si encuentra un motivo fuerte para cambiar uno, para y pregunta.
- **Sin logotipos**: son marcas de terceros y la interfaz no carga imágenes ajenas (`01` §4.3). Cada broker se
  muestra con un monograma propio (componente `Monograma`, `08` §6.2) y su nombre en texto.
- Que un broker tenga API para órdenes no lo hace "mejor" en la interfaz: la columna solo informa.

## 3. Dónde lo elige la persona

### 3.1 Primer uso (paso "Tus brokers")

En la bienvenida (`08` §7.14), después de "Tus datos" y antes del aporte, porque el resto de los pasos ya
muestra cifras netas:

```text
¿Con qué brokers operás?                                    Podés elegir varios.

┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ (BA) Balanz ☑│ │ (CC) Cocos  ☑│ │ (IO) Invertir│
│ Comisiones   │ │ Comisiones   │ │ Online     ☐ │
│ verificadas  │ │ verificadas  │ │ Sin verificar│
└──────────────┘ └──────────────┘ └──────────────┘
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ (BM) Bull    │ │ (PP) PPI    ☐│ │ (IE) IEB    ☐│
│ Market     ☐ │ │ Órdenes desde│ │              │
│              │ │ Inversor     │ │              │
└──────────────┘ └──────────────┘ └──────────────┘
[+ Otro broker]                         ☐ Todavía no tengo broker

¿Cuál usás más?  ( ) Balanz  (•) Cocos          ← aparece con 2 o más elegidos
Plan de comisiones de Balanz: [Estándar ▾]      ← solo si el catálogo tiene más de un plan
```

- Tarjetas con casilla (todo el recuadro es el área de clic, foco visible, `role="checkbox"`), grilla de 3
  columnas (2 en ventanas angostas).
- Debajo de cada nombre, el estado de sus comisiones: "Verificadas el 10/12/2026", "Sin verificar" o "Faltan
  datos" (con ícono y texto, no solo color).
- "Todavía no tengo broker": se usan los costos genéricos actuales, con su aviso de siempre.
- "Otro broker": pide el nombre y lleva a cargar sus comisiones a mano (§4.4).

### 3.2 Después

- Sistema → Perfil → sección "Brokers" (el mismo componente `SelectorBrokers`).
- Planificación → **Costos y brokers** (pantalla propia, §8).

### 3.3 Dónde se guarda

En el perfil de la persona (`perfil_usuario.json`, validado por el modelo `Perfil`):

```json
"brokers": {
  "seleccionados": ["balanz", "cocos"],
  "principal": "cocos",
  "planes": { "balanz": "estandar" },
  "otros": [],
  "repartir_compras_por_costo": false,
  "evitar_compras_chicas_caras": true,
  "umbral_costo_alto_pct": 1.0
}
```

`principal` tiene que estar en `seleccionados`. Sin brokers elegidos, todo funciona como hoy.

## 4. Catálogo de comisiones (`codigo/config/comisiones.json`)

### 4.1 Regla de oro

**Ninguna comisión se inventa, se estima ni se copia de memoria.** Cada valor sale del cuadro tarifario
publicado por el broker (o por el mercado), con dirección, fecha de consulta y el texto que lo respalda. Si no
se pudo leer, el valor queda en `null` y se muestra `s/d`.

### 4.2 Forma

```json
{
  "version_config": 1,
  "mercado": {
    "derechos": {
      "acciones_ar": { "pct": null, "fuente": "byma_tarifas" },
      "cedear":      { "pct": null, "fuente": "byma_tarifas" },
      "bonos":       { "pct": null, "fuente": "byma_tarifas" },
      "letras":      { "pct": null, "fuente": "byma_tarifas" }
    },
    "iva_pct": { "valor": 21, "fuente": "ley_iva" },
    "iva_sobre_derechos": { "valor": null, "fuente": "byma_tarifas" }
  },
  "brokers": {
    "cocos": {
      "nombre": "Cocos Capital",
      "sitio": "https://...",
      "planes": {
        "estandar": {
          "acciones_ar": { "comision_pct": null, "minimo_ars": null, "incluye_derechos": null, "incluye_iva": null },
          "cedear":      { "comision_pct": null, "minimo_ars": null, "incluye_derechos": null, "incluye_iva": null },
          "bonos":       { "comision_pct": null, "minimo_ars": null, "incluye_derechos": null, "incluye_iva": null },
          "letras":      { "comision_pct": null, "minimo_ars": null, "incluye_derechos": null, "incluye_iva": null },
          "fci":         { "suscripcion_pct": null, "rescate_pct": null },
          "caucion":     { "comision_pct_anual": null, "minimo_ars": null },
          "dolar_mep":   { "comision_pct": null, "minimo_ars": null },
          "custodia":    { "pct_anual": null, "minimo_mensual_ars": null }
        }
      },
      "fuente": "cocos_tarifario"
    }
  },
  "fuentes": {
    "cocos_tarifario": {
      "titulo": "Comisiones y aranceles",
      "url": "https://...",
      "consultado": "2026-12-10",
      "vigente_desde": null,
      "respaldo": "Texto exacto del cuadro que justifica cada valor (va en el informe de E5b, no acá)"
    }
  }
}
```

- Modelo Pydantic `CatalogoComisiones` con `extra="forbid"`; porcentajes con `Decimal`; un campo puede tener su
  propia `fuente` si sale de otro documento.
- **Unidades**: todo campo `*_pct` está en **por ciento** (`0.5` = 0,5%), igual que `perfil_usuario.json`; la API
  v1 los entrega como fracción (`16` D-12, D-13). `minimo_ars` en pesos.
- Si el cuadro distingue compra y venta, el plan suma `comision_pct_venta` (y `minimo_ars_venta`); si no están,
  la venta usa los mismos valores que la compra (`16` D-34).
- `mercado.iva_sobre_derechos` dice si los derechos de mercado llevan IVA; `null` = el cuadro no lo dice y se
  calcula el caso más caro con `incierto` (`16` D-33).
- `null` en `incluye_derechos` o `incluye_iva` significa "el cuadro no lo dice": el cálculo lo marca como
  incierto (§5.4).
- Las comisiones de administración de los fondos ya están dentro del valor de la cuotaparte: **no se descuentan
  otra vez**. Solo se usan los cargos de suscripción y rescate, si existen.
- `dolar_mep`: costo de comprar o vender dólares a través de bonos en ese broker.

### 4.3 Cómo se llena (E5b)

1. El agente busca el cuadro tarifario **oficial** de cada broker (su propio sitio) y la tabla de derechos del
   mercado (BYMA).
2. Por cada valor, anota en el informe de la etapa: dirección, fecha, el texto exacto del cuadro y cómo lo
   interpretó.
3. Si un cuadro exige iniciar sesión, está en una imagen ilegible o es ambiguo, deja `null` y lo lista en
   "Preguntas para la persona". **No completa con valores de otro broker ni de notas de prensa.**
4. La persona revisa en la pantalla Costos y brokers y marca "Revisé estos valores" (§8).

### 4.4 Comisiones propias de la persona

Si su comisión es distinta (cuenta con condiciones especiales, un plan que el catálogo no tiene, "Otro
broker"): la carga en Costos y brokers → "Mis comisiones son distintas". Se guarda en la tabla
`comisiones_persona` (migración 6, E6), de solo agregar: broker, plan, clase, campo, valor, desde, nota. La
comisión efectiva es la de la persona si existe; si no, la del catálogo. La procedencia lo dice ("Cargada por
vos el 12/12/2026").

Hasta que exista la tabla (antes de E6), las comisiones propias van en `perfil_usuario.json → brokers →
comisiones_propias` con la misma forma; E6 las migra: copia cada valor a la tabla con `desde` = fecha de la
migración y nota "Migrado del perfil", deja el perfil sin esa clave y sube su `version_config`; si la tabla ya
tiene filas, no copia nada (es idempotente) (`16` D-14). Forma de `ComisionPropia`: `16` §2.10.

### 4.5 Antigüedad

- Un cuadro consultado hace más de 180 días muestra "Revisá las comisiones de Cocos: se verificaron hace 7
  meses", con el enlace al cuadro oficial (`EnlaceExterno`).
- Nunca se descargan ni se interpretan cuadros tarifarios en forma automática (son PDF y páginas que cambian de
  forma; un error ahí cambiaría recomendaciones sin que nadie lo vea).

## 5. Cálculo (`dominio/costos/`, puro, con `Decimal`)

### 5.1 Una operación

```text
comision   = max(monto × comision_pct, minimo_ars)            (si no hay mínimo: monto × comision_pct)
derechos   = 0 si incluye_derechos, si no monto × derechos_pct(clase)
iva        = 0 si incluye_iva, si no (comision [+ derechos si mercado.iva_sobre_derechos]) × iva_pct
total      = comision + derechos + iva
total_pct  = total / monto
```

- `monto` está en pesos. Una operación en dólares (CEDEAR o bono en especie D) se convierte con el dólar MEP de la
  misma foto; sin MEP, el costo queda `s/d` con el motivo (`16` D-35).
- Forma de `DesgloseCosto`, `ParteCosto` y `ClaseCosto`: `16` §2.10.

`costo_operacion(monto, broker, plan, clase, lado) -> DesgloseCosto` devuelve cada parte con su procedencia y
`incierto: bool` (si algún `incluye_*` era `null`, se calcula el caso más caro y se marca incierto).

### 5.2 Derivados

- **Ida y vuelta** de una clase: compra + venta del mismo monto, en %.
- **Costo de un plan** a 3 o 6 meses: ida y vuelta de cada instrumento a su monto real, más custodia del período.
- **Costo en la proyección a 10 años**: cada aporte mensual paga la comisión de compra a su tamaño real (con
  montos chicos, el mínimo pesa mucho) y la custodia se descuenta todos los meses. Este es el número que más
  le importa a quien aporta poco por mes, y se muestra aparte: "Costos en 10 años: US$ 1.240 (4,1% de lo
  aportado)".
- **Broker más barato** por compra, entre los elegidos.

### 5.3 Dónde se usa

| Lugar | Cómo |
|---|---|
| Planes a 3 y 6 meses (`dominio/planes`) | Para **elegir los pesos**, el costo porcentual de cada grupo al tamaño típico de orden (monto del plan ÷ cantidad de instrumentos del plan, como hoy), en el broker principal. Para **mostrar**, el costo exacto de cada compra. Reemplaza `costos_ida_y_vuelta_pct`; si un grupo queda `s/d`, se usa el valor genérico actual con su aviso, solo para ese grupo |
| Compras del mes (`dominio/cartera/compras.py`) | Cada línea con su `DesgloseCosto` en el broker principal y, si otro broker elegido es más barato, "En Balanz costaría ARS 860 menos". Con `repartir_compras_por_costo`, cada línea va al broker más barato teniendo en cuenta los mínimos, y la lista se agrupa por broker |
| Compras chicas caras | Con `evitar_compras_chicas_caras`, una línea cuyo costo supera `umbral_costo_alto_pct` no se compra; su plata va al instrumento más grande de la misma clase o, si no hay, a liquidez. El motivo queda escrito: "No compramos GD35 este mes: con ARS 8.000, la comisión mínima se llevaría el 2,1%. Esa plata fue a AL30." |
| Prueba histórica (`dominio/reglas`) | Costo efectivo por operación del broker principal al tamaño típico de orden (aporte ÷ instrumentos). No cambia el conteo de Holm: no es una regla nueva |
| Proyecciones (`dominio/proyecciones`) | Comisión de cada aporte + custodia mensual (§5.2) |
| Instrumentos (Bonos, Pesos, Acciones) | Columna "Neto a 3 y 6 meses en tu broker" junto al rendimiento bruto, con un interruptor Bruto / Neto |
| Informe del mes | Sección "Costos y rentabilidad neta" (`14` §6) |

### 5.4 Reglas del cálculo

- Bruto y neto **siempre rotulados**: ninguna cifra de rendimiento aparece sin decir si es bruta o neta.
- Un dato `s/d` nunca se reemplaza por cero: el neto de esa combinación queda `s/d` con el motivo.
- Un cálculo `incierto` lleva el chip "Puede ser menor" y la explicación en su procedencia.
- Los costos usados quedan guardados con la corrida (dentro del paquete y su huella): un informe viejo se ve
  igual aunque después cambien las comisiones.
- Impuestos (Ganancias, Bienes Personales, impuesto a los débitos y créditos) siguen fuera de alcance (`01` §5).

## 6. Pruebas

- **Ejemplos a mano**: por cada broker con datos, un caso por clase calculado a mano en el informe de la etapa,
  con el texto del cuadro que lo respalda, convertido en prueba.
- **Propiedades (Hypothesis)**:
  1. Con todos los costos en cero, todo resultado es igual al bruto.
  2. Con el catálogo configurado como el costo genérico actual (0,6% por operación, sin mínimos, sin derechos
     aparte, IVA incluido), **el golden master se reproduce exacto**.
  3. Neto ≤ bruto; ningún costo negativo.
  4. Para un broker fijo, el costo porcentual nunca sube cuando sube el monto.
  5. El broker sugerido nunca es más caro que el principal.
  6. Un campo `s/d` nunca produce un neto numérico.
- **Golden master**: E5b puede cambiar solo los campos de costos, rendimientos netos, compras afectadas por la
  regla de compra chica y el resultado de la prueba histórica por el costo nuevo. Cada diferencia, explicada.
- **Privacidad**: la prueba de minimización de `06` §5 se amplía: ningún pedido a la IA contiene nombres de
  brokers ni montos de comisión en pesos.

## 7. IA y comisiones

La IA no calcula costos (`01` §4.1). Recibe en la foto los costos ya calculados, **en porcentajes**, y los
nombres de los brokers **como marcas** que el código reemplaza después (`06` §4):

```text
{{costos.plan_moderado_3m.ida_vuelta_pct}}     → 0,9%
{{costos.cedear.ahorro_mas_barato_pct}}        → 0,4 pp
{{broker.principal}}                           → la IA ve "broker principal"; el texto final dice "Cocos"
{{broker.mas_barato.cedear}}                   → la IA ve "broker alternativo"; el texto final dice "Balanz"
```

Así se cumple `06` §5 (nunca salen nombres de brokers de la persona ni montos) y la IA igual puede explicar:
"En el plan moderado a 3 meses, los costos se llevan {{costos.plan_moderado_3m.ida_vuelta_pct}} del
rendimiento; si comprás los CEDEAR en {{broker.mas_barato.cedear}}, ahorrás
{{costos.cedear.ahorro_mas_barato_pct}}." El redactor tiene una sección fija de costos y el verificador la
controla.

## 8. Pantalla "Costos y brokers"

Ruta `/costos` (grupo Planificación). Propósito: ver cuánto cuesta operar en cada broker elegido y cuánto se
lleva eso del rendimiento.

```text
Costos y brokers                                     [Editar mis brokers]  [Calculadora]
Comisiones de tus brokers y cuánto se llevan de cada inversión.

┌─ Tu mes ───────────────────────────────────────────────────────────────────────┐
│ Costos estimados de las compras de diciembre   ARS 2.140 · 0,71% del aporte     │
│ En el plan moderado a 3 meses                  bruto 4,2% → neto 3,3%           │
│ Si repartieras las compras por costo           ahorrarías ARS 610               │
└────────────────────────────────────────────────────────────────────────────────┘

Costo de ida y vuelta por clase, a tu tamaño típico de compra (ARS 50.000)
┌───────────────┬───────────┬───────────┬───────────┐
│ Clase         │ (CC) Cocos│ (BA) Balanz│ Diferencia│
│               │ principal │           │           │
├───────────────┼───────────┼───────────┼───────────┤
│ CEDEAR        │ 1,0% ⓘ    │ 0,6% ⓘ    │ −0,4 pp   │
│ Bonos         │ 1,2% ⓘ    │ s/d ⓘ     │ s/d       │
│ Letras        │ …         │ …         │           │
│ Custodia/año  │ 0%        │ …         │           │
└───────────────┴───────────┴───────────┴───────────┘
Mínimos que actúan: Balanz cobra al menos ARS 300 por orden → con menos de ARS 30.000 la comisión supera 1%.

Comisiones por broker (pestañas: Cocos · Balanz)
  Tabla de cada campo del catálogo con su valor, "Incluye IVA: sí / no / el cuadro no lo dice",
  procedencia, "Verificadas el 10/12/2026" o "Revisá: hace 7 meses", [Abrir cuadro oficial]
  [Revisé estos valores]  [Mis comisiones son distintas]
```

- Cada cifra es un `Cifra` con procedencia (`08` §6.3).
- **Calculadora**: panel lateral con monto, clase y lado; muestra el `DesgloseCosto` en cada broker elegido,
  lado a lado (`POST /api/v1/costos/calculo`).
- **Gráfico** (opcional, si aporta): costo porcentual según el monto (líneas por broker, eje X monto en escala
  logarítmica de ARS 5.000 a 5.000.000), donde se ve dónde deja de pesar el mínimo. Reglas de `08` §8.
- Estados: sin brokers elegidos ("Elegí tus brokers para ver sus costos" + botón); broker con todo `s/d`
  ("Todavía no tenemos las comisiones de IEB. Cargalas vos o esperá a que se verifiquen.").

## 9. API (E6)

| Método y ruta | Qué hace |
|---|---|
| `GET /api/v1/brokers` | Catálogo resumido (id, nombre, planes, estado de verificación, si tiene órdenes) + selección de la persona |
| `PUT /api/v1/perfil` | Guarda la selección (es parte del perfil) |
| `GET /api/v1/comisiones` | Comisiones efectivas por broker elegido, con procedencia por campo |
| `PUT /api/v1/comisiones/{broker}/{clase}` | Comisión propia de la persona (agrega una fila, nunca pisa) |
| `POST /api/v1/comisiones/{broker}/verificacion` | "Revisé estos valores" (queda en auditoría) |
| `POST /api/v1/costos/calculo` | `DesgloseCosto` de un monto en cada broker elegido |

## 10. Fuera de alcance

- Leer cuadros tarifarios automáticamente.
- Transferencias entre brokers y sus plazos.
- Órdenes automáticas en brokers sin API (solo PPI, E13).
- Impuestos.
