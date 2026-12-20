# G25 · Revisión del Economista (tarifarios automáticos de IOL, PPI y Bull)

Revisé el commit `5af6207` (rama `v5/g25-tarifarios`) contra `g24_casos_economista.md` (§2, §3, OG-5 a OG-14) y `g24_revision_economista.md` (N1, N2, N7, N8).
Leí: `adaptadores/fuentes/{tarifarios,tarifarios_html}.py`, `dominio/costos/{validar_tarifas,tarifa_modelos,tarifario_motor,tarifas,calculo,comparar_brokers,aplicacion_costos}.py`,
`aplicacion/{tarifarios,contexto_decision,aprobacion_decision,corrida_mensual}.py`, `adaptadores/base/tarifas_repo.py`, `api/dependencias.py`, las rutas nuevas, `config/comisiones.json`, los tests de G25
y V5-128 a V5-139. No toqué código ni git, no hice ningún pedido de red, no miré datos de la persona. Para probar el extractor copié sus expresiones regulares a un script suelto (fuera del repo) y las corrí con frases de ejemplo.
No corrí la suite ni `verificar.ps1`. La estructura real de las páginas de IOL, PPI y Bull no está verificada por nadie (los tests usan HTML sintético «ejemplo inventado»), y la tabla H5 sigue sin validar por mí.

## Veredicto: OBJECIONES ABIERTAS. Una bloquea la unión (B1). El resto puede esperar.

El diseño económico está bien: pesos contra pesos, el «s/d» no gana, tramo de menor volumen, validación 0–3 % / escala / 50 %, antigüedad 30/180, append-only con una fila por lectura, precedencia por campo
y derechos de IOL como supuesto declarado. Pero el extractor tiene un defecto concreto que puede bajar el costo de un broker sin sustento (B1).

## 1. Puntos de control

| Control | Estado |
|---|---|
| Costo pesos con pesos (misma lista, IVA y derechos en todos) | OK. Lista única (G24), total = comisión + derechos + IVA. Con el supuesto, IOL, PPI y Bull pagan los mismos derechos y el mismo IVA sobre derechos; solo se diferencian por comisión y mínimo |
| «s/d» no gana | OK. Una línea sin tarifa deja al broker entero en `s/d`; va al final y no entra al desempate. `inciertos_que_podrian_ganar` ya no puede nombrar a un `s/d` (filtra `total_ars is not None`) |
| Tramos por volumen | OK. Menor `desde` sin importar el orden; «hasta $ X» cuenta como desde 0; sin `desde` identificable → `s/d` con nota; los tramos sin `desde` no llegan al motor (`filas_para_motor`) y el resultado es el mismo que el del dominio. Nota OG-8 viaja (`tarifa del primer tramo…`). Caso C-4 cubierto |
| Rango 0–3 % | OK. Fuera de rango (incluye derechos y tramos) → `rechazada`; mínimo negativo → `rechazada`. Límite 3,00 % incluido |
| Escala (OG-10) | OK. Comisión > 0 y < 0,01 % → `retenida_escala`; no aplica a derechos ni a caución |
| Cambio > 50 % | OK. Estricto (el 50 % exacto se usa), desde 0 = cambio grande, bajas grandes también, base = última **aceptada** (incluye confirmadas), banderas de IVA/derechos y campos que desaparecen retienen. Lo retenido no llega al motor (`listar_aceptadas` solo `valida` y `confirmada`). Confirmar agrega fila. Más conservador que V5-130: una bandera conocida que pasa a desconocida también retiene (V5-130 dice que no frena; el código y el test dicen que sí). Me parece mejor, solo corregir el texto de la decisión |
| Antigüedad 30/180 y vigencia futura | OK. Más de 30 días: se usa con «puede haber cambiado»; más de 180: no se usa y el costo vuelve a «Sin dato» («tarifa de hace N meses, volvé a bajarla»); vigencia futura: se sigue con la anterior y se avisa. Fecha = última lectura exitosa (V5-129). Reloj inyectado |
| Fuente caída | OK. La lectura `error` o `sin_dato` se guarda y se sigue con la última aceptada, con su fecha; la corrida no se detiene (`corrida_mensual`, `actualizar_tarifas`) |
| Derechos de IOL como supuesto declarado (V5-132) | Razonable y neutral entre brokers, ver §2 |
| Precedencia propia > tarifario > catálogo, por campo | OK (C-7). El `comisiones.json` queda en `null` y no se toca |
| N1 | Resuelta en el dominio (`inciertos_que_podrian_ganar`), con la salvedad de §3 (N-G25-1) |
| N7 (orden del catálogo) | Resuelta con pruebas de punta a punta según V5-137. No las corrí |
| N2 (mensaje «no hay tarifas» cuando falta el derecho) | Casi resuelta en el backend: con IOL leído el derecho ya no falta. Sigue pendiente en la pantalla para el caso «sin tarifa de IOL vigente» (G25 interfaz) |
| N8 (mapa pesos → letras para CER) | Ver §2: hoy no cambia ningún broker elegido |

