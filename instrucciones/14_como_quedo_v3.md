# 14 · Cómo quedó construido Inversor 3

Documento de cierre técnico y de estado honesto de **Inversor 3.0.0** respecto del protocolo `instrucciones/13_estado_del_arte/`.

---

## 1. Arquitectura final implementada

### Backend (`codigo/inversor/`, Python 3.13+/3.14)
Separado en las 7 capas estrictas verificadas con `import-linter` (`6` contratos sin excepciones no autorizadas):

| Capa | Responsabilidad | Módulos clave |
|---|---|---|
| `nucleo/` | Dinero exacto (`Decimal`), fechas BsAs con `tzdata`, formato es-AR, procedencia, huellas SHA-256 y catálogo de errores | `dinero.py`, `fechas.py`, `formato.py`, `procedencia.py`, `errores.py`, `rutas.py` |
| `config/` | Configuración tipada Pydantic v2 (`extra="forbid"`), esquemas JSON exportados, migrador v0→v1, catálogo de comisiones e IA | `carga.py`, `esquemas.py`, `modelos_ia.py`, `migraciones.py`, `comisiones.json`, `ia.json` |
| `dominio/` | Lógica financiera pura sin E/S (validado `<= 400` líneas por archivo): renta fija (`scipy.optimize.brentq`), simulación vectorizada (`numpy`/Politis-Romano), calibración fuera de muestra, cartera, costos netos, rebalanceo por flujo, reglas con ajuste de Holm y evaluación histórica 1/3/6/12m | `renta_fija/`, `mercado/`, `riesgo/`, `cartera/`, `costos/`, `planes/`, `reglas/`, `informe/` |
| `aplicacion/` | Casos de uso: corrida mensual, pasarela IA paralela en grafo (`analisis_ia.py`, `ia.py`), evaluación de calidad IA (`evaluacion_ia.py`), trabajos en dos carriles (`trabajos.py`), actualizaciones Velopack, seguridad/PIN y cartera CSV | `corrida_mensual.py`, `ia.py`, `analisis_ia.py`, `trabajos.py`, `cartera.py`, `actualizaciones.py`, `seguridad_pin.py` |
| `adaptadores/` | SQLite `STRICT` con migraciones `1..10`, historia protegida con triggers y auditoría encadenada SHA-256; HTTP `ClienteHttp` sobre `httpx2`; 5 adaptadores SDK IA (`gemini`, `claude`, `openai`, `openrouter`, `local`); `WinVaultKeyring`; `AdaptadorVelopack` | `base/`, `fuentes/`, `ia/`, `secretos/`, `actualizaciones/`, `archivos/` |
| `api/` | FastAPI + `uvicorn` solo en `127.0.0.1`, cookie `HttpOnly; SameSite=Strict` tras canje único de `#k=`, verificación estricta de `Host` / CSRF / límites de cuerpo, CSP obligatoria con Trusted Types, SSE para trabajos en vivo y `codigo/openapi.json` | `app.py`, `seguridad.py`, `dependencias.py`, `rutas/`, `esquemas/` |
| `escritorio/` | Ventana nativa WebView2 (`pywebview`), instancia única por `CreateMutexW`, token de control local, modo seguro tras 3 cierres anómalos, `--autoprueba` y lanzador sin terminal | `ventana.py`, `instancia_unica.py`, `principal.py` |

### Interfaz (`interfaz/` -> `software/web/`)
- React 19 + TypeScript estricto + Tailwind CSS v4 + Radix UI + TanStack Router/Query + D3 + `@tanstack/react-virtual`.
- Tokens claro y oscuro validados con OKLab (`scripts/validar_paleta.py`), soporte `@media print`, `prefers-reduced-motion`, `forced-colors`, `Ver como tabla` y CSV BOM en todos los gráficos y tablas.
- Pruebas automatizadas: Vitest + MSW, Playwright `a11y` (WCAG 2.2 AA en claro y oscuro), `e2e` (recorridos 1–12 y 14–17) y `visual` (`20` instantáneas en `1280×820` y `1024×680`).

### Empaquetado (`empaquetado/`, `scripts/`)
- PyInstaller one-dir sin consola (`inversor.spec`) + Velopack (`vpk 1.2.161`) generando `publicaciones\Inversor-estable-Setup.exe` con instalador visual (`instalador.png`) e `.ico` de 10 tamaños (`scripts/iconos.py`).

---

## 2. Diferencias y decisiones respecto del protocolo

Todas las decisiones técnicas tomadas en modo autónomo están registradas en [`instrucciones/planes/decisiones_autonomas.md`](planes/decisiones_autonomas.md). Las principales son:

1. **E13 (órdenes a PPI) excluida explícitamente:** no se implementaron migración 11 ni rutas/adaptadores que envíen órdenes o se comuniquen con brokers (`AGENTS.md` §"Modo autónomo"). La entrada de navegación **Órdenes** permanece deshabilitada (`"Inactivo"`).
2. **`httpx2` en lugar de `httpx` (ADR-001):** mantenido por compatibilidad con el SDK oficial `anthropic` y fijado en `pyproject.toml`.
3. **Catálogo `comisiones.json` e `ia.json` sin valores inventados:** la alícuota IVA 21% tiene fuente legal citada; las comisiones específicas de brokers, derechos BYMA y precios/cuotas pagas sin fuente verificada quedaron en `null` (`"s/d"`) hasta confirmación o carga en comisiones propias.
4. **Trusted Types CSP estricta (`trusted-types default`):** `@radix-ui/react-select` asigna un único `<style>` estático vía `innerHTML`. En vez de relajar la CSP, se mantuvo `require-trusted-types-for 'script'; trusted-types default` con una política cerrada en `interfaz/src/main.tsx` que únicamente admite ese selector y rechaza `<`, `>` y `url(`.
5. **Bitdefender activo en el equipo de compilación (`WinDefend` detenido):** `scripts/empaquetar.ps1` usa `MpCmdRun.exe` de forma estricta cuando `WinDefend` está activo y emite advertencia explícita cuando otro antivirus lo reemplaza (sin tocar servicios de seguridad ni exclusiones).
6. **Validación de paleta `scripts/validar_paleta.py`:** respeta intacta la paleta de `08` §2.3 y exige `adj_sin >= 15`, `min(protan, deutan) >= 8` (reproduciendo `11,8` en claro y `10,1` en oscuro) más verificación de `"Ver como tabla"` para las ranuras `< 3:1`.
7. **Sin firma digital con certificado:** Smart App Control está apagado en el equipo y no se emitió certificado de firma (`10` §12 opcional).

---

## 3. Lo que queda pendiente para revisión o uso real

- **Verificación humana en escritorio real:** abrir `Inversor 3.0.0`, completar la Bienvenida/importación de datos reales si querés usar los datos de `software/datos/`, cargar claves reales en **Sistema → IA** y probar conexión en vivo.
- **Comisiones y referencias externas:** completar tarifas confirmadas de tus brokers y referencias de bonos en `referencias_broker.json` (`test_renta_fija` omitía esa verificación externa).
- **Accesibilidad manual con lector de pantalla:** probar con **Narrador** de Windows, zoom `200%` en WebView2 y modo de **Alto contraste**.
- **Escaneo antivirus opcional:** escanear manualmente el instalador final / `%LOCALAPPDATA%\Inversor` con Bitdefender Antivirus.
- **CSV real de broker:** probar el asistente de 3 pasos en **Mi cartera** con un archivo real exportado desde tu broker.
