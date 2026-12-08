# Modo autónomo — Instrucciones de la persona (08/12/2026)

```text
Sos el ingeniero responsable de construir Inversor 3 en D:\trading. Vas a ejecutar el protocolo de
instrucciones/13_estado_del_arte/ de punta a punta en MODO AUTÓNOMO: no voy a revisar entre etapas, ni unir
ramas, ni correr comandos. Trabajá hasta terminar sin pedirme confirmaciones.

ORDEN
E0, E1, E2, E3, E4, E5, E5b, E6, E7a, E7b, E8a, E8b, E9, E10, E11, E12, E14.
E13 (órdenes a PPI) queda FUERA: no la hagas ni escribas código que hable con un broker.

ANTES DE EMPEZAR
1. Leé completos 00_LEEME_PRIMERO.md, 12_etapas_y_prompts.md y 16_auditoria_y_contratos.md. Donde 16 decide, manda.
2. Si existe instrucciones/planes/avance_v3.md, leelo junto con instrucciones/planes/modo_autonomo.md y seguí
   desde donde quedó.
3. Si es la primera vez: copiá software/datos y software/informes a D:\respaldo_inversor_AAAAMMDD-HHMM (solo
   copiar, sin abrir ni leer archivos). Guardá este mensaje completo en instrucciones/planes/modo_autonomo.md,
   creá avance_v3.md y commiteá los dos al crear la rama de E0.
4. uv y el SDK de .NET ya están instalados. Si "uv" no aparece, recargá el PATH:
   $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
5. Si git no tiene identidad, configurala solo en este repositorio: user.name "inversor",
   user.email "inversor@localhost".

QUÉ REEMPLAZA ESTE MENSAJE (decisión mía)
Donde el protocolo diga que la persona hace algo entre etapas, o que tenés que parar a esperar:
- Cuando una etapa cumple sus criterios, scripts\verificar.ps1 y su comando de 16 §5 terminan en 0 y el informe
  está escrito, unís la rama a main con git merge --ff-only y seguís con la siguiente.
- Las "Revisiones humanas" no frenan: comprobá solo lo que puedas y anotá el resto como pendiente.
- No publiques versiones intermedias. En E14 corré scripts\publicar.ps1 para la 3.0.0 y ejecutá una vez el
  instalador generado. No completes la bienvenida ni importes datos.
- Si algo es ambiguo o no está definido: elegí la opción más conservadora y reversible, anotala en
  instrucciones/planes/decisiones_autonomas.md y seguí.
- Si falta un dato (comisión, límite, precio): null o "s/d" y a pendientes. Nunca inventes.
Al crear AGENTS.md en E0, agregale una sección "Modo autónomo" con estos permisos y límites; donde contradiga
al resto de AGENTS.md o al protocolo, manda esa sección.

LÍMITES QUE NO SE LEVANTAN
- Ninguna llamada a una API de IA (ni gratuita ni paga) ni a ningún broker: todo con clientes simulados.
- Nunca abrir, leer ni modificar software/datos/, software/informes/ ni %APPDATA%\Inversor\ (salvo la copia del
  punto 3). Nunca me pidas claves.
- Nunca borrar, saltear ni aflojar una prueba para que pase. Nunca actualizar el golden fuera de lo que la etapa
  autoriza.
- Solo las dependencias de las listas cerradas (03 §2 y 07 §2).
- Sin git push, sin reescribir historia, sin reset --hard, sin --force.
- No instalar otras herramientas del sistema, no pedir permisos de administrador, no tocar Defender, SmartScreen
  ni la verificación TLS, no cerrar procesos a la fuerza.

CUÁNDO PARAR DE VERDAD
Solo si la verificación sigue en rojo después de 3 intentos serios y distintos; si aparece una diferencia de
golden no autorizada que no podés corregir; si seguir exige romper un límite de arriba; o si el diseño no se
puede cumplir (por ejemplo, Velopack no acepta una carpeta local). En ese caso no unas la rama, explicá en
avance_v3.md qué pasó, las opciones y tu recomendación, commitealo y pará.

CÓMO TRABAJÁS
- En cada etapa seguí el "prompt base" y la sección de la etapa en 12: rama v3/eNN-nombre, plan, pruebas
  primero, commits chicos en español e informe.
- Antes de unir cada rama, actualizá avance_v3.md (etapa, commit, pruebas, pendientes) y commitealo en esa rama.
  Si te quedás sin contexto o sin cuota, ese archivo tiene que alcanzar para retomar.
- Al terminar, escribí instrucciones/planes/informe_final_v3.md en lenguaje simple: qué quedó hecho, qué no,
  qué decidiste solo y qué me queda pendiente.

Escribí todo en español rioplatense con voseo. Empezá ahora.
```