## 2. Las preguntas puntuales

### Derechos de IOL como supuesto (V5-132): ¿razonable y sin ganador por defecto?

Sí. Razones:

1. Se suman los mismos derechos y el mismo IVA sobre derechos a **todos** los brokers que no declaran `incluye_derechos = true`; IOL, PPI y Bull quedan con `incluye_derechos = null` (IOL publica los derechos aparte pero no en la fila de comisión),
   así que los tres pagan lo mismo. Es un sumando proporcional común: no cambia el ranking entre ellos.
2. Se cierra el falso positivo de C-2: antes, con derechos `null`, solo podía «ganar» el broker que declaraba incluirlos. Ahora compiten parejo.
3. Es conservador: `incierto = true` siempre que el costo usa un derecho o un IVA sobre derechos supuestos (Python y TS, vectores `g25_derechos_supuestos.json`); una cifra propia de `comisiones.json` manda; sin tarifa de IOL vigente no hay derechos y todos vuelven a `s/d` salvo quien declara incluirlos.
4. Efecto colateral que conviene saber: como **todo** costo con derechos supuestos queda `incierto`, la marca `incierto` ya no distingue entre brokers. «Estimado» sale en todas las filas.

Salvedad de texto (no de número): la fuente declarada dice «BYMA no publica la cifra». Lo único que se sabe es que una página de BYMA dio 404 el 19/12/2026. Debería decir «no pudimos leer la cifra en BYMA».
Está en `tarifario_motor.py` (campo `respaldo`) y en el título de la fuente («BYMA no publica; supuesto declarado»).

Una limitación del extractor: cuando una línea de derechos trae varias cifras, se toma solo la primera (`pcts[0]`) para todos los tipos de la etiqueta previa. Lo que sobra queda `null` y da `s/d`; solo en el caso raro de una etiqueta con varios tipos antes del primer porcentaje se copiaría una cifra de más (sobrestima, igual para todos).

### N8: ¿el mapa pesos → letras puede subestimar un CER y cambiar el broker elegido?

Hoy no. Verifiqué qué entra a la lista de compras: la clase `pesos` es una **letra** elegida por `elegir_letra` (mayor TEM entre letras aptas) más la fila `LIQUIDEZ`, que no lleva costo. Los bonos CER (`instrumentos_ampliados`) no entran a la lista de compras de «Decidir hoy»; solo se analizan en renta fija. Por eso letras → comisión y derechos de letras es lo correcto para lo que se compra.
El riesgo es latente: si algún día un bono CER cae en la clase `pesos`, usaría 0,20 % de comisión y 0,001 % de derechos de IOL en lugar de 0,5 % y 0,01 % de bonos, y como esas brechas son distintas entre brokers podría cambiar el elegido. Queda anotado en V5-134; pido una línea de test que falle si un ticker con `indexacion = cer` llega a la lista con clase `pesos`. No bloquea.

### ¿Las tarifas de H5 están bien mapeadas a las clases del motor?

