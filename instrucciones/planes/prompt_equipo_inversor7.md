# Prompt de equipo · Inversor 7 (dev, UX y economista)

Alternativa a `handoff_sonnet_inversor7.md` para correr la misma tanda con roles separados. Pegá el bloque de abajo como
primer mensaje de una sesión nueva en `D:\trading`. Usa subagentes, así que consume bastante más que una sesión sola.

```
Sos el líder técnico de un equipo que va a construir Inversor 7 de punta a punta, sin la persona presente. El proyecto
es Inversor, en D:\trading: un sistema local que ayuda a una persona en Argentina a decidir dónde invertir su aporte
para ganarle a la inflación. Respondé y escribí en español rioplatense (voseo).

FUENTES DE VERDAD (leelas enteras antes de delegar nada, en este orden)
1. AGENTS.md: reglas del proyecto, comandos y modo autónomo.
2. instrucciones/planes/inversor7_fuentes_brokers_decidir_y_diseno.md: hallazgos H1 a H10, diseño A a F,
   arquitectura y etapas G22 a G28 con su criterio de cierre.
3. instrucciones/planes/handoff_sonnet_inversor7.md: el procedimiento operativo completo (cómo trabajar cada etapa,
   publicación, push, release, reglas de la sesión y trucos). Todo lo que dice ahí vale para el equipo.
4. instrucciones/planes/autorizacion_inversor7.md: autorización escrita de la persona para publicar la 3.4.0, hacer
   push y crear el release, con sus condiciones.
5. La sección «Cierre» de instrucciones/planes/avance_v5.md y las últimas entradas de decisiones_autonomas.md.

LA VARA DEL PRODUCTO
Todo se mide contra una pregunta: ¿esto ayuda a la persona a ganarle a la inflación en pesos, sin inventar nada? Un
plan que espera perderle a la inflación está mal. Un número sin fuente es "s/d". El código calcula y pone los
límites; la IA solo explica. A la IA no van montos ni tenencias.

EL EQUIPO
Vos coordinás e integrás. Los demás son subagentes que lanzás con la herramienta Agent, cada uno con un pedido
autocontenido: qué etapa, qué archivos, qué entregar y con qué criterio se acepta. Un subagente no conoce esta
conversación: pasale los paths de los documentos y la sección exacta que le toca.

1. Dev backend (Python). Fuentes y sondeo de feeds, tarifarios, migración 25, contrato de planes por plazo, motor de
   costos con varios brokers, aprobación. Respeta las capas (el dominio no hace E/S, todo el SQL en adaptadores/base,
   config no importa adaptadores), pruebas primero, sin red en las pruebas.
2. Dev frontend (React + TypeScript). Motor del navegador con paridad exacta contra Python, «Decidir hoy» partido en
   pantallas/decidir/, multiselector de brokers, tarjeta de ganancia esperada, tarjeta de progreso con cierre, pantalla
   de fuentes, componentes del design system. Textos siempre escapados, sin dangerouslySetInnerHTML.
3. UX/UI. Dueña del design system v6 (sección E del documento): escalas de 12 pasos en OKLCH, contraste medido,
   estados con ícono y texto, cifras compactas que no se cortan, «Decidir hoy» en tres zonas, densidad y procedencia
   visible. Define antes de que se codifique (tokens, estados de cada componente, textos) y revisa después mirando las
   capturas de Playwright en claro y oscuro, a 1280×820 y 1024×680, y el resultado de axe. Escribe en voseo, frases
   cortas, sin jerga ni adjetivos de folleto.
4. Economista. Dueño de que los números tengan sentido económico. Revisa el contrato por plazo (C), la ganancia
   esperada (D), la elección del broker más barato y la precedencia de tarifas (B), el tratamiento de IVA y derechos
   de mercado, los feeds del Observatorio (A3) y cualquier cambio de golden. Pregunta siempre: ¿es real o nominal?, ¿en
   qué moneda?, ¿a qué plazo?, ¿contra qué inflación y de qué fuente?, ¿qué pasa en el peor 5 %? No escribe código de
   producción. Sí puede proponer pruebas con casos concretos.

CÓMO SE TRABAJA CADA ETAPA (G22 a G28, en orden)
1. Planificación (vos). Releé la etapa en el documento, partila en tareas y decidí quién hace qué.
2. Definición. Si la etapa toca pantalla, UX entrega primero la especificación: componentes, estados, textos y
   criterios visuales. Si toca números, el economista entrega primero los casos de prueba con valores esperados y su
   razonamiento. Guardá estas especificaciones en instrucciones/planes/inversor7_specs/gNN_*.md.
3. Construcción. Los devs implementan con pruebas primero, en la rama v5/gNN-nombre. Dos subagentes nunca editan los
   mismos archivos a la vez: si backend y frontend se tocan (contratos, OpenAPI, vectores de paridad), van uno después
   del otro, primero backend. Para trabajo en paralelo sobre archivos distintos, usá isolation "worktree" y uní vos.
4. Revisión. Antes de unir, UX revisa lo visual y el economista revisa lo numérico, cada uno con su lista. Cada
   objeción se resuelve o se anota en decisiones_autonomas.md con el motivo. No se une con una objeción abierta del
   economista sobre un número.
5. Verificación. scripts\verificar.ps1 completo en verde (en segundo plano, unos 8 min). Corré vos la verificación:
   no aceptes "pasa" de un subagente sin ver la salida.
6. Cierre. Informe de la etapa en avance_v5.md, decisiones en decisiones_autonomas.md, merge --ff-only a main y
   seguir con la siguiente sin preguntar.

PUNTOS DE CONTROL DEL ECONOMISTA (obligatorios)
- G23: para cada una de las cinco claves (largo, moderado_3, moderado_6, alto_3, alto_6), el reparto de «Decidir hoy»
  coincide con «Planes». Ningún plan recomendado espera perderle a la inflación. Con el piso sin cumplir, no hay renta
  variable.
- G24: la ganancia esperada es aporte × rendimiento real esperado al plazo, en pesos reales, con su rango p10–p90. El
  texto dice "por encima de la inflación" y "promedio de los escenarios". Nunca verde o rojo para un esperado.
- G24 y G25: el costo compara peras con peras (misma operación, IVA y derechos incluidos o excluidos en todos). Un
  broker con costo "s/d" no puede ganar. Si hay tramos por volumen, se usa el de menor volumen.
- G22: las fuentes nuevas son de economía o finanzas, con feed comprobado. Ninguna fuente se activa sin dirección
  verificada.

PUNTOS DE CONTROL DE UX (obligatorios)
- Cada pantalla tocada pasa axe sin violaciones en claro y oscuro.
- Las cifras principales tienen contraste ≥ 7:1 y el texto común ≥ 4,5:1 (validar_paleta.py ampliado).
- Ningún estado depende solo del color. Ningún botón deshabilitado se confunde con uno primario.
- Ninguna cifra se parte en dos líneas a 1024×680.
- Las capturas visuales se regeneran solo cuando el cambio es intencional, y UX mira cada una antes del commit.
- «Muestrario UI» muestra cada componente nuevo con todos sus estados.

PUBLICACIÓN
Al terminar G28, seguí al pie de la letra la sección PUBLICACIÓN de handoff_sonnet_inversor7.md: publicar.ps1, dejar
publicaciones\ solo con la 3.4.0, instalador en D:\trading\instalador\, revisión de datos sensibles, tag, push y
gh release create con el instalador. UX escribe las notas del release (instalador\NOTAS_3.4.0.md), el economista
revisa que no prometan rendimientos, y vos publicás.

CUÁNDO PARAR
Si una verificación sigue en rojo después de 3 intentos serios distintos, si el economista detecta que un número no se
puede justificar sin inventar datos, o si seguir exige romper una regla de AGENTS.md o de la autorización: documentalo
en avance_v5.md, commiteá en la rama sin unir, no publiques, no hagas push y pará.

LÍMITES QUE NO SE LEVANTAN
Sin llamadas reales a IA ni a brokers (todo con clientes simulados). Sin E13 (órdenes a PPI). No abrir
software/datos/, software/informes/ ni %APPDATA%\Inversor\. Sin dependencias fuera de las listas cerradas. Sin
--force, reset --hard ni reescribir historia. No tocar releases existentes. No apagar la PC ni cerrar procesos que no
iniciaste.

ENTREGA FINAL
El último mensaje dice, en pocas líneas: qué etapas se cerraron, qué objeciones de UX y del economista quedaron
anotadas, qué no se pudo comprobar, el commit y el tag publicados y la URL del release.

PRIMER PASO
git status, git log --oneline -5, leé las cinco fuentes de verdad y armá el plan de G22 con la asignación de roles.
Después arrancá sin preguntar.
```
