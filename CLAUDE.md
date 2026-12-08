# Inversor

Sistema local de análisis y recomendación mensual de inversiones para un usuario en Argentina.
Responder y escribir interfaz y documentación en español.

## Mapa

- `codigo/inversor/` motor (Python 3.10+, **solo biblioteca estándar**; `anthropic` opcional para la IA).
- `codigo/config/` perfil, universo y cronogramas de bonos (JSON).
- `codigo/tests/` pruebas sin red.
- `software/web/` panel (HTML, CSS, JS sin librerías ni CDN).
- `instrucciones/08_como_quedo_construido.md` arquitectura, diferencias con el plan y pendientes.
- `instrucciones/09` a `11`: plan de la versión 2 (app de escritorio, PPI, cartera real), con etapas y prompts.
- `instrucciones/12`: planes deterministas a 3 y 6 meses (riesgo moderado y alto) e inicio interactivo, etapas P1 a P9.

## Comandos

- Pruebas: desde `codigo/`, `python -m unittest discover -s tests -t .`
- Panel: `python software/iniciar.py app` (reiniciar tras cambiar código Python)
- Informe sin descargar: `python software/iniciar.py mensual --sin-bajar`
- Sintaxis del JS: `node --check software/web/app.js`

## Reglas

- El código calcula y pone los límites; la IA solo explica y propone dentro de bandas.
- Todo número sale de la base o de una fuente citada. Si falta un dato: "s/d", nunca un valor inventado.
- Una regla de inversión solo se usa si aprueba el backtest.
- Fechas en horario de Buenos Aires. Todo el SQL en `db.py`. Nunca pisar corridas anteriores.
- Un fallo de una fuente no detiene la corrida.
- No desactivar la verificación TLS. No poner datos personales en pedidos a servicios externos.
- No hacer llamadas pagas a la API sin permiso: las pruebas de IA usan un cliente simulado.
- No enviar órdenes a ningún broker sin confirmación explícita por orden; PPI, primero en prueba.
- Claves de brokers: solo cifradas (DPAPI) en `software/datos/secretos/`; nunca al navegador, al registro,
  a los informes ni a la IA. Nunca pedir claves en el chat. Sin permiso, no llamar a PPI real.
- `software/datos/` y `software/informes/` son datos del usuario: no se suben a git.
- Textos de la web siempre escapados (`esc`) antes de insertarlos en HTML.
