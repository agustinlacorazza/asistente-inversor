# 01 · Visión, alcance y principios

## 1. El producto en una frase

Inversor es una aplicación de escritorio, local y para una sola persona en Argentina, que una vez por mes
junta datos de mercado, los controla, los analiza con reglas probadas contra la historia y responde
**"¿qué hago con mi aporte de este mes y cuánto riesgo corro?"**, explicando cada número con su fuente.

## 2. Para quién

- Una persona que ahorra todos los meses en pesos y quiere invertir a mediano y largo plazo.
- Opera con brokers argentinos (Balanz, Cocos; PPI en el futuro). Compra CEDEARs, bonos soberanos en dólares,
  letras en pesos, cauciones, fondos y algunas acciones argentinas.
- No es especialista: entiende "dólar CCL" y "plazo fijo", pero no necesariamente "duración modificada" o
  "CVaR". La interfaz explica sin subestimar.
- Usa Windows 11, en una sola computadora. No quiere cuentas, nubes ni suscripciones.

## 3. Trabajos que resuelve

| Momento | Pregunta de la persona | Qué entrega Inversor |
|---|---|---|
| Inicio de mes | ¿Qué compro con mis $X de este mes? | Lista de compras concreta (instrumento, cantidad, precio de referencia), con el porqué |
| Inicio de mes | ¿Qué cambió en Argentina y el mundo? | Tablero de contexto y, opcional, un resumen redactado por IA con fuentes |
| Cuando quiera | ¿Y si pongo otro monto, otro plazo, más riesgo? | Recalculo al instante de reparto, riesgo y compras (planes a 3 y 6 meses y largo plazo) |
| Cuando quiera | ¿Cuánto puedo perder en un mal escenario? | Pérdida en los peores casos (CVaR), en pesos y en dólares, y escenarios de estrés reales |
| Mes a mes | ¿Funcionó lo que me sugirió? | Seguimiento de cada recomendación y de cada plan contra una referencia simple |
| Futuro | ¿Lo puedo ejecutar sin tipear todo? | Órdenes a PPI, una por una, con confirmación |

## 4. Invariantes (no negociables)

Estas reglas valen para todo el código, todas las etapas y toda la vida del proyecto. Se copian a `AGENTS.md`.

### 4.1 Cálculo y decisiones

1. **El código decide; la IA explica.** Los pesos, los topes y las compras los calcula código determinista con
   pruebas. La IA puede proponer ajustes dentro de bandas que el código valida y puede rechazar; desde E6 esos
   ajustes son una variante que la persona elige, nunca la cartera por defecto (`14` §2).
2. **Procedencia obligatoria.** Cada número que llega a la interfaz o a un informe viaja con su procedencia:
   fuente, URL o identificador, fecha del dato y momento en que se obtuvo. Un dato faltante se muestra
   `s/d`. Está prohibido rellenar con constantes, promedios inventados o "valores de ejemplo". Vale también
   para las comisiones de los brokers (`13`) y para los límites y precios de los proveedores de IA (`15`).
3. **Reglas con prueba.** Una regla de inversión (filtro de tendencia, rotación, carry, etc.) solo puede
   modificar una cartera si aprueba la prueba histórica fuera de muestra definida en `05_motor_financiero.md`
   §6. No se tocan parámetros para que apruebe; los criterios se fijan antes de mirar el resultado.
4. **Determinismo.** Misma base + misma configuración + misma versión = mismo resultado, bit a bit. Si hay
   azar (simulaciones), con semilla fija y registrada. Cada resultado guarda una huella (SHA-256) de sus
   entradas.
5. **Sin mirar el futuro.** Toda prueba histórica usa solo datos disponibles en la fecha de decisión,
   incluido el rezago con que se publica cada dato.
6. **Límites duros.** Los límites del perfil (por instrumento, por tema, deuda argentina, liquidez mínima)
   nunca se violan, ni por la IA ni por redondeos. Se prueban con pruebas de propiedades.

### 4.2 Datos y registros

7. **Nunca se pisa la historia.** Corridas, recomendaciones, planes, órdenes y auditoría son de solo agregar.
   Un cambio es un registro nuevo que referencia al anterior. Una actualización del programa nunca pierde
   datos: copia de respaldo antes de migrar y protección de esquema (`10` §7.4).
8. **Un fallo de una fuente no detiene la corrida.** Se usa el último dato guardado, se dice su fecha y se
   marca la corrida como parcial.
