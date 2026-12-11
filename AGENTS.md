# Inversor

Sistema local de análisis y recomendación de inversiones para una persona en Argentina: se corre bajo demanda,
cuando quieras, no solo una vez al mes (cada corrida actualiza el sistema con los datos del momento).
Responder y escribir interfaz, documentación y mensajes en español rioplatense (voseo).

## Mapa

- `codigo/inversor/` motor y servidor (Python; dependencias en `pyproject.toml`, lista cerrada).
- `codigo/config/` perfil, universo, cronogramas de bonos y planes (JSON + esquemas).
- `codigo/tests/` pruebas sin red, sin IA real y sin datos de la persona.
- `interfaz/` interfaz en React + TypeScript (desde la etapa E9); se construye en `software/web/`.
- `software/` lanzador de desarrollo (`Inversor.pyw`) e íconos; `software/datos/` y `software/informes/` son datos
  de la persona (los de la versión anterior a E7b).
- `empaquetado/` ejecutable e instalador (PyInstaller + Velopack); `publicaciones/` versiones publicadas (no va a
  git); `%APPDATA%\Inversor\` datos de la persona en la app instalada (nunca se toca).
- `instrucciones/13_estado_del_arte/` protocolo de la versión 3 (leer `00_LEEME_PRIMERO.md` antes de trabajar).
  Instalador y actualizaciones: `10`. Brokers y comisiones: `13`. Informe con IA y Actividad: `14`. Pasarela de
  IA con varios proveedores, cuotas y respaldo: `15`. Decisiones cerradas, contratos de datos, blindajes de
  seguridad y comando de verificación de cada etapa: `16` (manda donde decide).
- `instrucciones/08_como_quedo_construido.md` y `12_planes_3_y_6_meses.md`: referencia de fórmulas.
- `ESTADO.md`: qué está hecho y qué falta.

## Comandos

- Verificación completa: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1` (rápida:
  agregar `-Rapido`). Comando propio de cada etapa: `16_auditoria_y_contratos.md` §5.
- Pruebas de Python: `uv run pytest`.
- Aplicación en desarrollo: `scripts/abrir_desarrollo.ps1` (o `uv run inversor app`).
- Informe sin descargar: `uv run inversor mensual --sin-bajar`.
- Ejecutable de prueba: `scripts/empaquetar.ps1`. Prueba de instalar y actualizar:
  `scripts/probar_actualizacion.ps1`. Publicar una versión: `scripts/publicar.ps1` (solo la persona).

## Reglas

- El código calcula y pone los límites; la IA solo explica y propone dentro de bandas que el código valida.
- Todo número sale de la base o de una fuente citada y viaja con su procedencia. Si falta un dato: "s/d", nunca
  un valor inventado.
- Una regla de inversión solo se usa si aprueba la prueba histórica; no se ajustan parámetros para que apruebe.
- Mismas entradas, mismo resultado; azar solo con semilla fija.
- Fechas en hora de Buenos Aires (`America/Argentina/Buenos_Aires`). Todo el SQL en `adaptadores/base/`.
- Nunca pisar ni borrar corridas, recomendaciones, planes, órdenes ni auditoría.
- Un fallo de una fuente no detiene la corrida; se usa el último dato guardado y se dice su fecha.
- No desactivar la verificación TLS. No poner datos personales en pedidos a servicios externos.
- A la IA solo van datos de mercado y porcentajes: nunca montos de la persona, tenencias ni datos que la
  identifiquen.
- No hacer llamadas pagas a la API de IA sin permiso: las pruebas usan clientes simulados.
- No enviar órdenes a ningún broker sin confirmación explícita por orden; PPI, primero en su entorno de prueba.
  Sin permiso, no llamar a PPI.
- Claves y secretos: solo en el Administrador de credenciales de Windows; nunca al navegador después de
  enviarlas, al registro, a los informes ni a la IA. Nunca pedir claves en el chat.
