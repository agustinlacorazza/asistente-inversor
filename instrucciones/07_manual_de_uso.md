# 07 · Manual de uso

## Abrir el programa

**La primera vez:** doble clic en `software\Instalar accesos directos.bat`. Crea en el Escritorio y en el
menú Inicio dos accesos con icono propio:

- **Inversor**: abre el panel en su propia ventana, sin consola ni barra de direcciones.
- **Inversor · Generar informe**: abre la ventana y genera el informe del mes (sin IA).

Puedes anclarlos a la barra de tareas. Para cerrar, cierra la ventana: el programa se apaga solo a los
pocos segundos (si está generando un informe, primero lo termina). Abrirlo de nuevo no duplica nada.
Si había quedado abierto desde antes de una actualización, el icono lo cierra y abre la versión nueva; si
justo está generando un informe, lo deja terminar y te avisa.
Solo se puede entrar desde tu propia PC.

La ventana usa Edge (o Chrome) con un perfil aparte, guardado en `software\datos\ventana\`, que no inicia
sesión con tu cuenta ni se mezcla con tu navegador.

Para quitar los accesos:

```powershell
python D:\trading\software\Inversor.pyw --quitar
```

Los archivos `Abrir Inversor.bat` y `Generar informe del mes.bat` siguen funcionando como respaldo. Si
mueves la carpeta del proyecto, vuelve a ejecutar el instalador.

## La rutina de cada mes

1. **Actualizar informe** (arriba a la derecha), con "Descargar datos nuevos" marcado. Hazlo en un día
   hábil entre las 11 y las 17 para tener precios y cauciones del momento.
2. Lee los **avisos** amarillos. Si hay uno rojo, no hay recomendación: faltan datos críticos.
3. Revisa **Este mes**: reparto, qué comprar, por qué, riesgos y cambios contra el mes anterior.
4. Mira **Argentina** y **Mundo** (último mes y último año).
5. Si estás de acuerdo, **Marcar como revisada** y compra tú en el broker (Balanz, Cocos, PPI…),
   confirmando cada precio.
6. Cada tanto, mira **Historial**: cómo le fue a lo recomendado contra el S&P 500.

## Probar montos y niveles de riesgo (Este mes)

- **Monto:** escribe el que quieras, en `$` o `US$`; el reparto, el riesgo y las compras cambian mientras
  escribes. **Enter** lo guarda como tu aporte del mes; **Escape** vuelve al anterior.
- **Plan:** *Largo plazo* es la recomendación mensual de siempre. *Moderado* y *Alto* arman un plan a 3 o 6
  meses.
- **Riesgo que aceptas:** cuánto estás dispuesto a perder, en promedio, en el 5% de los peores casos. El
  máximo lo fija el plan.
- **Ajustar a mano:** mueve cada clase; el candado la deja fija. Si pasas un límite se marca en rojo y no se
  puede guardar.
- **Guardar este plan** lo anota para seguirlo. **Copiar órdenes** te deja la lista para cargarla en tu
  broker. El programa no envía órdenes.

La primera vez, si no ves estos controles, aprieta **Armar los planes** (tarda un par de minutos).

## La pestaña Planes

Muestra de dónde sale cada número: composición, cuánto rinde cada nivel de riesgo, cómo puede evolucionar,
por qué cada peso (datos, cálculo, regla), qué tendría que pasar para perder, fechas, cuándo revisar y la
**prueba histórica**. Léela antes de confiar: dice si el plan le habría ganado a su referencia.

Abajo quedan los planes guardados. Cuando vence un plazo, la siguiente actualización calcula cómo le fue y
lo suma a **Cuánto acertó el sistema**. Si un plan que guardaste necesita revisión (saltó el dólar, subió el
riesgo país, venció una letra), aparece un aviso en **Este mes**.

Son sugerencias calculadas por reglas, no asesoramiento, y los rangos no son promesas.

Desde la terminal:

```powershell
python D:\trading\software\iniciar.py plan --riesgo moderado --meses 6 --monto 1000000 --sin-bajar
```

```powershell
python D:\trading\software\iniciar.py plan validar
```

## Tu perfil: `software\datos\perfil_usuario.json`

`codigo\config\perfil.json` trae valores de **ejemplo**; no lo edites. Crea el archivo
`software\datos\perfil_usuario.json` (por ejemplo con el Bloc de notas) y escribe **solo lo que quieras
cambiar**. No se sube a git y quita el cartel de "perfil de ejemplo". Lo más simple:

```json
{ "aporte_mensual_ars": 750000 }
```

Si cambias el porcentaje de una clase con instrumentos (mercado amplio, tecnología, energía o refugio),
cambia también sus instrumentos para que sumen lo mismo, y el reparto total tiene que sumar 100:

```json
{
  "aporte_mensual_ars": 750000,
  "asignacion": { "mercado_amplio": 40, "pesos": 10 },
  "vehiculos": { "mercado_amplio": { "SPY": 25, "VEA": 15 } }
}
```

Si algo no cierra, el informe no se genera y el mensaje dice qué corregir. Los campos:

| Campo | Qué es |
|---|---|
| `aporte_mensual_ars` | Cuánto inviertes por mes, en pesos |
| `asignacion` | Reparto objetivo en %. Tiene que sumar 100 |
| `vehiculos` | Con qué instrumentos se cubre cada clase y con qué peso. La suma de cada clase debe coincidir con `asignacion` |
| `limites` | Topes que el programa nunca pasa |
| `bonos`, `pesos` | Reglas para elegir bonos y letras (plazo, volumen, duración) |
| `backtest` | Costo por operación y exigencia para aprobar una regla |
| `proyecciones` | Supuestos de la simulación y caídas de las pruebas de estrés |
| `ia` | Modelo, cantidad de búsquedas, sitios permitidos y precios para estimar el costo |

Guarda el archivo y vuelve a generar el informe (puedes desmarcar "Descargar datos nuevos").

El programa **no conoce tus tenencias**: reparte el aporte del mes según los pesos objetivo. Si tu
cartera ya está muy cargada de algo, tenlo en cuenta al comprar.

## Otros archivos de configuración

- `universo.json`: qué se sigue (ETF, acciones, indicadores, variables del BCRA). Para agregar un ETF,
  súmalo a `renta_variable` con su nombre y tema.
- `bonos.json`: cronogramas de pago de los bonos. Los marcados con `"verificado": false`
  (2038, 2041 y 2046) hay que revisarlos contra el prospecto antes de confiar en su TIR.
- `planes.json`: límites y supuestos de los planes a 3 y 6 meses. Para cambiar algo, escribe solo eso en
  `software\datos\planes_usuario.json`.

## Análisis con IA (opcional, tiene costo)

Sin IA el informe funciona completo: los textos salen de reglas. Con IA, además, agentes leen noticias,
proponen ajustes dentro de las bandas, cuestionan el riesgo, redactan y verifican. Puedes usar **Claude,
OpenAI o Gemini**: se elige una por informe.

Las tres cuentas se pagan aparte de las suscripciones de claude.ai, ChatGPT o Gemini, y se usan con una clave
que creas tú. **No pegues claves ni códigos en ningún chat.**

### Preparar la que quieras usar

**OpenAI** (no hay que instalar nada): crea la clave en <https://platform.openai.com/api-keys> y guárdala
como variable de entorno `OPENAI_API_KEY`.

**Gemini** (no hay que instalar nada): crea la clave en <https://aistudio.google.com/apikey> y guárdala como
variable de entorno `GEMINI_API_KEY`.

Para crear la variable, abre el cuadro de Windows, toca "Nueva" y pon el nombre y la clave:

```powershell
rundll32 sysdm.cpl,EditEnvironmentVariables
```

Después **cierra y vuelve a abrir Inversor** (si no la toma, cierra la sesión de Windows y vuelve a entrar).
El programa no guarda la clave ni la muestra: solo dice si está.

**Claude** necesita además un paquete (una sola vez, desde `D:\trading`; si ya existe `.venv` con
`anthropic`, salta este paso):

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install anthropic
```