9. **Fechas en hora de Buenos Aires** (`America/Argentina/Buenos_Aires`). Marcas de tiempo técnicas en UTC.
10. **Todo el SQL vive en la capa de base de datos** (`adaptadores/base/`). Ningún otro módulo arma SQL.

### 4.3 Seguridad y privacidad

11. Todo corre en la computadora de la persona. El servidor escucha solo en `127.0.0.1`.
12. Nada de telemetría, analítica, fuentes tipográficas, scripts ni imágenes de terceros en la interfaz.
13. Secretos solo en el Administrador de credenciales de Windows; nunca vuelven a la interfaz.
14. A la IA y a las fuentes externas no se manda nada que identifique a la persona: ni nombre, ni correo, ni
    montos en pesos, ni tenencias. A la IA, solo datos de mercado y porcentajes.
15. TLS siempre verificado. Agente de usuario genérico.
16. Órdenes a brokers: confirmación explícita por orden, entorno de prueba primero, límites por orden y por día,
    interruptor general apagado por defecto.

### 4.4 Desarrollo

17. Pruebas antes que código; ninguna etapa termina con pruebas en rojo.
18. Las pruebas no usan red real, ni IA real, ni broker real, ni los datos de la persona.
19. Interfaz, documentación, nombres de dominio y mensajes en español rioplatense. Identificadores técnicos
    de librerías en su idioma original.
20. Textos de la web siempre escapados: React escapa por defecto y está prohibido
    `dangerouslySetInnerHTML` (ver `07_frontend.md` §9).

## 5. Alcance de la versión 3

**Dentro:**

- Arquitectura en capas con dominio puro y probado (E1 a E3).
- Fuentes con caché fechada, descarga incremental, controles de calidad y procedencia (E4).
- Motor numérico vectorizado, rangos calibrados y prueba estadística de reglas (E5).
- Brokers de la persona con comisiones con fuente y rentabilidad neta en planes, compras y proyecciones (E5b).
- API local tipada con contrato OpenAPI, trabajos persistentes, progreso en vivo, señales de vida y la IA fuera
  del camino crítico (E6).
- Ventana nativa con instancia única, sin terminal ni servidor a la vista (E7a).
- Instalador propio, actualizaciones automáticas con canal local, datos en `%APPDATA%\Inversor` y desinstalación
  limpia (E7b).
- Secretos en el almacén de Windows, pasarela de IA con varios proveedores (niveles gratuito y pago, límites,
  reintentos, respaldo, caché, telemetría) y tope de gasto (E8a).
- Análisis con IA por secciones, en paralelo y medido con una evaluación de calidad (E8b).
- Interfaz nueva en React y TypeScript, con sistema de diseño propio, gráficos accesibles, editor de perfil,
  pantallas Informe del mes, Actividad y Costos y brokers (E9 a E11).
- Tenencias reales cargadas a mano o desde archivo del broker (E12).
- Órdenes a PPI en su entorno de prueba, con confirmación por orden (E13).
- Manual, firma opcional del ejecutable y versión 3.0.0 (E14).

**Fuera (no construir aunque parezca fácil):**

- Varios usuarios, cuentas, sincronización o nube.
- Operación automática, órdenes a mercado, apalancamiento, derivados, opciones, cripto fuera de un CEDEAR.
- Cálculo de impuestos (Ganancias, Bienes Personales). Se muestra un aviso; queda para una versión futura.
- Notificaciones push, aplicación móvil, servidor remoto.
- Leer solos los cuadros tarifarios de los brokers (descarga o lectura automática de sus páginas): las
  comisiones las carga el agente con fuente y las confirma la persona (`13` §4).
- Actualizaciones desde internet o una tienda: el canal es una carpeta local (`10` §7.1).
- Recomendaciones "personalizadas" en sentido legal: todo es una sugerencia generada por reglas, con el texto
  fijo del §8.

## 6. Atributos de calidad, en orden de prioridad

Cuando dos objetivos chocan, gana el de más arriba.

1. **Corrección de los números** (procedencia, determinismo, límites, sin mirar el futuro).
2. **Seguridad** (secretos, órdenes, superficie local).
3. **Honestidad** (decir lo que no se sabe, `s/d`, rangos calibrados, sin promesas).
4. **Claridad** para una persona no especialista.
5. **Mantenibilidad** (capas, tipos, pruebas, documentación).
6. **Velocidad** (presupuestos del §7).
7. **Estética** (dentro del sistema de diseño; nunca a costa de lo anterior).

