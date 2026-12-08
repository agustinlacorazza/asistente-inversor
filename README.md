# Inversor — análisis y recomendación mensual

Programa local para ordenar la decisión de inversión de cada mes desde Argentina: descarga datos
públicos, calcula métricas, prueba reglas contra la historia, arma una cartera con límites estrictos,
proyecta escenarios y explica la situación del país y del mundo. Se usa en su propia ventana.

> No es asesoramiento financiero. Las proyecciones son escenarios, no promesas. No envía órdenes.

## Empezar

1. Necesitas **Python 3.10 o más nuevo**. No hay que instalar nada más.
2. Una sola vez, doble clic en
   [`software/Instalar accesos directos.bat`](software/Instalar%20accesos%20directos.bat); después abre
   **Inversor** desde su icono.
3. En la ventana, **Actualizar informe**.
4. Antes de tomar nada en serio, carga tu aporte y tu reparto en `software/datos/perfil_usuario.json`
   (ver el [manual](instrucciones/07_manual_de_uso.md)): los valores que trae son de ejemplo.

## Carpetas

| Carpeta | Qué hay |
|---|---|
| `software/` | Lo que usas: el programa de escritorio y los `.bat` de respaldo, el panel web (`web/`), tu base de datos (`datos/`) y los informes (`informes/`) |
| `codigo/` | El motor en Python (`inversor/`), la configuración (`config/`) y las pruebas (`tests/`) |
| `instrucciones/` | Manual de uso, cómo está construido y la especificación original |

## Líneas de comando

Desde la raíz del proyecto:

```powershell
python software/iniciar.py app
```

```powershell
python software/iniciar.py mensual
```

```powershell
python software/iniciar.py backtest
```

Pruebas (no usan la red ni gastan dinero), desde `codigo/`:

```powershell
python -m unittest discover -s tests -t .
```

## Documentación

- [Manual de uso](instrucciones/07_manual_de_uso.md)
- [Cómo quedó construido y qué falta](instrucciones/08_como_quedo_construido.md)
- [Especificación original](instrucciones/00_LEEME.md)
