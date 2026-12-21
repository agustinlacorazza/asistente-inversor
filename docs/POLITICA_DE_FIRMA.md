# Política de firma de código

Esta política describe cómo se firman los instaladores de Inversor, para que quien los descargue sepa qué esperar.

## Estado actual

Hasta la versión 3.5.0 **los instaladores no están firmados**. Windows muestra una advertencia de SmartScreen al ejecutarlos
(«Más información» → «Ejecutar de todas formas»). El código es abierto, está en este repositorio y cada versión se publica en la
[página de versiones](https://github.com/agustinlacorazza/asistente-inversor/releases).

Se está gestionando la firma gratuita de la fundación SignPath para proyectos de código abierto. Mientras no esté aprobada, no
se publica nada con la leyenda de firma. Cuando lo esté, las versiones firmadas llevarán esta leyenda:

> Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

## Qué se firma

- Solo el ejecutable `Inversor.exe`, sus bibliotecas propias y el instalador, **compilados desde el código de este repositorio**.
- Nunca se firma nada compilado a mano en otra computadora ni archivos de terceros que no estén en el repositorio o en el lockfile
  (`uv.lock`, `package-lock.json`).
- La compilación sale de una ejecución automática del flujo de trabajo `.github/workflows/firmar-y-publicar.yml`, a partir de una
  etiqueta de versión (`vX.Y.Z`) sobre la rama `main`.

## Roles

| Rol | Quién |
|---|---|
| Mantenedor y autor | la persona dueña del repositorio, [agustinlacorazza](https://github.com/agustinlacorazza) |
| Revisión y aprobación de cada firma | la misma persona; cada firma se aprueba a mano en SignPath. |

Quien participe con cambios los propone por pull request; solo el mantenedor los une a `main`. La cuenta de GitHub y la de SignPath
usan verificación en dos pasos.

## Privacidad

El programa corre en tu computadora y guarda tus datos en `%APPDATA%\Inversor\`. Pide datos públicos a las fuentes que figuran en el
README. Si configurás una IA, le envía solo datos de mercado y porcentajes, nunca tus montos, tus tenencias ni datos que te identifiquen.
Las claves quedan en el Administrador de credenciales de Windows. Firmar el instalador no cambia nada de esto.

## Cómo comprobar una descarga

1. Descargá el instalador solo de la [página de versiones](https://github.com/agustinlacorazza/asistente-inversor/releases).
2. En las versiones firmadas, en las propiedades del archivo → «Firmas digitales» debe figurar el certificado de SignPath Foundation.
3. Si algo no coincide, no lo ejecutes y avisá abriendo un issue.