- `software/datos/` y `software/informes/` no se suben a git y no se usan en pruebas. `%APPDATA%\Inversor\` y la
  instalación real no se tocan nunca: las pruebas usan carpetas temporales e `InversorPrueba`.
- Nunca publicar una versión sin la persona. Nunca apagar Defender, SmartScreen o Smart App Control ni agregar
  exclusiones.
- Comisiones y límites de los proveedores de IA: nunca inventados; con fuente citada o `null` ("s/d").
- Todo pedido a la IA pasa por `PasarelaIA` (limitador, reintentos, respaldo, tope de gasto); ningún caso de uso
  llama a un SDK directo.
- Textos de la interfaz siempre escapados: prohibido `dangerouslySetInnerHTML` e `innerHTML`.
- Dependencias: solo las de las listas cerradas (`13_estado_del_arte/03_backend.md` §2 y `07_frontend.md` §2);
  otra exige un ADR aprobado.
- Trabajo por etapas en ramas `v3/eNN-...`, pruebas primero, `scripts/verificar.ps1` en verde, informe y parar.
  Nunca unir a `main` sin la persona.

## Modo autónomo

Esta sección refleja la autorización explícita de la persona del 08/12/2026 (`instrucciones/planes/modo_autonomo.md`)
para ejecutar Inversor 3 de punta a punta; **donde contradiga al resto de `AGENTS.md` o al protocolo, manda esta sección**:

- **Orden de etapas:** `E0, E1, E2, E3, E4, E5, E5b, E6, E7a, E7b, E8a, E8b, E9, E10, E11, E12, E14`. **E13 (órdenes a PPI) queda fuera**: no implementarla ni escribir código que hable con un broker.
- **Unión de ramas y continuidad:** cuando una etapa cumple sus criterios, `scripts\verificar.ps1` y su comando de `16_auditoria_y_contratos.md` §5 terminan en `0` y el informe de la etapa + `instrucciones/planes/avance_v3.md` están commiteados, unir la rama `v3/eNN-...` a `main` con `git merge --ff-only` y seguir con la etapa siguiente sin pedir confirmación.
- **Revisiones humanas:** no frenan; verificar todo lo automatizable o comprobable localmente y anotar el resto como pendiente en `avance_v3.md`.
- **Publicación e instalador:** no publicar versiones intermedias en `publicaciones/`. Solo en `E14` correr `scripts\publicar.ps1` para la `3.0.0` y ejecutar una vez el instalador generado (sin completar la bienvenida ni importar datos).
- **Ambigüedades y datos faltantes:** ante algo ambiguo o no definido, elegir la opción más conservadora y reversible y registrarla en `instrucciones/planes/decisiones_autonomas.md`. Si falta un dato (comisión, límite, precio), dejar `null` o `"s/d"` y anotarlo en pendientes; nunca inventar.
- **Límites que no se levantan:**
  - Ninguna llamada real a una API de IA (ni gratuita ni paga) ni a ningún broker: todo con clientes simulados.
  - Nunca abrir, leer ni modificar `software/datos/`, `software/informes/` ni `%APPDATA%\Inversor\`. Nunca pedir claves.
  - Nunca borrar, saltear ni aflojar una prueba para que pase, ni actualizar el golden fuera de lo que la etapa autoriza.
  - Solo dependencias de las listas cerradas (`03_backend.md` §2 y `07_frontend.md` §2).
  - Sin `git push`, sin reescribir historia, sin `git reset --hard`, sin `--force`.
  - No instalar herramientas del sistema, no pedir permisos de administrador, no tocar Defender/SmartScreen ni la verificación TLS, no cerrar procesos a la fuerza.
- **Cuándo parar:** solo si una verificación sigue en rojo tras 3 intentos serios distintos, si hay una diferencia de golden no autorizada imposible de corregir, si continuar exige romper un límite anterior o si el diseño no se puede cumplir (documentando en `avance_v3.md`, commiteando en la rama sin unir a `main` y parando).