## 7. Presupuestos de rendimiento

Medidos en la computadora de la persona, con su base real, en modo producción:

| Medida | Presupuesto |
|---|---|
| Doble clic en el icono → ventana con contenido | ≤ 2,5 s (sin descarga de datos) |
| Cambio de pantalla dentro de la app | ≤ 150 ms |
| Recalcular un plan al cambiar monto, plazo o riesgo (servidor) | ≤ 50 ms p95 |
| Recalcular un plan, de la tecla a la pantalla | ≤ 200 ms p95 |
| Simulación de 10 años, 3.000 caminos | ≤ 300 ms |
| Corrida mensual completa sin IA, con descarga | ≤ 3 min (la mayor parte es red) |
| Corrida mensual sin descarga (`--sin-bajar`) | ≤ 30 s |
| Primera señal del análisis con IA · primera sección lista (nivel pago) | ≤ 2 s · ≤ 45 s mediana |
| Análisis con IA completo (nivel pago) | ≤ 2,5 min mediana · ≤ 4 min p95 (`14` §5.5) |
| Tiempo máximo sin una señal en pantalla mientras algo corre | 5 s |
| Aplicar una actualización (cerrar, actualizar, volver a abrir) | ≤ 30 s, sin pasos de la persona |
| Memoria del proceso en reposo | ≤ 400 MB (incluida la vista web) |

## 8. Textos fijos

Estos textos aparecen tal cual, sin variaciones:

- Pie de la aplicación y de cada informe: **"Información automática con fines educativos. No es
  asesoramiento financiero. Las proyecciones son escenarios, no promesas."**
- Junto a cada plan: **"Sugerencia generada por reglas con los datos del día. No es asesoramiento
  financiero. Los rangos son escenarios, no promesas."**
- Junto a cualquier texto de IA: **"Redactado con IA a partir de los datos del sistema. Las cifras las pone
  el sistema, no la IA."**
- En la pantalla de órdenes: **"Cada orden se envía solo cuando la confirmás. Revisá instrumento, cantidad y
  precio antes de hacerlo."**
- Aviso de impuestos: **"Inversor no calcula impuestos. Consultá con un contador."**

## 9. Glosario (también se muestra en la interfaz)

| Término | Definición breve para la interfaz |
|---|---|
| Aporte | Lo que vas a invertir este mes, en pesos |
| CCL | Dólar contado con liquidación: el que se obtiene comprando un activo en pesos y vendiéndolo afuera en dólares. Es la referencia para medir todo en dólares |
| MEP | Dólar bolsa: comprar un bono en pesos y venderlo en dólares en el país |
| CEDEAR | Certificado que representa acciones o fondos del exterior y cotiza en pesos en Argentina |
| TIR | Rendimiento anual que paga un bono si lo tenés hasta el final y cobra todo lo prometido |
| Duración | Cuánto cae (en %) el precio de un bono si las tasas suben 1 punto. Más duración, más sensible |
| Paridad | Precio del bono sobre lo que vale "técnicamente" (capital pendiente más intereses corridos) |
| Spread | Rendimiento extra de un bono argentino sobre uno del Tesoro de EE.UU. del mismo plazo |
| Carry | Lo que se gana por el paso del tiempo (intereses, tasa) si los precios no se mueven |
| Letra | Título de corto plazo del Tesoro argentino en pesos |
| TNA / TEM | Tasa nominal anual / tasa efectiva mensual |
| Caución | Préstamo de muy corto plazo garantizado, que se opera en la bolsa |
| FCI | Fondo común de inversión |
| VaR 95% | La pérdida que no se supera en 95 de cada 100 escenarios |
| CVaR 95% | El promedio de pérdida en los 5 peores escenarios de cada 100. Es el "tope de pérdida" de los planes |
| Rango probable | Entre el escenario 10 y el 90 de cada 100: lo que debería contener 8 de cada 10 resultados |
| Prueba histórica | Simular la regla mes a mes en el pasado, sin ver el futuro y con costos |
| Corrida | Cada vez que se genera el informe del mes; queda guardada para siempre |
| Plan | Un reparto con plazo (3 o 6 meses) y nivel de riesgo (moderado o alto) |
| Procedencia | De dónde sale un número: fuente, fecha del dato y cuándo se obtuvo |
| s/d | Sin dato: la fuente no lo informó o es demasiado viejo para usarlo |