Su credencial:

- Opción recomendada: `ant auth login` (inicia sesión en la Consola de Claude desde el navegador, sin
  crear claves). `ant` es la línea de comandos de Anthropic; en Windows se instala con
  `go install github.com/anthropics/anthropic-cli/v2/cmd/ant@latest` o desde los
  [zips publicados](https://github.com/anthropics/anthropic-cli/releases).
- Alternativa: crear una clave en <https://platform.claude.com/settings/keys> y guardarla como variable
  de entorno `ANTHROPIC_API_KEY`.

**Si usas Claude Code:** si avisa que su propio `/login` está por vencer o venció, ejecuta `/login`
antes de seguir. Si no, Claude Code puede pasar a usar esta otra sesión sin preguntar: la conversación
se enviaría a la organización de la Consola y se te cobraría allí.

### Usarla

En "Actualizar informe", marca "Sumar análisis con IA" y elige en "IA a usar". El panel recuerda la última
elección y avisa si a una le falta la clave. Desde la terminal:

```powershell
.venv\Scripts\python.exe software\iniciar.py mensual --ia gemini
```

Valen `claude`, `openai` y `gemini`; sin nombre se usa la del perfil. El informe dice con cuál se hizo.

### Modelos, costo y diferencias

| IA | Modelo por defecto | Precio de lista por millón (entrada / salida), al 08/12/2026 |
|---|---|---|
| Claude | `claude-opus-5-5` | US$4 / US$20 |
| OpenAI | `gpt-6.2-sol` | US$2 / US$10 |
| Gemini | `gemini-4-hydrogen` | US$1,50 / US$7,50 |

Las búsquedas se cobran aparte. El costo estimado de cada informe se muestra en pantalla y queda en la base.
Para Claude la estimación previa es de US$3 a 8 por informe. **Ninguna de las tres se probó con una corrida
real**, así que mira el costo de la primera. Con Gemini el estimado usa el precio pago aunque estés en el
nivel gratuito; revisa en las condiciones de Google qué hacen con lo que envías en ese nivel. Lo que se envía
son datos de mercado, los pesos sugeridos y los límites en porcentaje: nunca montos ni tus datos personales.

**Gemini no permite limitar la búsqueda a los sitios del perfil** (Claude y OpenAI sí): puede leer cualquier
página. Sus fuentes aparecen con el nombre del sitio y el enlace pasa por Google.

Para cambiar de modelo o la IA por defecto, en `software\datos\perfil_usuario.json` (si cambias el modelo,
cambia también sus precios):

```json
{
  "ia": {
    "proveedor": "openai",
    "openai": {
      "modelo": "gpt-6.2-astra",
      "precios": { "entrada_usd_por_millon": 8, "salida_usd_por_millon": 40, "busqueda_usd_por_mil": 10 }
    }
  }
}
```

## Generarlo solo cada mes (opcional)

Este comando crea una tarea de Windows que genera el informe (sin IA) el día 2 de cada mes a las 12:00.
Ejecútalo tú si lo quieres:

```powershell
schtasks /create /tn "Inversor mensual" /sc monthly /d 2 /st 12:00 /tr "D:\trading\.venv\Scripts\python.exe D:\trading\software\iniciar.py mensual"
```

Si mueves el proyecto o no tienes `.venv`, ajusta las rutas. Para quitar la tarea:

```powershell
schtasks /delete /tn "Inversor mensual"
```

## Tus datos

Todo queda en tu PC, en `software\datos\inversor.db` y `software\informes\`. Ninguna de las dos carpetas
se guarda en git. Para empezar de cero, borra `inversor.db` con el programa cerrado.

Antes de cada informe el programa copia la base a `software\datos\copias\` y guarda las últimas 12 (cada
una pesa como la base, hoy unos 35 MB). Cuando una versión nueva cambia la base, deja además una copia
`antes-de-migrar-…`. Para volver a una copia: cierra el programa, borra `inversor.db`, `inversor.db-wal` e
`inversor.db-shm` si existen, y copia la elegida con el nombre `inversor.db`. Para un respaldo fuera de la
PC, copia `datos\` e `informes\`.

## Problemas comunes

| Qué pasa | Qué hacer |
|---|---|
| "Informe parcial" | Alguna fuente no respondió. Mira **Datos y perfil** y vuelve a intentar más tarde |
| Caución vacía | El mercado estaba cerrado |
| "No alcanza para 1 unidad" | El CEDEAR cuesta más que la parte del aporte: acumúlalo o cambia de instrumento |
| Aparece "No se pudo abrir Inversor" | El detalle queda en `software\datos\registro.log` |
| El icono no hace nada | Vuelve a ejecutar el instalador; si sigue, usa `Abrir Inversor.bat` para ver el error |
| La ventana negra del `.bat` se cierra sola | Ejecuta `python software\iniciar.py` desde una terminal para ver el error |
| Cambié el código y no se nota | Cierra todas las ventanas del programa (también la negra, si la hay) y vuelve a abrirlo |