| Broker | Lo leído | Mapeo | Estado |
|---|---|---|---|
| IOL | Fila «Acciones, bonos, CEDEARs, ON y ETF» 0,5 / 0,3 / 0,1 % (hasta $ 7,5 M/mes) | `acciones_ar`, `bonos`, `cedear` con 0,5 % (tramo de menor volumen); ON y ETF se guardan sin clase | OK. Banderas `null` (la fila no dice IVA ni derechos): se suman ambos, `incierto` |
| IOL | Letras 0,20 % | `letras` | OK |
| IOL | Derechos 0,05 % (acciones y CEDEAR), 0,01 % (bonos), 0,001 % (letras) | Catálogo `mercado.derechos`, `supuesto: true` | OK. Si solo la primera línea dice «+ IVA», `iva_sobre_derechos` queda sin supuesto y el motor suma IVA igual (conservador) |
| IOL | Caución colocadora 0,15 % mensual | Se guarda, no se convierte a anual y no va al motor | OK (V5-134). OG-6 sigue abierta: la caución no entra al costo |
| PPI | Acciones y CEDEAR 0,6 % + IVA | `acciones_ar`, `cedear`, `incluye_iva = false` | OK |
| PPI | Títulos públicos 0,60 %, letras en pesos 0,20 %, ON 0,60 % | `bonos`, `letras`; ON sin clase | OK. Sin bandera de IVA: se suma |
| PPI | Caución 2 % + IVA anual | Fila `comision_pct_anual = 2` | OK mientras no se use. Ojo: la bandera de IVA no viaja en esa fila, así que si más adelante entra al costo faltaría el 21 % |
| PPI | «Vigentes desde el 1ro de julio de 2026» | `vigente_desde` | OK, se muestra aparte de la fecha de lectura |
| Bull | 0,5 % acciones, CEDEAR, bonos, ON; letras 0,25 %; «orientativos»; sin IVA ni derechos | `ignorar_banderas = true`: banderas `null`, `orientativo = true` | OK y es la lectura correcta. «Sin IVA ni derechos» significa que se pagan **aparte**, y con banderas `null` el motor los suma, que da el mismo número. Cuenta como `incierto` |
| Balanz, Cocos, IEB | Sin HTML legible | `sin_dato` con motivo y **sin pedido de red** (`legible = False`) | OK |

IOL y Bull empatan en CEDEAR (0,5 % más lo mismo en derechos e IVA). El desempate es el de G24 (principal, y si no, orden del catálogo: IOL antes que Bull). Con comisiones iguales, ese empate no es una decisión económica: el texto tiene que decir «cuestan lo mismo» y mostrar el «orientativo» de Bull.

### Bull «orientativo»

El backend lo lleva bien: `orientativo` en la lectura, en `tarifario_estado[bull]` y como aviso. Falta que, si Bull queda elegido, la pantalla lo diga junto al nombre («valores orientativos de Bull»). El resultado de la aprobación no trae esa marca en el elegido, solo está en `tarifario_estado`. No bloquea esta unión (los números salen marcados `incierto`), pero es condición de G25 interfaz.

### ¿Algún texto promete algo?

No. Los textos nuevos del backend son del tipo «no la usamos hasta que la confirmes», «puede haber cambiado», «no se usa ningún valor», «el costo es una estimación». Ninguno dice «garantizado», «seguro», «sin riesgo» ni «el más barato» como hecho.
La única afirmación fuerte es la de BYMA (arriba).

### Fuentes y pedidos de red

Las URL coinciden con H5: `https://www.invertironline.com/tarifas`, `https://portfoliopersonal.com/Contenido/comisiones`, `https://bullmarket.com.ar/aranceles/`.
Cliente HTTP común con TLS activo, https, lista de hosts, tope de 2 MiB, `robots.txt` respetado y sin datos de la persona. Los tests usan `MockTransport`: no hay ningún pedido real en la suite ni en el commit.
Balanz, Cocos e IEB no se bajan. Coherente con AGENTS.md, con **una duda para la persona** (no es un número): AGENTS.md dice «sin permiso, no llamar a PPI». Se refiere a la API de órdenes, pero ahora cada corrida con descarga y el botón «Actualizar tarifas» piden la página pública de PPI. Conviene que la persona confirme que eso está dentro de lo permitido y dejarlo escrito en `decisiones_autonomas.md`.

## 3. Objeciones

### B1 [BLOQUEA]. El extractor lee «no incluye IVA» y «no incluye derechos» como «incluye»

`_INCLUYE_IVA` (`incluye\s+iva`) y `_DERECHOS_INCLUIDOS` (`incluye\s+derechos`) se evalúan **antes** que las negaciones y no tienen un `no` delante. Resultado (probado con las mismas expresiones regulares):

| Texto de una línea con porcentaje | `incluye_iva` | `incluye_derechos` |
|---|---|---|
| «Comisión 0,5 % no incluye IVA» | **True** (debería ser False) | None |
| «Comisión 0,5 % (no incluye derechos de mercado)» | None | **True** (debería ser False) |
| «No incluye IVA ni derechos» | **True** | False |
| «los aranceles no incluyen IVA» | None | None (bien) |

