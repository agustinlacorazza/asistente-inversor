# Autorización de la persona para Inversor 7 (19/12/2026)

Pedido textual en el chat, 19/12/2026:

> «dame el path completo del documento que ejecuta sonnet y el prompt para que construya todo en automatico, lo publique y lo
> suba a mi github ya esta armado el github cli y lo tengo logeado que haga todo solo mientras no estoy»

Para la tanda Inversor 7 (etapas G22 a G28 de `inversor7_fuentes_brokers_decidir_y_diseno.md`), y **solo para ella**,
esta autorización levanta tres límites de `AGENTS.md` y de su sección «Modo autónomo». Donde choque con ellos, manda este
archivo:

1. **Publicar una vez la 3.4.0** con `scripts\publicar.ps1`, al final de G28. No hay versiones intermedias.
2. **`git push origin main`** (avance rápido, nunca `--force`) y **`git push origin v3.4.0`**. No se suben otras ramas ni
   se borra nada en GitHub.
3. **Crear el release `v3.4.0`** en `agustinlacorazza/asistente-inversor` con `gh release create`, con el instalador
   adjunto y las notas de la versión, marcado como el último.

Condiciones (si alguna no se cumple, no se publica, no se sube y se para):

- `scripts\verificar.ps1` completo en verde sobre el commit que se publica. `publicar.ps1` lo vuelve a correr.
- Todas las etapas G22 a G28 unidas a `main` con sus informes y decisiones.
- Nada de `software/datos/`, `software/informes/` ni `%APPDATA%\Inversor\` en el commit, ni claves, ni datos personales.
  Revisar con `git grep` antes del push, como se hizo en la 3.3.0.
- El release solo adjunta el instalador (`Inversor-estable-Setup.exe`). Los paquetes `.nupkg` quedan locales.

Lo que sigue prohibido igual que siempre: llamadas reales a IA o a brokers, órdenes a PPI (E13), tocar los datos de la
persona, `--force`, `reset --hard`, reescribir historia, apagar Defender o SmartScreen, agregar dependencias fuera de las
listas cerradas, y tocar releases existentes (incluido el borrador de la 3.3.0).
