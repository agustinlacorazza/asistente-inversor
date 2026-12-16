# Rediseño visual Fintech e IA local adaptativa en 1 clic (15/12/2026)

## Resumen del cambio

1. **IA local gratuita adaptable al hardware (GPU NVIDIA o notebook CPU i7 / 16 GB RAM)**
   - **Módulo principal:** [local_gestor.py](file:///d:/trading/codigo/inversor/adaptadores/ia/local_gestor.py)
   - **Clasificación automática de hardware (`clasificar_perfil_hardware`):**
     - `gpu_alta` (NVIDIA >= 10 GB VRAM): recomienda `qwen3:14b` (9,3 GB), `gemma3:12b` (8,1 GB), `deepseek-r1:14b` (9,0 GB) con ventana `16K` y `num_gpu=-1`.
     - `gpu_media` (NVIDIA 5,5–10 GB VRAM): recomienda `qwen3:8b`, `gemma3:4b`, `deepseek-r1:8b` con ventana `12K`.
     - `cpu_estandar` (sin GPU NVIDIA o notebook 16 GB RAM): recomienda `qwen3:8b` (5,2 GB), `gemma3:4b` (3,3 GB), `qwen3:4b` (2,6 GB) con ventana `8K` y `num_gpu=0` (prioriza `4B` si hay menos de 10 GB de RAM).
   - **Instalación y descarga automática en 1 clic (`preparar(..., instalar_ollama_auto=True)`):**
     - Si Ollama no está instalado, descarga el instalador oficial de Windows (`https://ollama.com/download/OllamaSetup.exe`), valida cabecera PE (`MZ`), instala en modo silencioso a nivel usuario (`/VERYSILENT /NORESTART`), inicia `ollama serve` en loopback, descarga el modelo vía `/api/pull` y persiste la configuración en `ia_usuario.json`, reportando progreso por etapas (`Pasos 1..4`, `%`, MB descargados y detalle).
     - En cada corrida (`crear_pasarela_ia(proveedor="local")`), valida si el modelo elegido ya está instalado y listo sin volver a descargarlo, y sugiere actualización si detecta un modelo heredado inferior al Top 3 del perfil detectado.

2. **Rediseño visual moderno estilo Fintech (Fey × Mercury × Copilot Money)**
   - **Tokens (`interfaz/src/estilos/tokens.css`, `base.css`):** paleta oscura profunda (`#07090f` / `#0f131c` / `#171d2b` / `#2563eb`), bordes sutiles (`#1f2737`), gradiente ambiental suave, radios `6px / 10px / 14px`, manteniendo intactos los colores categóricos `--s1..--s8` verificados para daltonismo (`validar_paleta.py`).
   - **Eliminación del cartel naranja gigante en `EsteMes.tsx`:** nuevo componente [BandaAvisosDatos.tsx](file:///d:/trading/interfaz/src/dominio/BandaAvisosDatos.tsx) que colapsa las advertencias de fuentes y precios en una barra limpia de una línea con conteo y traduce errores crudos (`HTTP 400`, `validation error`) al expandirse, dejando el detalle técnico dentro de un `<details>`.
   - **Pulido de componentes UI y dashboard:** [Alerta.tsx](file:///d:/trading/interfaz/src/ui/Alerta.tsx) (borde de acento lateral sutil), [Tarjeta.tsx](file:///d:/trading/interfaz/src/ui/Tarjeta.tsx), [Tabla.tsx](file:///d:/trading/interfaz/src/ui/Tabla.tsx), [CampoMonto.tsx](file:///d:/trading/interfaz/src/ui/CampoMonto.tsx), [Boton.tsx](file:///d:/trading/interfaz/src/ui/Boton.tsx), [ResumenRiesgo.tsx](file:///d:/trading/interfaz/src/dominio/ResumenRiesgo.tsx), [ListaCompras.tsx](file:///d:/trading/interfaz/src/dominio/ListaCompras.tsx), [BarraAsignacion.tsx](file:///d:/trading/interfaz/src/dominio/BarraAsignacion.tsx), [Mosaico.tsx](file:///d:/trading/interfaz/src/dominio/Mosaico.tsx), [PanelIALocal.tsx](file:///d:/trading/interfaz/src/dominio/PanelIALocal.tsx) y [__raiz.tsx](file:///d:/trading/interfaz/src/rutas/__raiz.tsx).

3. **Cómo retomar si se abre otra sesión**
   - El código fuente, las pruebas y la documentación quedan sincronizados en `main` junto con el ejecutable en `D:\trading\dist\Inversor\Inversor.exe` (`3.1.0`).
   - Pendiente opcional para la persona: ejecutar `scripts\publicar.ps1` si desea publicar la `3.1.0` en `D:\trading\publicaciones\` (hoy está en `3.0.8`) para que Velopack actualice la copia instalada.