Por qué bloquea: con `incluye_iva = true` el motor no suma el IVA (21 % menos de costo) y con `incluye_derechos = true` no suma derechos. Es el error que hace ganar a un broker sin sustento, y ocurre en la **primera lectura**, donde la validación no tiene una anterior con qué comparar (y la guarda del cambio de bandera solo ataja lecturas siguientes).
Las frases de este tipo son habituales en los tarifarios; los tests lo esconden porque el HTML sintético solo usa «+ IVA» y «Sin IVA ni derechos».
En los derechos de IOL el mismo error saca `mas_iva = False` y quita el IVA sobre derechos de **todos** los brokers.

Qué pido (es chico): evaluar primero las negaciones (`no incluye`, `no incluyen`, `sin`, `más`, `+`) o anteponer `(?<!no\s)`, y agregar `\b` delante de `m[aá]s` y `sin` (hoy «demás IVA» o «además IVA» se leerían como «+ IVA»). Tests nuevos con las frases de la tabla y con el esperado «False» / «False» / «None». Además, por prudencia: una bandera `True` leída por primera vez conviene que no se acepte sola (p. ej. retenerla como cambio de bandera hasta que la persona la confirme). Esto último es una sugerencia, no condición.
Con eso hecho, apruebo la unión.

### Objeciones que pueden esperar (G25 interfaz o la primera corrida real)

**N-G25-1. `inciertos_que_podrian_ganar` va a nombrar a casi todos los segundos.** Compara el costo optimista del que no ganó (solo comisiones) con el costo total (pesimista) del elegido. Como con el supuesto todos son `incierto`, casi cualquier segundo califica. Es ruido, no error: avisa de más, nunca de menos. Para que sirva: comparar optimista contra optimista, o contar solo la incertidumbre propia de cada broker (banderas `null`), no la común de los derechos supuestos.

**N-G25-2. Mínimos en pesos que no estén en la misma línea que el porcentaje no se leen.** `_MINIMO` mira solo la línea de la comisión. Si una página publica «mínimo $ X por orden» en otra línea, la lectura queda sin mínimo y el costo del broker se subestima, justo en compras chicas (C-3). Pido que, si la página menciona «mínimo» en cualquier lugar y no se pudo asignar a un instrumento, la lectura quede con una nota y `incierto`. Verificarlo en la primera corrida real: ninguna de las tres páginas está confirmada.

**N-G25-3. Retención que se «pierde» con una lectura fallida posterior.** `retenida_pendiente` solo mira la última lectura. Si el día 2 hay una retenida y el día 3 la página falla (`error` o `sin_dato`), el aviso «confirmá la tarifa» desaparece y no se la puede confirmar hasta que otra lectura exitosa la repita. Es seguro (sigue valiendo la tarifa anterior), pero molesto. Sugiero buscar la última retenida posterior a la última aceptada.

**N-G25-4. Texto de V5-130** («una bandera que pasa de conocida a desconocida no frena») no coincide con el código, que sí la retiene (`desaparece`). Corregir la decisión.

**N-G25-5. Mensajes de la pantalla (N2, OG-8, OG-13, OG-14).** Siguen para la interfaz: motivo real cuando falta el derecho de mercado, el texto de «tarifa del primer tramo; con más volumen podría ser menor» y «tu volumen podría pasar al siguiente tramo», fecha del paquete, y pedir las banderas junto con la comisión propia. Mi pedido de G24 de que «Más barato» y «Conviene operar en» digan «estimado» cuando el elegido es `incierto` pasa a ser obligatorio: ahora será casi siempre.

**N-G25-6. Costos del modelo (OG-7, V5-136).** Los planes siguen descontando el 1,2 % o el costo del principal propio, no el tarifario. La pantalla muestra costos del tarifario y la ganancia esperada otros del modelo. Es lo decidido y el globo ya lo aclara; no cambia ningún número de la tarjeta de ganancia.

**N-G25-7. Redondeo de `meses` en «tarifa de hace N meses»** (`dias // 30`): 181 días dan «6 meses», 210 dan «7». Aceptable.

## 4. Qué se necesita para aprobar la unión

1. B1 corregida con sus tests (frases de la tabla de B1 y los casos «demás IVA»).
2. La frase de BYMA («no pudimos leer la cifra en BYMA») en `tarifario_motor.py`: es texto, puede ir en el mismo cambio.
3. Anotar en `decisiones_autonomas.md` la duda sobre PPI (AGENTS.md) y que N-G25-2 se confirma en la primera corrida real.

Con eso, G25 backend queda **aprobado**. N-G25-1 a N-G25-7 se cierran antes de la interfaz de G25 o en la primera corrida real, ninguna cambia un número hoy.
