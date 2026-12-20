# G26 · Tokens y componentes (E1 a E6 y E8) · Especificación de UX/UI

Autora: UX/UI (dueña del design system v6). Base: `inversor7_fuentes_brokers_decidir_y_diseno.md` (H9 y E1 a E11), mis
specs `g22_pantalla_fuentes.md`, `g24_spec_ux.md` y las objeciones para G26 de `g24_revision_ux.md`. Fecha: 19/12/2026.
Código leído: `interfaz/src/estilos/tokens.css` y `base.css`, `ui/*` (Chip, Boton, Tarjeta, Tabla, Campo, Selector…),
`dominio/Cifra.tsx`, `scripts/validar_paleta.py`, `interfaz/eslint.config.mjs` y los usos de `var(--…)` y de clases
semánticas de Tailwind en todo `interfaz/src`.

Cómo leer esto: cada decisión dice qué es, por qué y cómo se revisa. Todas las cifras de contraste de este documento están
**medidas** sobre los hex finales con un script (apéndice A). Si G26 cambia un valor, se vuelve a medir: el mínimo es el
que vale, no el número.

---

## 0. Qué hay hoy y qué cambia

Hoy: `tokens.css` tiene una sola capa de hex sueltos (22 semánticos por tema + 8 series). No hay escala: cada color se
eligió a ojo. Medido sobre el CSS actual:

| Hecho medido (hoy) | Claro | Oscuro |
|---|---|---|
| `--superficie` contra `--plano` | 1,06:1 | 1,05:1 |
| `--elevado` contra `--superficie` | 1,10:1 | 1,07:1 |
| `--borde` contra `--superficie` | 1,24:1 | 1,23:1 |
| `--borde-fuerte` (borde de campos) contra `--hundido` | 1,39:1 | 1,63:1 |
| `--positivo` sobre `--positivo-fondo` (chip ✓) | 4,56:1 (pasa justo) | 7,51:1 |
| Blanco sobre `--primario-hover` | 7,02:1 | 4,59:1 (pasa justo) |

Lo que sale de eso: en oscuro los tres niveles no se distinguen (H9), y los campos no llegan al 3:1 de WCAG 1.4.11 en
ningún tema (observación de G22 §8.2).

**Fallas encontradas leyendo el código (no estaban en H9; G26 las arregla):**

1. Cuatro usos de tokens que **no existen**: `var(--texto-h2)` (`BarraLimites.tsx:68`, `PasoPropuestas.tsx:65`),
   `var(--radio-xs)` (`Pesos.tsx:344`), `var(--radio-pildora)` y la clase `bg-superficie-2` (`pantallas/cartera/Ordenes.tsx:137`).
   Las dos barras de progreso (Pesos y Órdenes) hoy se ven **sin pista de fondo** y con radio 0, y los dos títulos
   heredan el tamaño del contenedor. Nada falló en las pruebas porque el CSS inválido se ignora en silencio.
2. `aplicarTemaDom` (`funciones/preferencias.ts:21-26`): `matches ? "oscuro" : "oscuro"`. «Sistema» siempre da oscuro.
   Es una línea; la corrijo en la sección 8 como criterio (`D5`) para que G26 la tome, aunque no es de color.
3. `base.css` tiene colores sueltos: las tramas (`rgba(21, 128, 61, …)`, `rgba(185, 28, 28, …)`) y el bloque de impresión,
   que pisa solo 7 tokens: en impresión desde el tema oscuro, `--positivo`, `--negativo` y los chips salen con colores de
   oscuro sobre papel blanco.
4. Hoy 123 `<Chip>`; solo 16 llevan ícono (`conIcono`). Los tres tonos de estado (✓ ⚠ ✕) casi siempre van solo con color.
5. Cajas dentro de cajas: 29 sitios con `rounded border border-borde bg-(superficie|hundido|elevado)` fuera de los contenedores
   estructurales (lista en 3.4).

**Cambia:**

| Hoy | Después |
|---|---|
| 22 hex sueltos por tema | 14 escalas de 12 pasos en OKLCH (primitivas) + los mismos nombres semánticos apuntando a pasos |
| Oscuro: 1,05 a 1,07:1 entre niveles | Oscuro: 1,16:1 entre fondo, superficie y elevado; tarjetas sin borde |
| Borde de campo 1,4 a 1,6:1 | `--borde-campo` ≥ 3:1 contra las cuatro superficies |
| Segoe UI de respaldo | Inter y JetBrains Mono autoalojadas (o respaldo documentado si la persona no autoriza la descarga) |
| Chip con ícono opcional | Ícono obligatorio en ✓ ⚠ ✕ y en «Sin dato» |
| Tarjeta dentro de tarjeta | Una superficie por sección; adentro, espacio y divisores |
| Densidad solo mueve dos tokens | Densidad mueve siete y la leen las tablas |

---

# PARTE 1 · Color (E1 y E3)

## 1.1 La función que produce las escalas

Una función determinista, sin azar y sin dependencias (solo `math`). El script es `scripts/generar_escalas.py`; en el
apéndice A está el código de referencia que produjo todos los números de este documento. Escribe los valores **en el
CSS** (no se calculan en el navegador) y tiene el modo `--verificar`, que regenera y compara con `tokens.css`: si alguien
edita un hex a mano, falla.

**Paso a paso, para cada escala y cada modo (claro, oscuro):**

1. **Entrada por paso:** luminosidad `L` (0 a 1), croma `C` y matiz `h` (grados) en OKLCH.
2. **Conversión:** OKLCH → OKLab → sRGB lineal (matrices de Björn Ottosson, 2020).
3. **Ajuste al gamut:** si algún canal sale de [0, 1], se baja `C` por bisección (24 iteraciones) con `L` y `h` fijos. Nunca
   se toca `L`: la luminosidad es lo que manda el contraste.
4. **Hex:** gamma sRGB y redondeo a 8 bits. **El hex es el valor oficial**; el contraste se mide siempre sobre el hex.
5. **Pasos con objetivo de contraste:** se recorre `L` en saltos de 0,002 desde el paso anterior hacia el extremo, y se
   toma el primer `L` cuyo hex cumple el objetivo. Si no hay solución, el script falla (no relaja el objetivo).
6. **Tablas en este documento:** `L` y `h` son los de entrada; `C` es el ya ajustado al gamut (de ahí que pasos claros con
   croma alto muestren un `C` menor al nominal).

### Gris (tinte azul leve, h = 255)

| Pasos | Claro | Oscuro |
|---|---|---|
| 1 a 7 | `L` = 0,995 · 0,972 · 0,950 · 0,930 · 0,908 · 0,885 · 0,820 | `L` = 0,160 · 0,232 · 0,282 · 0,318 · 0,352 · 0,400 · 0,480 |
| `C` pasos 1 a 12 | 0,002 · 0,004 · 0,006 · 0,008 · 0,010 · 0,012 · 0,014 · 0,015 · 0,016 · 0,016 · 0,015 · 0,012 | 0,008 · 0,010 · 0,012 · 0,014 · 0,016 · 0,018 · 0,020 · 0,020 · 0,019 · 0,017 · 0,012 · 0,005 |
| 8 | el mayor `L` (claro) / menor (oscuro) con contraste ≥ 3,15:1 contra gris 1, 2 y 3 | idem |
| 10 | contraste ≥ 4,9:1 contra gris 1, 2 y 3 | idem |
| 11 | ≥ 7,8:1 | ≥ 8,0:1 |
| 12 | ≥ 14,0:1 | ≥ 12,5:1 |
| 9 | el `L` del medio entre 8 y 10 | idem |

Por qué el gris 8 está calibrado: es el paso que usan los campos como borde, y WCAG 1.4.11 pide 3:1 contra lo que tiene
al lado. Por eso salta de 0,82 a ~0,62 en claro (la escala de Radix no lo hace, pero Radix no calibra para esa regla). Y
el gris 10 es el único paso 10 que se usa como texto (`--texto-3`): se construye para ser texto legible (≥ 4,5:1 sobre
el gris 3, que es el fondo más oscuro donde puede aparecer).

### Azul de acción, verde, ámbar y rojo

| Escala | Matiz `h` | Croma del paso 9 `C9` | Semilla `L` del paso 9 (claro / oscuro) |
|---|---|---|---|
| azul | 262 | 0,200 | 0,520 / 0,540 |
| verde | 155 | 0,150 | 0,640 / 0,700 |
| ámbar | 85 | 0,150 | 0,720 / 0,780 |
| rojo | 27 | 0,210 | 0,590 / 0,670 |

- **Pasos 1 a 8:** `L` claro = 0,992 · 0,978 · 0,955 · 0,930 · 0,900 · 0,865 · 0,815 · 0,745. `L` oscuro = 0,170 · 0,200 ·
  0,245 · 0,285 · 0,325 · 0,375 · 0,445 · 0,530. Los pasos 6 a 8 nunca quedan a menos de 0,03 por paso del 9 (para anclas muy claras
  u oscuras).
- **Croma:** `C` = `C9` × factor. Factores claro: 0,04 · 0,10 · 0,22 · 0,35 · 0,47 · 0,58 · 0,72 · 0,88 · 1,00 · 1,00 · 0,90 · 0,32.
  Oscuro: 0,10 · 0,16 · 0,30 · 0,42 · 0,54 · 0,66 · 0,80 · 0,94 · 1,00 · 1,00 · 0,90 · 0,22.
- **Paso 9 (sólido):** la semilla, corrida si hace falta hasta que el hex cumpla ≥ 3,1:1 contra gris 1 y gris 2 (que un
  punto o una barra se vea). Solo el azul exige además **blanco encima ≥ 5,5:1** (claro) y ≥ 4,9:1 (oscuro): es el botón primario.
- **Paso 10:** claro, `L9` − 0,045; oscuro, `L9` + 0,040. Para el azul oscuro se busca el `L` más cercano a ese que
  mantenga **blanco ≥ 4,6:1** (el hover del primario con texto).
- **Paso 11 (texto):** contraste ≥ 5,2:1 (claro) / 6,0:1 (oscuro) contra **gris 1, 2, 3 y los pasos 3 y 4 de la propia
  escala** (el peor de los cinco). Eso garantiza texto de chip (sobre su paso 3) y texto suelto sobre cualquier superficie.
- **Paso 12:** ≥ 10:1 (claro) / ≥ 11:1 (oscuro) con el mismo criterio.

### Las 8 series de gráficos

El paso 9 de cada serie **es el color actual** (`--s1` a `--s8`, claro y oscuro: «R7 sin cambios» del propio CSS). Las
anclas no se tocan porque ya pasan `validar_paleta.py` (distancia entre pares, protanopía, deuteranopía, tritanopía). El
resto de la escala se genera desde el matiz y el croma del ancla, con la misma receta de colores: pasos 1 a 8 con las
escaleras de arriba, paso 10 ± 0,04, 11 y 12 con los objetivos de arriba. Se usan así: 9 para la marca (línea, barra,
punto), 3 para el fondo suave de una banda, 11 para texto de leyenda.

## 1.2 Roles fijos de cada paso

| Pasos | Rol | Se usa para |
|---|---|---|
| 1 – 2 | fondos | página, tarjeta, campo hundido |
| 3 – 5 | componentes | elevado (3), hover (4), activo o seleccionado (5); fondo de chip (3) |
| 6 – 8 | bordes | divisor (6), borde de elemento (7), borde fuerte y de campo (8) |
| 9 – 10 | sólidos | botón primario, barras, puntos; su hover (10) |
| 11 – 12 | texto | secundario (11), principal (12) |

Los mismos números sirven en claro y en oscuro: lo que cambia es el valor, no el rol. Excepción documentada: `--texto-3`
usa el paso 10 del gris (ver arriba).

## 1.3 Las escalas completas

Cada fila: `L` / `C` / `h` y hex, claro y oscuro. Esto es lo que el script debe escribir en `tokens.css` (los hex).

#### gris

| Paso | Rol | Claro L / C / h | Claro hex | Oscuro L / C / h | Oscuro hex |
|---|---|---|---|---|---|
| 1 | fondo | 0.995 / 0.002 / 255 | `#fcfdff` | 0.160 / 0.008 / 255 | `#0b0d11` |
| 2 | fondo suave | 0.972 / 0.004 / 255 | `#f4f6f8` | 0.232 / 0.010 / 255 | `#1a1e22` |
| 3 | componente | 0.950 / 0.006 / 255 | `#eceff2` | 0.282 / 0.012 / 255 | `#252a2f` |
| 4 | componente hover | 0.930 / 0.008 / 255 | `#e4e8ed` | 0.318 / 0.014 / 255 | `#2e333a` |
| 5 | componente activo | 0.908 / 0.010 / 255 | `#dce1e7` | 0.352 / 0.016 / 255 | `#363c43` |
| 6 | borde sutil | 0.885 / 0.012 / 255 | `#d4dae1` | 0.400 / 0.018 / 255 | `#414851` |
| 7 | borde de elemento | 0.820 / 0.014 / 255 | `#bec5cd` | 0.480 / 0.020 / 255 | `#565e69` |
| 8 | borde fuerte / foco | 0.618 / 0.015 / 255 | `#80868f` | 0.564 / 0.020 / 255 | `#6e7682` |
| 9 | sólido | 0.565 / 0.016 / 255 | `#70777f` | 0.619 / 0.019 / 255 | `#7e8791` |
| 10 | sólido hover | 0.512 / 0.016 / 255 | `#616770` | 0.674 / 0.017 / 255 | `#9097a1` |
| 11 | texto secundario | 0.404 / 0.015 / 255 | `#434951` | 0.810 / 0.012 / 255 | `#bcc1c9` |
| 12 | texto fuerte | 0.246 / 0.012 / 255 | `#1d2126` | 0.950 / 0.005 / 255 | `#eceff2` |

#### azul (acción)

| Paso | Rol | Claro L / C / h | Claro hex | Oscuro L / C / h | Oscuro hex |
|---|---|---|---|---|---|
| 1 | fondo | 0.992 / 0.004 / 262 | `#fbfcff` | 0.170 / 0.020 / 262 | `#0b0f18` |
| 2 | fondo suave | 0.978 / 0.010 / 262 | `#f4f8ff` | 0.200 / 0.032 / 262 | `#0e1625` |
| 3 | componente | 0.955 / 0.021 / 262 | `#e8f1ff` | 0.245 / 0.060 / 262 | `#101f3d` |
| 4 | componente hover | 0.930 / 0.033 / 262 | `#dce9ff` | 0.285 / 0.084 / 262 | `#112853` |
| 5 | componente activo | 0.900 / 0.048 / 262 | `#cddfff` | 0.325 / 0.108 / 262 | `#12306a` |
| 6 | borde sutil | 0.865 / 0.066 / 262 | `#bbd4ff` | 0.375 / 0.132 / 262 | `#163b86` |
| 7 | borde de elemento | 0.815 / 0.092 / 262 | `#a2c3ff` | 0.445 / 0.160 / 262 | `#1d4cab` |
| 8 | borde fuerte / foco | 0.745 / 0.131 / 262 | `#7eabff` | 0.480 / 0.188 / 262 | `#1953c5` |
| 9 | sólido | 0.520 / 0.200 / 262 | `#1f5ed9` | 0.540 / 0.200 / 262 | `#2564e0` |
| 10 | sólido hover | 0.475 / 0.200 / 262 | `#104fca` | 0.570 / 0.200 / 262 | `#2f6eeb` |
| 11 | texto secundario | 0.470 / 0.180 / 262 | `#1a51bd` | 0.732 / 0.138 / 262 | `#78a7ff` |
| 12 | texto fuerte | 0.328 / 0.064 / 262 | `#223456` | 0.910 / 0.043 / 262 | `#d2e2ff` |

#### verde

| Paso | Rol | Claro L / C / h | Claro hex | Oscuro L / C / h | Oscuro hex |
|---|---|---|---|---|---|
| 1 | fondo | 0.992 / 0.006 / 155 | `#f9fefb` | 0.170 / 0.015 / 155 | `#0a110d` |
| 2 | fondo suave | 0.978 / 0.015 / 155 | `#f0fbf3` | 0.200 / 0.024 / 155 | `#0d1911` |
| 3 | componente | 0.955 / 0.033 / 155 | `#e0f7e7` | 0.245 / 0.045 / 155 | `#0c2717` |
| 4 | componente hover | 0.930 / 0.052 / 155 | `#cdf3d9` | 0.285 / 0.063 / 155 | `#08331c` |
| 5 | componente activo | 0.900 / 0.070 / 155 | `#baedca` | 0.325 / 0.080 / 155 | `#004021` |
| 6 | borde sutil | 0.865 / 0.087 / 155 | `#a5e4ba` | 0.375 / 0.093 / 155 | `#004f2a` |
| 7 | borde de elemento | 0.815 / 0.108 / 155 | `#87d7a4` | 0.445 / 0.110 / 155 | `#006537` |
| 8 | borde fuerte / foco | 0.745 / 0.132 / 155 | `#5ec587` | 0.530 / 0.131 / 155 | `#008148` |
| 9 | sólido | 0.622 / 0.150 / 155 | `#11a05d` | 0.700 / 0.150 / 155 | `#3bb974` |
| 10 | sólido hover | 0.577 / 0.143 / 155 | `#009152` | 0.740 / 0.150 / 155 | `#4bc680` |
| 11 | texto secundario | 0.476 / 0.118 / 155 | `#006f3e` | 0.750 / 0.135 / 155 | `#5dc788` |
| 12 | texto fuerte | 0.328 / 0.048 / 155 | `#1f3c2a` | 0.914 / 0.033 / 155 | `#d2ead9` |

#### ámbar

| Paso | Rol | Claro L / C / h | Claro hex | Oscuro L / C / h | Oscuro hex |
|---|---|---|---|---|---|
| 1 | fondo | 0.992 / 0.006 / 85 | `#fefcf8` | 0.170 / 0.015 / 85 | `#120f08` |
| 2 | fondo suave | 0.978 / 0.015 / 85 | `#fcf7ed` | 0.200 / 0.024 / 85 | `#1b1509` |
| 3 | componente | 0.955 / 0.033 / 85 | `#faefd8` | 0.245 / 0.045 / 85 | `#2a1e04` |
| 4 | componente hover | 0.930 / 0.052 / 85 | `#f8e6c1` | 0.285 / 0.058 / 85 | `#372700` |
| 5 | componente activo | 0.900 / 0.070 / 85 | `#f4dba9` | 0.325 / 0.067 / 85 | `#443100` |
| 6 | borde sutil | 0.865 / 0.087 / 85 | `#edcf90` | 0.375 / 0.077 / 85 | `#543d00` |
| 7 | borde de elemento | 0.815 / 0.108 / 85 | `#e3bd6d` | 0.445 / 0.091 / 85 | `#6b4f00` |
| 8 | borde fuerte / foco | 0.745 / 0.132 / 85 | `#d2a539` | 0.530 / 0.109 / 85 | `#886600` |
| 9 | sólido | 0.642 / 0.132 / 85 | `#b18500` | 0.780 / 0.150 / 85 | `#e3ae28` |
| 10 | sólido hover | 0.597 / 0.122 / 85 | `#a17800` | 0.820 / 0.150 / 85 | `#f0bb3b` |
| 11 | texto secundario | 0.486 / 0.100 / 85 | `#795a00` | 0.830 / 0.135 / 85 | `#efc054` |
| 12 | texto fuerte | 0.328 / 0.048 / 85 | `#403316` | 0.910 / 0.033 / 85 | `#ebe0c9` |

#### rojo

| Paso | Rol | Claro L / C / h | Claro hex | Oscuro L / C / h | Oscuro hex |
|---|---|---|---|---|---|
| 1 | fondo | 0.992 / 0.004 / 27 | `#fffbfb` | 0.170 / 0.021 / 27 | `#180c0a` |
| 2 | fondo suave | 0.978 / 0.011 / 27 | `#fff5f4` | 0.200 / 0.034 / 27 | `#23100e` |
| 3 | componente | 0.955 / 0.022 / 27 | `#ffebe8` | 0.245 / 0.063 / 27 | `#39120f` |
| 4 | componente hover | 0.930 / 0.035 / 27 | `#ffe0db` | 0.285 / 0.088 / 27 | `#4d1310` |
| 5 | componente activo | 0.900 / 0.052 / 27 | `#ffd2cc` | 0.325 / 0.113 / 27 | `#621110` |
| 6 | borde sutil | 0.865 / 0.072 / 27 | `#ffc1b9` | 0.375 / 0.139 / 27 | `#7a1112` |
| 7 | borde de elemento | 0.815 / 0.104 / 27 | `#ffa89e` | 0.445 / 0.168 / 27 | `#9c1517` |
| 8 | borde fuerte / foco | 0.745 / 0.154 / 27 | `#ff8276` | 0.530 / 0.197 / 27 | `#c42122` |
| 9 | sólido | 0.590 / 0.210 / 27 | `#df312f` | 0.670 / 0.210 / 27 | `#fc5048` |
| 10 | sólido hover | 0.545 / 0.210 / 27 | `#ce1a1f` | 0.710 / 0.182 / 27 | `#ff6b60` |
| 11 | texto secundario | 0.504 / 0.189 / 27 | `#b81d1e` | 0.746 / 0.154 / 27 | `#ff8276` |
| 12 | texto fuerte | 0.334 / 0.067 / 27 | `#542723` | 0.914 / 0.044 / 27 | `#ffd8d3` |

#### serie-1 (azul)

| Paso | Rol | Claro L / C / h | Claro hex | Oscuro L / C / h | Oscuro hex |
|---|---|---|---|---|---|
| 1 | fondo | 0.992 / 0.004 / 255 | `#fbfdff` | 0.170 / 0.017 / 254 | `#0a1017` |
| 2 | fondo suave | 0.978 / 0.011 / 255 | `#f3f8ff` | 0.200 / 0.027 / 254 | `#0d1722` |
| 3 | componente | 0.955 / 0.022 / 255 | `#e7f1ff` | 0.245 / 0.050 / 254 | `#0e2138` |
| 4 | componente hover | 0.930 / 0.034 / 255 | `#d9eaff` | 0.285 / 0.070 / 254 | `#0d2b4c` |
| 5 | componente activo | 0.900 / 0.049 / 255 | `#c9e0ff` | 0.325 / 0.091 / 254 | `#0a3461` |
| 6 | borde sutil | 0.865 / 0.068 / 255 | `#b5d6ff` | 0.375 / 0.111 / 254 | `#084179` |
| 7 | borde de elemento | 0.815 / 0.094 / 255 | `#99c6ff` | 0.445 / 0.134 / 254 | `#09549b` |
| 8 | borde fuerte / foco | 0.745 / 0.134 / 255 | `#6fafff` | 0.530 / 0.158 / 254 | `#126cc3` |
| 9 | sólido | 0.592 / 0.171 / 255 | `#257de0` | 0.636 / 0.168 / 254 | `#338ced` |
| 10 | sólido hover | 0.547 / 0.171 / 255 | `#106fd1` | 0.676 / 0.168 / 254 | `#4199fb` |
| 11 | texto secundario | 0.488 / 0.154 / 255 | `#0a5eb4` | 0.732 / 0.142 / 254 | `#64abff` |
| 12 | texto fuerte | 0.330 / 0.055 / 255 | `#213651` | 0.912 / 0.037 / 254 | `#d1e4fb` |

#### serie-2 (naranja)

| Paso | Rol | Claro L / C / h | Claro hex | Oscuro L / C / h | Oscuro hex |
|---|---|---|---|---|---|
| 1 | fondo | 0.992 / 0.004 / 44 | `#fffcfa` | 0.170 / 0.018 / 44 | `#160d09` |
| 2 | fondo suave | 0.978 / 0.011 / 44 | `#fff6f2` | 0.200 / 0.028 / 44 | `#21120b` |
| 3 | componente | 0.955 / 0.024 / 44 | `#ffece3` | 0.245 / 0.053 / 44 | `#35170a` |
| 4 | componente hover | 0.930 / 0.038 / 44 | `#ffe1d4` | 0.285 / 0.074 / 44 | `#471b06` |
| 5 | componente activo | 0.900 / 0.056 / 44 | `#ffd3c0` | 0.325 / 0.095 / 44 | `#5a1f00` |
| 6 | borde sutil | 0.865 / 0.077 / 44 | `#ffc3a9` | 0.375 / 0.110 / 44 | `#6e2800` |
| 7 | borde de elemento | 0.815 / 0.111 / 44 | `#ffab86` | 0.445 / 0.130 / 44 | `#8c3500` |
| 8 | borde fuerte / foco | 0.758 / 0.154 / 44 | `#ff8d59` | 0.530 / 0.155 / 44 | `#b14500` |
| 9 | sólido | 0.698 / 0.177 / 44 | `#f47230` | 0.661 / 0.176 / 44 | `#e76624` |
| 10 | sólido hover | 0.653 / 0.177 / 44 | `#e4641c` | 0.701 / 0.176 / 44 | `#f57334` |
| 11 | texto secundario | 0.496 / 0.143 / 44 | `#a13f00` | 0.745 / 0.159 / 44 | `#fd8752` |
| 12 | texto fuerte | 0.330 / 0.057 / 44 | `#4d2b1c` | 0.913 / 0.039 / 44 | `#fadbce` |

#### serie-3 (turquesa)

| Paso | Rol | Claro L / C / h | Claro hex | Oscuro L / C / h | Oscuro hex |
|---|---|---|---|---|---|
| 1 | fondo | 0.992 / 0.005 / 172 | `#f9fefc` | 0.170 / 0.013 / 173 | `#0a110f` |
| 2 | fondo suave | 0.978 / 0.013 / 172 | `#effbf7` | 0.200 / 0.020 / 173 | `#0c1915` |
| 3 | componente | 0.955 / 0.030 / 172 | `#ddf7ee` | 0.245 / 0.038 / 173 | `#09261f` |
| 4 | componente hover | 0.930 / 0.047 / 172 | `#c9f3e4` | 0.285 / 0.053 / 173 | `#033227` |
| 5 | componente activo | 0.900 / 0.064 / 172 | `#b4ecd9` | 0.325 / 0.063 / 173 | `#003e31` |
| 6 | borde sutil | 0.865 / 0.078 / 172 | `#9de4cd` | 0.375 / 0.072 / 173 | `#004d3d` |
| 7 | borde de elemento | 0.815 / 0.097 / 172 | `#7cd7bb` | 0.445 / 0.086 / 173 | `#00634f` |
| 8 | borde fuerte / foco | 0.757 / 0.119 / 172 | `#4fc9a8` | 0.530 / 0.102 / 173 | `#007e66` |
| 9 | sólido | 0.697 / 0.135 / 172 | `#00b894` | 0.652 / 0.126 / 173 | `#00a888` |
| 10 | sólido hover | 0.652 / 0.126 / 172 | `#00a887` | 0.692 / 0.126 / 173 | `#25b594` |
| 11 | texto secundario | 0.477 / 0.092 / 172 | `#006d57` | 0.722 / 0.113 / 173 | `#49bc9e` |
| 12 | texto fuerte | 0.329 / 0.043 / 172 | `#1b3c33` | 0.914 / 0.028 / 173 | `#d1e9e1` |

#### serie-4 (amarillo)

| Paso | Rol | Claro L / C / h | Claro hex | Oscuro L / C / h | Oscuro hex |
|---|---|---|---|---|---|
| 1 | fondo | 0.992 / 0.006 / 76 | `#fffcf8` | 0.170 / 0.015 / 75 | `#130f08` |
| 2 | fondo suave | 0.978 / 0.016 / 76 | `#fef7ec` | 0.200 / 0.023 / 75 | `#1c140a` |
| 3 | componente | 0.955 / 0.036 / 76 | `#ffedd6` | 0.245 / 0.044 / 75 | `#2d1d05` |
| 4 | componente hover | 0.930 / 0.057 / 76 | `#ffe3be` | 0.285 / 0.060 / 75 | `#3b2500` |
| 5 | componente activo | 0.900 / 0.077 / 76 | `#fcd8a5` | 0.325 / 0.069 / 75 | `#482e00` |
| 6 | borde sutil | 0.899 / 0.086 / 76 | `#ffd79e` | 0.375 / 0.079 / 75 | `#593a00` |
| 7 | borde de elemento | 0.869 / 0.113 / 76 | `#ffca7c` | 0.445 / 0.094 / 75 | `#724b00` |
| 8 | borde fuerte / foco | 0.839 / 0.142 / 76 | `#ffbc53` | 0.530 / 0.112 / 75 | `#916100` |
| 9 | sólido | 0.779 / 0.164 / 76 | `#f2a600` | 0.698 / 0.146 / 75 | `#d28e05` |
| 10 | sólido hover | 0.734 / 0.154 / 76 | `#e09900` | 0.738 / 0.146 / 75 | `#df9b24` |
| 11 | texto secundario | 0.487 / 0.102 / 76 | `#805600` | 0.748 / 0.132 / 75 | `#dea040` |
| 12 | texto fuerte | 0.327 / 0.052 / 76 | `#443113` | 0.910 / 0.032 / 75 | `#eedfca` |

#### serie-5 (rosa)

| Paso | Rol | Claro L / C / h | Claro hex | Oscuro L / C / h | Oscuro hex |
|---|---|---|---|---|---|
| 1 | fondo | 0.992 / 0.004 / 356 | `#fffbfc` | 0.170 / 0.019 / 358 | `#160c0f` |
| 2 | fondo suave | 0.978 / 0.012 / 356 | `#fff5f8` | 0.200 / 0.031 / 358 | `#211016` |
| 3 | componente | 0.955 / 0.025 / 356 | `#ffeaf1` | 0.245 / 0.058 / 358 | `#351320` |
| 4 | componente hover | 0.930 / 0.040 / 356 | `#ffdee9` | 0.285 / 0.081 / 358 | `#48152a` |
| 5 | componente activo | 0.900 / 0.058 / 356 | `#ffcfdf` | 0.325 / 0.104 / 358 | `#5b1633` |
| 6 | borde sutil | 0.865 / 0.081 / 356 | `#ffbdd5` | 0.375 / 0.127 / 358 | `#711940` |
| 7 | borde de elemento | 0.822 / 0.104 / 356 | `#fba9c7` | 0.445 / 0.153 / 358 | `#912053` |
| 8 | borde fuerte / foco | 0.792 / 0.127 / 356 | `#fb98be` | 0.530 / 0.180 / 358 | `#b72d6b` |
| 9 | sólido | 0.732 / 0.144 / 356 | `#ee7fac` | 0.641 / 0.192 / 358 | `#e24d8b` |
| 10 | sólido hover | 0.687 / 0.144 / 356 | `#de719e` | 0.681 / 0.192 / 358 | `#f05a97` |
| 11 | texto secundario | 0.498 / 0.130 / 356 | `#993d66` | 0.751 / 0.166 / 358 | `#ff7cad` |
| 12 | texto fuerte | 0.330 / 0.046 / 356 | `#482b36` | 0.915 / 0.042 / 358 | `#fcd8e2` |

#### serie-6 (verde)

| Paso | Rol | Claro L / C / h | Claro hex | Oscuro L / C / h | Oscuro hex |
|---|---|---|---|---|---|
| 1 | fondo | 0.992 / 0.007 / 144 | `#fafef9` | 0.170 / 0.021 / 144 | `#0a120a` |
| 2 | fondo suave | 0.978 / 0.018 / 144 | `#f1fbf0` | 0.200 / 0.033 / 144 | `#0c1a0c` |
| 3 | componente | 0.955 / 0.040 / 144 | `#e1f8e0` | 0.245 / 0.063 / 144 | `#0a280b` |
| 4 | componente hover | 0.930 / 0.063 / 144 | `#d0f4ce` | 0.285 / 0.088 / 144 | `#043407` |
| 5 | componente activo | 0.900 / 0.084 / 144 | `#bdedbb` | 0.325 / 0.106 / 144 | `#004106` |
| 6 | borde sutil | 0.865 / 0.104 / 144 | `#a9e5a7` | 0.375 / 0.122 / 144 | `#005009` |
| 7 | borde de elemento | 0.815 / 0.129 / 144 | `#8dd88c` | 0.445 / 0.145 / 144 | `#00670f` |
| 8 | borde fuerte / foco | 0.745 / 0.158 / 144 | `#68c568` | 0.530 / 0.173 / 144 | `#008316` |
| 9 | sólido | 0.550 / 0.180 / 144 | `#008a17` | 0.647 / 0.209 / 144 | `#0aac23` |
| 10 | sólido hover | 0.505 / 0.165 / 144 | `#007b13` | 0.687 / 0.209 / 144 | `#28b934` |
| 11 | texto secundario | 0.474 / 0.155 / 144 | `#007011` | 0.719 / 0.188 / 144 | `#4bc14e` |
| 12 | texto fuerte | 0.328 / 0.058 / 144 | `#223c21` | 0.913 / 0.046 / 144 | `#d1ebcf` |

#### serie-7 (violeta)

| Paso | Rol | Claro L / C / h | Claro hex | Oscuro L / C / h | Oscuro hex |
|---|---|---|---|---|---|
| 1 | fondo | 0.992 / 0.004 / 286 | `#fcfcff` | 0.170 / 0.015 / 289 | `#0f0e16` |
| 2 | fondo suave | 0.978 / 0.011 / 286 | `#f7f7ff` | 0.200 / 0.024 / 289 | `#161420` |
| 3 | componente | 0.955 / 0.022 / 286 | `#eeeeff` | 0.245 / 0.045 / 289 | `#201c34` |
| 4 | componente hover | 0.930 / 0.035 / 286 | `#e5e5ff` | 0.285 / 0.063 / 289 | `#2a2447` |
| 5 | componente activo | 0.900 / 0.051 / 286 | `#dadaff` | 0.325 / 0.081 / 289 | `#342b5a` |
| 6 | borde sutil | 0.865 / 0.069 / 286 | `#cecdff` | 0.375 / 0.099 / 289 | `#413671` |
| 7 | borde de elemento | 0.815 / 0.097 / 286 | `#bcbaff` | 0.445 / 0.120 / 289 | `#544591` |
| 8 | borde fuerte / foco | 0.745 / 0.138 / 286 | `#a59eff` | 0.530 / 0.141 / 289 | `#6b5ab7` |
| 9 | sólido | 0.537 / 0.216 / 286 | `#6a4ce2` | 0.683 / 0.150 / 289 | `#9887ef` |
| 10 | sólido hover | 0.492 / 0.216 / 286 | `#5e3cd2` | 0.723 / 0.150 / 289 | `#a494fd` |
| 11 | texto secundario | 0.487 / 0.194 / 286 | `#5c42c6` | 0.739 / 0.135 / 289 | `#a99bfa` |
| 12 | texto fuerte | 0.329 / 0.069 / 286 | `#322f57` | 0.911 / 0.033 / 289 | `#e0dff7` |

#### serie-8 (rojo)

| Paso | Rol | Claro L / C / h | Claro hex | Oscuro L / C / h | Oscuro hex |
|---|---|---|---|---|---|
| 1 | fondo | 0.992 / 0.004 / 25 | `#fffbfb` | 0.170 / 0.017 / 22 | `#160c0c` |
| 2 | fondo suave | 0.978 / 0.011 / 25 | `#fff5f4` | 0.200 / 0.027 / 22 | `#211110` |
| 3 | componente | 0.955 / 0.022 / 25 | `#ffebe9` | 0.245 / 0.051 / 22 | `#351515` |
| 4 | componente hover | 0.930 / 0.035 / 25 | `#ffdfdc` | 0.285 / 0.071 / 22 | `#471919` |
| 5 | componente activo | 0.900 / 0.052 / 25 | `#ffd1cd` | 0.325 / 0.092 / 22 | `#5a1c1d` |
| 6 | borde sutil | 0.865 / 0.072 / 25 | `#ffc1bb` | 0.375 / 0.112 / 22 | `#712124` |
| 7 | borde de elemento | 0.815 / 0.104 / 25 | `#ffa8a1` | 0.445 / 0.136 / 22 | `#902b2f` |
| 8 | borde fuerte / foco | 0.745 / 0.154 / 25 | `#ff817a` | 0.530 / 0.160 / 22 | `#b63a3e` |
| 9 | sólido | 0.634 / 0.203 / 25 | `#ec4647` | 0.669 / 0.170 / 22 | `#eb6263` |
| 10 | sólido hover | 0.589 / 0.203 / 25 | `#dc353a` | 0.709 / 0.170 / 22 | `#f96f6f` |
| 11 | texto secundario | 0.502 / 0.182 / 25 | `#b52128` | 0.747 / 0.153 / 22 | `#ff8280` |
| 12 | texto fuerte | 0.332 / 0.065 / 25 | `#522725` | 0.911 / 0.037 / 22 | `#fad9d6` |

## 1.4 Contrastes medidos

Medidos con la fórmula WCAG 2.x sobre los hex finales. «Claro» y «oscuro» muestran el **peor caso** del conjunto de
fondos de la fila (la columna «Par» dice cuáles). Todos cumplen su mínimo.

| Id | Par | Mínimo | Claro (medido) | Oscuro (medido) |
|---|---|---|---|---|
| K1 | `--texto` sobre las 4 superficies (cifras principales, totales) | 7:1 | 14.02 | 12.54 |
| K2 | `--texto-2` sobre superficie, plano, elevado y hundido | 4.5:1 | 7.88 | 8.00 |
| K3 | `--texto-3` sobre las 4 superficies | 4.5:1 | 4.94 | 4.91 |
| K4 | `--texto-2` en el lugar de la cifra («Sin dato» grande) | 7:1 | 7.88 | 8.00 |
| K5 | `--borde-campo` contra las 4 superficies (WCAG 1.4.11) | 3:1 | 3.18 | 3.15 |
| K6 | `--acento` (enlace, foco) sobre las 4 superficies | 4.5:1 | 6.16 | 6.04 |
| K7 | Blanco sobre `--primario-fondo` | 4.5:1 | 5.74 | 5.28 |
| K8 | Blanco sobre `--primario-hover` | 4.5:1 | 7.02 | 4.61 |
| K9 | `--primario-fondo` contra `--superficie` (casilla y botón marcados) | 3:1 | 5.64 | 3.18 |
| K10 | `--positivo` sobre su fondo y sobre las 4 superficies | 4.5:1 | 5.44 | 6.89 |
| K11 | `--cautela` sobre su fondo y sobre las 4 superficies | 4.5:1 | 5.56 | 8.50 |
| K12 | `--negativo` sobre su fondo y sobre las 4 superficies | 4.5:1 | 5.63 | 6.00 |
| K13 | `--info` sobre su fondo y sobre las 4 superficies | 4.5:1 | 6.16 | 6.04 |
| K14 | `--neutral` sobre su fondo y sobre las 4 superficies | 4.5:1 | 7.88 | 8.00 |
| K15 | `--gris1` (serie «otros») sobre `--superficie` | 3:1 | 4.45 | 4.60 |
| K16 | `--superficie` contra `--plano` | oscuro ≥ 1,12 | 1.06 | 1.16 |
| K17 | `--elevado` contra `--superficie` | oscuro ≥ 1,12 | 1.13 | 1.16 |
| K18 | `--borde` contra `--superficie` (decorativo) | ≥ 1,3 | 1.38 | 1.81 |
| K19 | `--hover` contra `--superficie` | ≥ 1,15 | 1.21 | 1.32 |

Lectura de los pedidos de E3:

- **Cifras principales ≥ 7:1:** `--texto` mide 14,0 (claro) y 12,5 (oscuro) en el peor fondo (elevado). Hoy es 18,9 y
  15,9 sobre superficie: **baja** porque el texto ya no es casi negro puro; sigue con mucho margen. «Sin dato» grande en
  `--texto-2` mide 7,88 / 8,00: cumple 7:1 también.
- **Texto común ≥ 4,5:1:** `--texto-2` ≥ 7,88 / 8,00 y `--texto-3` ≥ 4,94 / 4,91 en las cuatro superficies.
- **Texto secundario sobre superficie y elevado ≥ 4,5:1:** incluido arriba (K2 y K3). Para `--texto-3` el margen es
  corto sobre `--elevado` (4,94 / 4,91): no se usa para texto de lectura corrida, solo procedencia, ayuda y placeholder.
- **Borde de campo ≥ 3:1 (1.4.11):** `--borde-campo` mide 3,18 / 3,15 en el peor caso (sobre `--elevado`).
- **Positivo y negativo por modo:** claro, verde 11 `#006f3e` y rojo 11 `#b81d1e`; oscuro, `#5dc788` y `#ff8276`. Mismos pasos,
  valores distintos, todos ≥ 4,5 sobre su fondo suave y sobre las cuatro superficies. Ninguno se usa para una **cifra
  principal** (regla M9 de G24): ahí va `--texto` con ícono y signo.

### Series

Los pares entre series no cambian (mismas anclas): la validación actual sigue dando `adj_sin` 20,48 / 21,06, `todos_sin`
9,40 / 6,48 y `protan/deutan adyacente` 11,78 / 10,15 (claro / oscuro). Lo que sí cambia es el contraste contra la nueva
superficie:

| Serie | Claro `--sN` | Oscuro `--sN` | Contraste claro / superficie | Contraste oscuro / superficie |
|---|---|---|---|---|
| `--s1` (azul) | `#257de0` | `#338ced` | 4.05 | 4.88 |
| `--s2` (naranja) | `#f47230` | `#e76624` | 2.83 | 5.05 |
| `--s3` (turquesa) | `#00b894` | `#00a888` | 2.49 | 5.55 |
| `--s4` (amarillo) | `#f2a600` | `#d28e05` | 2.02 | 6.08 |
| `--s5` (rosa) | `#ee7fac` | `#e24d8b` | 2.50 | 4.52 |
| `--s6` (verde) | `#008a17` | `#0aac23` | 4.44 | 5.54 |
| `--s7` (violeta) | `#6a4ce2` | `#9887ef` | 5.51 | 5.63 |
| `--s8` (rojo) | `#ec4647` | `#eb6263` | 3.73 | 5.16 |

**Deuda que ya estaba y no se mueve:** en claro, `--s2`, `--s3`, `--s4` y `--s5` miden menos de 3:1 contra la superficie
(1.4.11 para objetos gráficos). Hoy se compensa con «Ver como tabla» en todos los gráficos (la regla de
`validar_paleta.py` ya lo exige). No las toco en G26 porque cambiarlas rompe la separación entre series que sí está
validada. Queda anotado para la persona: si quiere series claras más oscuras, es una decisión de producto.

---

# PARTE 2 · Capa semántica (E1)

## 2.1 Tabla completa

Los nombres que ya usan los componentes **no cambian**. Los marcados «nuevo» se suman (los componentes los adoptan en
G26). Todos los hex salen del paso indicado.

| Token | Claro | Oscuro | Hex claro | Hex oscuro | Uso |
|---|---|---|---|---|---|
| `--plano` | gris 2 | gris 1 | `#f4f6f8` | `#0b0d11` | Fondo de la página |
| `--superficie` | gris 1 | gris 2 | `#fcfdff` | `#1a1e22` | Tarjeta, tabla, panel |
| `--elevado` | gris 3 | gris 3 | `#eceff2` | `#252a2f` | Popover, diálogo, panel flotante, aviso |
| `--hundido` | gris 2 | gris 1 | `#f4f6f8` | `#0b0d11` | Campos, bloque hundido, pista de «Segmentado» |
| `--hover` | gris 4 | gris 4 | `#e4e8ed` | `#2e333a` | (nuevo) Fila o botón fantasma con el mouse encima |
| `--hover-elevado` | gris 5 | gris 5 | `#dce1e7` | `#363c43` | (nuevo) Hover de opción dentro de popover o menú |
| `--borde` | gris 6 | gris 6 | `#d4dae1` | `#414851` | Divisor y borde decorativo |
| `--borde-fuerte` | gris 7 | gris 7 | `#bec5cd` | `#565e69` | Borde de botón secundario y de popover; hover de opciones |
| `--borde-campo` | gris 8 | gris 8 | `#80868f` | `#6e7682` | (nuevo) Borde de campo, casilla, radio, interruptor (WCAG 1.4.11) |
| `--borde-tarjeta` | gris 6 | transparent | `#d4dae1` | transparent | (nuevo) Borde de `Tarjeta`: en oscuro no hay |
| `--texto` | gris 12 | gris 12 | `#1d2126` | `#eceff2` | Texto y cifras principales |
| `--texto-2` | gris 11 | gris 11 | `#434951` | `#bcc1c9` | Texto secundario |
| `--texto-3` | gris 10 | gris 10 | `#616770` | `#9097a1` | Procedencia, ayuda, placeholder, deshabilitado |
| `--primario-fondo` | azul 9 | azul 9 | `#1f5ed9` | `#2564e0` | Botón primario |
| `--primario-hover` | azul 10 | azul 10 | `#104fca` | `#2f6eeb` | Botón primario con el mouse encima |
| `--primario-texto` | #ffffff | #ffffff | `#ffffff` | `#ffffff` | Texto sobre azul 9 y 10 (constante, no es de escala) |
| `--acento` | azul 11 | azul 11 | `#1a51bd` | `#78a7ff` | Enlaces, foco, borde de selección |
| `--positivo / -fondo / -borde` | verde 11 / 3 / 7 | verde 11 / 3 / 7 | `#006f3e` / `#e0f7e7` / `#87d7a4` | `#5dc788` / `#0c2717` / `#006537` | Estado ✓ |
| `--cautela / -fondo / -borde` | ámbar 11 / 3 / 7 | ámbar 11 / 3 / 7 | `#795a00` / `#faefd8` / `#e3bd6d` | `#efc054` / `#2a1e04` / `#6b4f00` | Estado ⚠ |
| `--negativo / -fondo / -borde` | rojo 11 / 3 / 7 | rojo 11 / 3 / 7 | `#b81d1e` / `#ffebe8` / `#ffa89e` | `#ff8276` / `#39120f` / `#9c1517` | Estado ✕ |
| `--info / -fondo / -borde` | azul 11 / 3 / 7 | azul 11 / 3 / 7 | `#1a51bd` / `#e8f1ff` / `#a2c3ff` | `#78a7ff` / `#101f3d` / `#1d4cab` | Etiqueta informativa |
| `--neutral / -fondo / -borde` | gris 11 / 3 / 7 | gris 11 / 3 / 7 | `#434951` / `#eceff2` / `#bec5cd` | `#bcc1c9` / `#252a2f` / `#565e69` | Etiqueta neutra |
| `--s1 … --s8` | serie-N 9 | serie-N 9 | ver tabla de series (1.4) | ver tabla de series (1.4) | Series de gráficos |
| `--gris1` | gris 9 | gris 9 | `#70777f` | `#7e8791` | Serie «otros» (línea) |
| `--gris2` | gris 7 | gris 7 | `#bec5cd` | `#565e69` | Serie «otros» (relleno) |

Detalle que importa:

- **`--hover-elevado` (nuevo):** gris 5 en los dos modos. Para filas de popover y de menú: sobre `--elevado`, `--hover`
  mide solo 1,07 en claro; gris 5 mide 1,14 (claro) y 1,30 (oscuro).
- **`--primario-texto`** es el único valor que no es de escala: blanco constante.
- **`--scrim`:** claro `rgb(29 33 38 / 0,45)` (gris 12 claro con alfa), oscuro `rgb(5 7 10 / 0,72)` (como hoy).
- **Sombras:** `--sombra-flotante` no cambia. En oscuro, la separación del popover la da el nivel (`--elevado`) y la sombra
  queda como refuerzo.
- **Impresión:** ver 2.4.

## 2.2 Cómo se escribe `tokens.css`

Orden: (1) primitivas claro, (2) primitivas oscuro, (3) semánticos, (4) escala tipográfica y espaciado, (5) densidad,
(6) `@theme inline`. Primitivas con prefijo de escala: `--gris-1` … `--gris-12`, `--azul-1…12`, `--verde-…`,
`--ambar-…`, `--rojo-…`, `--serie-1-1` … `--serie-8-12` (la serie, guion, el paso).

```css
:root {
  color-scheme: light;
  /* generado por scripts/generar_escalas.py: no editar a mano */
  --gris-1: #fcfdff;  --gris-2: #f4f6f8;  /* … 12 pasos × 13 escalas … */
}
[data-tema="oscuro"] {
  color-scheme: dark;
  --gris-1: #0b0d11;  --gris-2: #1a1e22;  /* … */
}

/* Semánticos: se declaran una vez; resuelven con las primitivas del tema porque data-tema está en <html> */
:root {
  --plano: var(--gris-2);        --superficie: var(--gris-1);   --elevado: var(--gris-3);
  --hundido: var(--gris-2);      --hover: var(--gris-4);        --hover-elevado: var(--gris-5);
  --borde: var(--gris-6);        --borde-fuerte: var(--gris-7); --borde-campo: var(--gris-8);
  --borde-tarjeta: var(--gris-6);
  --texto: var(--gris-12);       --texto-2: var(--gris-11);     --texto-3: var(--gris-10);
  --primario-fondo: var(--azul-9); --primario-hover: var(--azul-10); --primario-texto: #ffffff;
  --acento: var(--azul-11);
  --positivo: var(--verde-11);   --positivo-fondo: var(--verde-3);  --positivo-borde: var(--verde-7);
  /* … cautela (ámbar), negativo (rojo), info (azul), neutral (gris), s1…s8, gris1, gris2 … */
  --scrim: rgb(29 33 38 / 0.45);
}
[data-tema="oscuro"] {
  --plano: var(--gris-1);  --superficie: var(--gris-2);  --hundido: var(--gris-1);
  --borde-tarjeta: transparent;
  --scrim: rgb(5 7 10 / 0.72);
  /* sombras de oscuro como hoy */
}
```

Reglas del archivo:

- **`data-tema` va siempre en `<html>`** (ya es así en `aplicarTemaDom`). Un tema anidado en un hijo no funcionaría
  porque los semánticos se resuelven en `:root`. Se anota en un comentario del CSS.
- `@theme inline` **no expone primitivas** a Tailwind: no existe `bg-gris-3` ni `text-azul-11`. Se agregan
  `--color-hover`, `--color-hover-elevado`, `--color-borde-campo` y `--color-borde-tarjeta`.
- `--borde-tarjeta: transparent` (y no `none`): en modo de contraste forzado el borde transparente se muestra con el color
  del sistema, así que la tarjeta sigue teniendo límite para quien lo necesita.
- Las tramas de `base.css` (`.trama-positivo`, `.trama-negativo`) pasan a `color-mix(in oklab, var(--positivo) 18%, transparent)`
  y `… var(--negativo) 18% …`. Sin `rgba` sueltos.

## 2.3 La regla «ningún componente usa una primitiva directo»

Una primitiva es cualquier `--gris-N`, `--azul-N`, `--verde-N`, `--ambar-N`, `--rojo-N` o `--serie-K-N`. Solo las lee
`tokens.css`. Cómo se comprueba (las dos, no una o la otra):

1. **`validar_paleta.py` (regla V4):** recorre `interfaz/src/**/*.{ts,tsx,css}` menos `estilos/tokens.css` y falla si
   encuentra `var(--(gris|azul|verde|ambar|rojo|serie)-…)` o una clase `(bg|text|border|ring|fill|stroke|divide|outline|from|to|via)-(gris|azul|verde|ambar|rojo|serie)-\d`.
2. **ESLint** (avisa en el editor y en `npm run lint`), regla `no-restricted-syntax` agregada en `eslint.config.mjs`:

```js
{
  selector: "Literal[value=/var\\(--(gris|azul|verde|ambar|rojo|serie)-\\d/]",
  message: "No uses primitivas de color: usá un token semántico (--texto, --borde, --positivo…).",
},
{
  selector: "TemplateElement[value.raw=/var\\(--(gris|azul|verde|ambar|rojo|serie)-\\d/]",
  message: "No uses primitivas de color: usá un token semántico.",
},
{
  selector: "Literal[value=/\\b(rgba?|hsla?|oklch|oklab|color-mix)\\(/]",
  message: "Colores solo en estilos/tokens.css.",
},
```

Las series tienen su propio camino: los gráficos usan `--s1` a `--s8` (semánticos), nunca `--serie-…`.

## 2.4 Impresión

El bloque `@media print` de `base.css` se reemplaza: el script genera, dentro de `@media print`, las **primitivas de claro
bajo `[data-tema="oscuro"]` y bajo `:root`**, y el semántico de claro bajo el mismo selector. Así imprimir desde oscuro da
exactamente el tema claro, con los chips y los positivos/negativos correctos. Se mantiene `color-scheme: light`, los
ocultamientos y los `break-inside`.

## 2.5 Reemplazos mecánicos que acompañan al cambio

| Hoy | Después | Dónde |
|---|---|---|
| `hover:bg-elevado` (hover de fila, botón secundario, fantasma, item de lista) | `hover:bg-hover` | `Boton`, `Segmentado`, `Tabla`, filas |
| hover de opción **dentro de popover o menú** (`MultiSelectorPanel`, `Selector`, `PaletaComandos`) | `hover:bg-hover-elevado` | `ui/` |
| `border-borde-fuerte` en **campos y controles** (`Campo`, `CampoMonto`, `Selector`, `MultiSelector`, casilla, radio, interruptor, filtro de `Tabla`) | `border-borde-campo` | `ui/` |
| `border-borde` de **tarjetas** (`Tarjeta`, `Tabla` suelta, `MarcoGrafico`, `KpiCard`, `TarjetaMetrica`, `EstadoVacio`, `Esqueleto`) | `border-borde-tarjeta` | `ui/`, `dominio/`, `graficos/` |
| casilla o interruptor **marcado** con `border-primario-fondo` | queda `border-borde-campo` y el relleno `bg-primario-fondo` más el ícono ✓ | `ControlesFormulario`, `MultiSelectorPanel` |
| `var(--texto-h2)` | `var(--texto-titulo-seccion)` | 2 sitios |
| `var(--radio-xs)` / `var(--radio-pildora)` / `bg-superficie-2` | `var(--radio-sm)` / `var(--radio-pill)` / `bg-hundido` | `Pesos.tsx`, `Ordenes.tsx` |
| selección (`border-acento bg-elevado`) | `border-acento bg-info-fondo` | `ControlesFormulario` (2 sitios) |
| `accent-[var(--primario-fondo)]` en casillas nativas (`SelectorBrokers`) | desaparece con la casilla (5.7, N7) | |

Por qué el borde de campo no pasa también a `--borde-fuerte`: ese token sigue siendo el borde **decorativo** del botón
secundario y del popover (1,71 claro / 2,56 oscuro). Subirlo a 3:1 pondría marcos pesados en todo lo que no es un campo.

---

# PARTE 3 · Superficies (E2)

## 3.1 Tres niveles

| Nivel | Token | Claro | Oscuro | Qué es |
|---|---|---|---|---|
| Fondo | `--plano` | gris 2 `#f4f6f8` | gris 1 `#0b0d11` | La página |
| Superficie | `--superficie` | gris 1 `#fcfdff` | gris 2 `#1a1e22` | Tarjeta, tabla, panel |
| Elevado | `--elevado` | gris 3 `#eceff2` | gris 3 `#252a2f` | Popover, diálogo, panel flotante, aviso |
| (inset) | `--hundido` | gris 2 | gris 1 | Campo; bloque «hundido» (código, registro) |

Separación medida en oscuro: fondo → superficie 1,16:1, superficie → elevado 1,16:1 (hoy 1,05 y 1,07). Se distinguen sin
borde. En claro, la diferencia es menor (1,06 y 1,13): ahí la `Tarjeta` **sí lleva borde** (`--borde-tarjeta` = gris 6,
1,38:1) y los popovers llevan sombra. Es la convención habitual del tema claro y no contradice E2, que habla del oscuro.

## 3.2 Bordes

- **Oscuro:** `Tarjeta` sin borde (`--borde-tarjeta: transparent`). Los bordes de gris 6 (`--borde`, 1,81:1) aparecen solo
  donde separan contenido: divisores dentro de una tarjeta, cabecera de tabla, pie.
- **Popover, diálogo, panel lateral, aviso:** `border-borde-fuerte` (decorativo) más sombra, en los dos temas, porque flotan
  sobre contenido y el borde evita que se «mezclen» con una tarjeta de atrás del mismo tono.
- **Campos y controles:** `border-borde-campo` siempre (3:1).
- **Foco:** anillo de 2 px `--acento` con 2 px de separación (como hoy). Mide ≥ 6,04 sobre cualquier superficie.

## 3.3 Fin de «tarjeta dentro de tarjeta»

Una **sección es una sola superficie**. Dentro se separa con, en este orden de preferencia:

1. **Espacio** (`gap-4`, 16 px, o `gap-6`, 24 px entre grupos).
2. **Divisor** de una línea: `border-t border-borde pt-4` (o `divide-y divide-borde` en listas).
3. **Bloque hundido** (`Hundido`: `bg-hundido`, `rounded-[var(--radio-md)]`, `p-3`, **sin borde**), solo para contenido de
   otra naturaleza: un registro, un código, una cita, una vista previa. Nunca un hundido dentro de otro.

Prohibido: `border` **y** fondo propio (`bg-superficie|hundido|elevado`) en un hijo de `Tarjeta`, `Tabla` o `MarcoGrafico`.
Una fila de lista dentro de una tarjeta **no** es una caja: lleva divisor, no marco.

Cómo queda el código:

- `Tarjeta` gana `nivelTitulo?: 2 | 3` (h2 por defecto; h3 si está dentro de una sección con h2) para no romper
  `heading-order` de axe.
- Nuevo `ui/Hundido.tsx` (6 líneas).
- `Tabla`, `EstadoVacio`, `EstadoError` y `Esqueleto` ganan `incrustada?: boolean`: sin borde, sin fondo y sin radio. Dentro
  de una `Tarjeta` se pasa `incrustada`. Sueltas en la página, siguen siendo su propia tarjeta.
- La fila de `FilaMetricas` ya no tiene caja (G24 M15): se mantiene.

## 3.4 Inventario de cajas anidadas (para el trinquete de la regla V10)

Contenedores estructurales permitidos (cada uno es **su propia** tarjeta): `ui/Tarjeta.tsx`, `ui/Tabla.tsx`,
`ui/Esqueleto.tsx`, `ui/EstadoVacio.tsx`, `graficos/MarcoGrafico.tsx`, `pantallas/decidir/TarjetaMetrica.tsx`,
`dominio/KpiCard.tsx`, `main.tsx` (pantalla de error), diálogos y popovers.

Se arreglan en **G26** (componentes): `dominio/ResumenRiesgo.tsx` (3 cajas), `PanelIALocal.tsx` (2), `PreguntaleIA.tsx` (2),
`PresupuestoIA.tsx`, `SeccionInforme.tsx`, `SelectorBrokers.tsx` (2), `BandaAvisosDatos.tsx` (2), `IndicadorDatos.tsx` (2),
`LineaTiempoIA.tsx`, `RegistroActividad.tsx` (este es un hundido legítimo: pasa a `Hundido`), `ui/Pasos.tsx`, `ui/Segmentado.tsx` (su
pista es un control, no una caja: se queda).

Se arreglan en **G27** (pantallas): `Cartera.tsx`, `cartera/AsistenteImportarCsv.tsx` (2), `PanelGenerarInforme.tsx` (2),
`decidir/PasoPropuestas.tsx`, `decidir/PasoResultado.tsx`, `Observatorio.tsx`, `Registros.tsx`, `Actividad.tsx`.

La regla V10 guarda un archivo `scripts/baseline_cajas.json` con el conteo por archivo al cerrar G26. Solo puede bajar.
Al cerrar G27 queda en cero fuera de la lista de estructurales.

---

# PARTE 4 · Tipografía (E4)

## 4.1 Archivos

| Archivo | Origen | Licencia |
|---|---|---|
| `interfaz/public/fuentes/InterVariable.woff2` | Inter 4.x, release oficial en `github.com/rsms/inter` (el zip trae `InterVariable.woff2`) | SIL OFL 1.1 |
| `interfaz/public/fuentes/JetBrainsMono-Variable.woff2` | JetBrains Mono, release oficial en `github.com/JetBrains/JetBrainsMono` (`fonts/webfonts/JetBrainsMono[wght].woff2`, renombrado) | SIL OFL 1.1 |
| `interfaz/public/fuentes/OFL-Inter.txt` | texto de la OFL con la línea de copyright de Inter | |
| `interfaz/public/fuentes/OFL-JetBrainsMono.txt` | idem con la de JetBrains Mono | |

**Esto es una descarga de archivos de internet.** Según `AGENTS.md`, bajar archivos necesita permiso explícito de la
persona. Entonces:

- **Con permiso:** bajarlos de las dos páginas de releases de arriba (no de CDNs), verificar que sean `wOF2` (primeros 4 bytes), anotar el SHA-256 y la versión
  en `interfaz/public/fuentes/LEEME.md` (o en `decisiones_autonomas.md`) y copiar las OFL tal cual vienen en cada zip.
- **Sin permiso (lo esperable en modo autónomo):** **queda como pendiente de la persona**, como ya figura en ADR-002. El
  CSS de abajo ya está listo: sin los archivos, el navegador usa el respaldo y nada se rompe. G26 igual **cumple** su criterio
  porque el CSS, el stack y las pruebas están y se verifican con el respaldo (criterio F1 a F4).

## 4.2 CSS listo (en `base.css`; ya está así y se conserva)

```css
@font-face {
  font-family: "Inter Variable";
  src: url("/fuentes/InterVariable.woff2") format("woff2-variations");
  font-weight: 100 900; font-style: normal; font-display: swap;
}
@font-face {
  font-family: "JetBrains Mono Variable";
  src: url("/fuentes/JetBrainsMono-Variable.woff2") format("woff2-variations");
  font-weight: 100 800; font-style: normal; font-display: swap;
}
```

Stack en `tokens.css` (como hoy; el respaldo existe para Windows 11):

```css
--fuente-sans: "Inter Variable", "Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif;
--fuente-mono: "JetBrains Mono Variable", "Cascadia Mono", Consolas, ui-monospace, monospace;
```

Agregar en `base.css`: `font-optical-sizing: auto;` en `html` (Inter 4 trae eje óptico). Se conserva `font-feature-settings: "cv11", "ss01"`
y `font-variant-numeric: tabular-nums` en `html` (ADR-002). La CSP ya permite `font-src 'self'`.

## 4.3 Escala

| Nombre | Token | Tamaño / interlineado | Peso | Uso |
|---|---|---|---|---|
| Display | `--texto-display` | 32 / 40 | 600 | Cifra heroica (si una pantalla la usa) |
| Métrica | `--texto-metrica` (nuevo) | 28 / 36 | 600 | Cifra principal de una tarjeta de métrica y totales |
| Métrica secundaria | `--texto-kpi` (queda) | 24 / 32 | 600 | Las otras cifras de una fila de métricas (jerarquía de G24 M4) |
| Página | `--texto-titulo-pagina` | **22** / 28 (hoy 20) | 600 | `h1` |
| Sección | `--texto-titulo-seccion` | **16** / 24 (hoy 15 / 22) | 600 | `h2` de tarjeta, tabla |
| Cuerpo | `--texto-cuerpo` | 14 / 20 | 400 | Texto |
| Cuerpo denso | `--texto-cuerpo-sm` (queda) | 13 / 20 | 400–500 | Celdas de tabla y botón `md` |
| Etiqueta | `--texto-etiqueta` | 12 / 16 | 500 | Etiquetas, chips, ayudas, procedencia |

Se **retira** `--texto-micro` (11 px): 2 usos pasan a etiqueta (12). Todos los interlineados son múltiplos de 4.

**Pesos:** solo 400, 500 y 600. No hay `font-bold` en el código (se verificó: 117 `font-medium`, 74 `font-semibold`, 2
`font-normal`). Regla V11 prohíbe `font-bold|extrabold|black|thin|light`.

**Cifras:** `font-variant-numeric: tabular-nums` global en `html` (ya está) y la clase `.tabular-nums` queda para
contextos que lo pierdan (SVG, `font` abreviado). Para identificadores, códigos y tickers, `.cifra-tecnica` (mono con cero
cortado). **Los importes en pesos no usan mono**: van en Inter con dígitos tabulares.

**Reemplazos de tamaños sueltos** (para que todo salga de la escala): `text-2xl` (7 usos: `Mosaico`, `ResumenRiesgo`,
`Cartera`) → `text-kpi`; `text-lg` (`main.tsx`) → `text-titulo`; `text-base` (`AvisoLegalGate`) → `text-seccion`;
`text-[12px]` → `text-etiqueta`; `text-[13px]` → `text-cuerpo-sm`; `text-[15px]` de `SeccionInforme` (lectura larga) →
`text-cuerpo` con interlineado de 24 (`leading-6`). `text-sm` y `text-xs` de Tailwind ya miden 14/20 y 12/16 y se
aceptan. Se actualizan los `@theme inline`: `--text-titulo: 22px / 28px`, `--text-seccion: 16px / 24px`,
`--text-metrica: 28px / 36px`.

---

# PARTE 5 · Componentes y todos sus estados

Convenciones: «claro/oscuro» = que se revisa en los dos. Tamaños en px. Todos los colores son tokens semánticos.

## 5.1 `Chip` (E6)

**Qué es:** una etiqueta de **solo lectura**. No se enfoca, no se clica, no tiene hover. Si hace algo, es un `Boton` o un
enlace, no un chip.

**Anatomía:** alto 20, `px-2` (8), ícono de 12 + `gap-1` (4, hoy `gap-2`: el ícono pegado al texto se lee como una unidad),
texto 12/16 peso 500, radio `--radio-sm`, borde de 1 px.

**Tonos y ícono (el ícono acompaña al texto, el color no informa solo):**

| Tono | Cuándo | Ícono | Colores (texto / fondo / borde) | Ícono obligatorio |
|---|---|---|---|---|
| `positivo` | Estado bueno: listo, confirmado, más barato | ✓ `CircleCheck` | verde 11 / verde 3 / verde 7 | **sí** |
| `cautela` | Atención, parcial, estimado | ⚠ `TriangleAlert` | ámbar 11 / ámbar 3 / ámbar 7 | **sí** |
| `negativo` | Error, falla, no se pudo | ✕ `CircleX` (hoy `OctagonAlert`) | rojo 11 / rojo 3 / rojo 7 | **sí** |
| `info` | Etiqueta informativa (proveedor, «Principal», «Redactando») | ⓘ `Info` | azul 11 / azul 3 / azul 7 | opcional (`conIcono`) |
| `neutral` | Etiqueta sin valoración (costo, perfil, categoría) | — `CircleMinus` | gris 11 / gris 3 / gris 7 | opcional (`conIcono`) |

**API:** para `positivo`, `cautela` y `negativo` el ícono **siempre** se dibuja y `conIcono` no se acepta (el tipo de
TypeScript lo impide con una unión discriminada). Para `info` y `neutral`, `conIcono` es opcional y por defecto `false`.
`conPunto` y `puntoPulsante` se mantienen solo para «en curso» y siempre con texto; con `prefers-reduced-motion` el
punto queda fijo (ya lo hace el CSS global).

**Estados que se revisan** (muestrario, claro y oscuro, sobre `--superficie`, `--elevado` y `--hundido`):

| Estado | Esperado |
|---|---|
| Cada tono, texto corto | Ícono + texto; contraste K10 a K14 |
| Texto largo (> `max-w`) | Se corta con «…», el chip no rompe la fila; el texto completo en `Globo` (y `title` no: duplica el anuncio) |
| Solo número (`BandaAvisosDatos`: «3») | Ícono + número; el nombre accesible dice «Atención: 3» (se agrega `aria-label` cuando el hijo es solo número) |
| En tabla, celda angosta | No se parte en dos renglones (`whitespace-nowrap`) |
| Contraste forzado (Windows) | El borde se ve (`border-color` queda en `currentColor` bajo `forced-colors`) |
| Visión sin color (`achromatopsia`) | ✓, ⚠ y ✕ se distinguen por forma |
| Foco / hover / activo | **No existen** (no es un control) |
| Deshabilitado | **No existe** |

**Nombre accesible:** el ícono es `aria-hidden`; para los tres tonos de estado se agrega un texto `sr-only` antepuesto
(«Correcto: », «Atención: », «Error: ») **solo cuando el texto visible no deja claro el estado**. Si el texto ya dice «Error: …» o
«Listo», no se repite (sería leer dos veces). Regla simple para quien desarrolla: la prop `lector?: string` lo pone; sin
la prop, no hay prefijo.

## 5.2 `SinDato` (nuevo; cierra la objeción N4 y el «chip Sin dato uniforme» de E10)

Hoy «Sin dato» se dibuja de cuatro maneras: `<Chip tono="neutral">Sin dato</Chip>` (12 sitios), texto grande gris en
`TarjetaMetrica`, `Cifra` con chip, y «s/d» crudo. Queda **una**.

- Componente `SinDato` en `ui/`: ícono `Minus` de 12 (14 si `tamano="cuerpo"`) + texto «Sin dato», color `--texto-2`, **peso 400**,
  sin fondo ni borde. Contraste ≥ 7,88 / 8,00 (K4).
- `tamano`: `"etiqueta"` (12/16, en tablas y chips de fila), `"cuerpo"` (14/20), `"cifra"` (24/32 o 28/36 con la tarjeta; sin
  ícono, solo el texto, para no competir con una cifra vecina).
- `motivo?: string`: si viene, va en un `Globo` y en `aria-describedby`; y en tarjetas el motivo **se muestra en texto
  debajo** (como en G24 §1.7).
- **Nunca** negrita, nunca `--texto` ni `--texto-3`, nunca en color de estado. Es el mismo peso en «Costo total» y en «% del
  aporte» (N4).
- `Cifra` y `TarjetaMetrica` y `CompararBrokers` lo usan; `<Chip tono="neutral">Sin dato</Chip>` se reemplaza en los 12 sitios
  (`Acciones`, `Cartera` ×4, `LoteOrdenes`, `PresupuestoIA`, `AvisoPlanDecision`, `Pesos`, `Seguimiento`, `KpiCard`,
  `TablaCompras`).
- `textos.estados.sinDato` pasa de «s/d» a «Sin dato» (pendiente de G24 §textos). `formatearCifra` sigue devolviendo la
  cadena interna `"s/d"` para exportar a CSV (decisión del motor); la pantalla nunca la muestra.

## 5.3 `Boton` (G22 ya lo hizo: revisión)

La base de G22 es correcta (deshabilitado sin relleno, borde punteado, `motivoDeshabilitado` con `aria-disabled`, sin
opacidad). **Lo que mantengo:** el motivo enfocable y anunciado, el globo, el área ≥ 24 px (28/32/36 de alto).
**Lo que cambia** (siete puntos):

| N.º | Cambio | Por qué |
|---|---|---|
| R1 | `cargando` usa `aria-disabled` + `aria-busy` y **no** `disabled` | Con `disabled` el botón pierde el foco al hacer clic y el teclado queda en `body` |
| R2 | `fantasma` y `enlace` deshabilitados: **sin borde punteado**, solo `--texto-3` y sin subrayado | Un fantasma no tiene borde cuando está activo: el punteado lo vuelve una caja |
| R3 | Hover del secundario y del fantasma: `--hover` (no `--elevado`); `peligro`: `--negativo-fondo` | Tokens nuevos (2.5) |
| R4 | Borde del secundario sigue en `--borde-fuerte` (decorativo, el texto ya lo identifica) | No es un campo |
| R5 | En formularios, cuando el botón está deshabilitado **y** la persona necesita saber qué hacer, el motivo se repite como texto visible debajo (`ayuda`), no solo en el globo | El globo no existe en pantalla táctil |
| R6 | `primario`: `bg-primario-fondo`, hover `bg-primario-hover`; blanco encima ≥ 5,74 / 5,28 y hover ≥ 7,02 / 4,61 (K7, K8) | Medido |
| R7 | `tamano="sm"` mide 28; ninguna variante baja de 24 px de alto | WCAG 2.5.8 |

**Matriz de estados (cinco variantes × estado), claro y oscuro, en el muestrario:**

| Estado | primario | secundario | fantasma | peligro | enlace |
|---|---|---|---|---|---|
| Reposo | azul 9, texto blanco | `--superficie`, borde `--borde-fuerte`, texto `--texto` | transparente, `--texto-2` | transparente, borde `--negativo-borde`, `--negativo` | transparente, `--acento` |
| Hover | azul 10 | `--hover` | `--hover`, `--texto` | `--negativo-fondo` | subrayado |
| Foco | anillo 2 px `--acento`, separación 2 | idem | idem | idem | idem |
| Activo | baja 0,5 px (como hoy) | idem | idem | idem | idem |
| Cargando | ícono girando, `aria-busy`, texto `--texto-2`, aspecto de deshabilitado | idem | idem | idem | idem |
| Deshabilitado | borde punteado `--borde-fuerte`, texto `--texto-3`, sin relleno | idem | **sin borde**, `--texto-3` | borde punteado | **sin borde**, `--texto-3`, sin subrayado |
| Deshabilitado con motivo | como deshabilitado + enfocable + globo + texto `sr-only` | idem | idem | idem | idem |

El deshabilitado nunca usa `opacity`. Nunca se parece a un primario: no tiene azul.

## 5.4 `Cifra` (G24 ya hizo el modo compacto: revisión)

El modo compacto está bien resuelto (medición con `ResizeObserver`, `Globo` con el valor completo, texto `sr-only` en
palabras). **Queda, y cambia:**

| N.º | Cambio | Por qué |
|---|---|---|
| N1 | Prop `tamano?: "metrica" \| "kpi" \| "cuerpo"` (28/36, 24/32, 14/20). Se retiran los `text-[28px]` y `text-[length:…]` sueltos de `TarjetaMetrica` | Una sola fuente de verdad de la escala |
| N2 | La constante `28` de `reservado` (ícono 24 + 4) pasa a `const ANCHO_AVISO_PROCEDENCIA = 28` con comentario | Hoy es un número mágico acoplado al botón de procedencia |
| N3 | El estado sin dato usa `SinDato` (5.2) | Peso y color uniformes |
| N4 | Nunca color de signo: la cifra va siempre en `--texto`. El signo lo da «+/−» y, afuera de la cifra, el ícono ↗/↘ | G24 M9; y evita pedir 7:1 al verde y al rojo |
| N5 | Si ni el modo compacto entra (tarjeta de menos de ~100 px), la cifra **no se corta con puntos suspensivos**: la grilla impide anchos así (`min-w` de la tarjeta de 168) y hay una prueba | Un número cortado es un número equivocado |
| N6 | El botón de procedencia (ⓘ) en `--texto-3`: ≥ 4,94 / 4,91; el área ya es 24 × 24 | Medido |

**Estados:** completa, compacta (`auto`, `si`), sin signo / con signo, sin dato, con y sin procedencia, cada `tamano`,
cargando (esqueleto de la altura del `tamano`: 36, 32 o 20), en claro y oscuro. Con aporte de 999.999.999 y a 1024 de ancho:
`getClientRects().length === 1` y `scrollWidth <= clientWidth` (la condición C1 de mi revisión de G24 sigue pendiente de
evidencia: es criterio N-C1 de abajo).

## 5.5 `Tarjeta` (una sola superficie)

Anatomía: `--superficie`, borde `--borde-tarjeta`, radio `--radio-lg`, padding `--esp-tarjeta`, cabecera
(`h2` 16/24 peso 600 + subtítulo 12/16 `--texto-2` + acción a la derecha), cuerpo, pie (`border-t border-borde`, 12/16
`--texto-3`).

| Estado | Esperado |
|---|---|
| Normal, con y sin cabecera, con acción, con pie | Una superficie. Separación entre cabecera y cuerpo: 16 |
| `compacta` | Padding 16 (en densidad compacta, 12) |
| Cargando | Esqueletos **incrustados** (sin cajas); `aria-busy` en la sección |
| Vacío | `EstadoVacio incrustada` |
| Error | `EstadoError incrustada` con acción «Reintentar» |
| Hijos con caja propia | **No**. Divisor, espacio o `Hundido` (3.3) |
| Interacción | La tarjeta **no es clicable ni tiene hover**. Si una tarjeta lleva a algún lado, lleva un enlace explícito |
| Encabezados | `nivelTitulo` 2 o 3 |
| Sombra | Ninguna (`--sombra-1: none`) |

## 5.6 Objeciones de `g24_revision_ux.md` asignadas a G26

| N.º | Objeción | Cambio concreto |
|---|---|---|
| **1** | Las cifras de la fila quedan desalineadas (etiqueta de 2 renglones en una tarjeta) | La fila de etiqueta de **todas** las `TarjetaMetrica` mide `min-h-8` (32 = 2 × 16), `line-clamp-2` (el texto completo ya está en el popover) y `items-start`; la cifra va siempre debajo de esa altura. Criterio: la `top` de las seis cifras es idéntica a 1280 y a 1024, claro y oscuro |
| **2** | «Comparar brokers»: el motivo repite el broker y usa jerga («cedear», «catálogo») | Función de presentación `motivoVisible(motivo)` en `CompararBrokers.tsx` (el texto del servidor no cambia). Quita el prefijo `^[^:]+: `. Regla 1: `falta comisión de {clase} en el catálogo.` → «Todavía no tenemos la comisión de {clase en plural}. Podés cargarla en Configuración → Perfil y brokers.» Regla 2: `los tramos de comisión de {clase} no dicen desde qué volumen rige cada uno.` → «Los tramos de comisión de {clase en plural} no dicen desde qué monto rige cada uno. Revisá el tarifario.» Otro motivo: solo se quita el prefijo. Clase en plural: la etiqueta que ya usa `TablaCompras` («CEDEARs», «acciones», «bonos»…); nunca el id interno |
| **3** | La ayuda del multiselector promete lo que no se puede cumplir con 0 tarifas | Con 0 tarifas en los elegidos: «Comparamos los que tengan tarifa cargada.» Con al menos una: los textos actuales (`ayudaTodos`, `ayudaVarios`) |
| **4** | «Sin dato» con distinto peso | `SinDato` (5.2) |
| **6** | Franja en blanco de ~30 px en «Qué comprar ahora» y dos puntos sueltos | Tres cosas, en este orden. (a) En `Tabla`, la barra de filtro (`min-h-10`) se dibuja solo si hay `filtrable` o `controlesFiltro` **con contenido** (hoy `controlesFiltro` es truthy aunque sea un fragmento vacío; se comprueba en `TablaCompras`). (b) Los puntos sueltos son los indicadores de orden (`ArrowUpDown`) de columnas ordenables sin orden activo: se muestran solo al pasar el mouse o al enfocar la cabecera, y en la columna ordenada. (c) Criterio medible: la distancia del título al primer renglón de encabezados ≤ 16 px y ningún `svg` visible en encabezados sin orden activo en reposo. Quien desarrolla confirma la causa con las herramientas del navegador antes de tocar |
| **7** | Dos controles para el mismo dato en Configuración | **Decisión de diseño:** manda el `MultiSelector` («Brokers que usás»). Las tarjetas de abajo quedan solo para los **elegidos** y se titulan «Tus brokers»: muestran plan de comisiones y «Marcar como principal», **sin casilla**. Un broker no elegido no tiene tarjeta (se agrega desde el multiselector). Se retira `accent-[var(--primario-fondo)]` |
| **8** | Avatar «I(» y plan «estandar» | `Monograma` (en `SelectorBrokers` y donde se repita): 1.º `nombre_corto` si tiene ≤ 4 letras («IOL», «PPI», «IEB»); 2.º sigla entre paréntesis; 3.º iniciales de las dos primeras palabras **solo con letras** (`[\p{L}]`). Hasta 3 letras, 12 px, peso 600, círculo de 32. Plan: `etiquetaPlan(id)` con diccionario en `textos/` (`estandar` → «Estándar»); para un id desconocido, `_` por espacio y primera en mayúscula, nunca el id crudo |
| **9** | Muestrario sin las secciones de §5.8 | **Ya se hizo en G24** (`MuestrarioCifras`, `MuestrarioDecidir`, `MuestrarioMultiSelector`, `MuestrarioProgreso`, `MuestrarioFuentes`). G26 las revisa con los tokens nuevos y suma las secciones de 5.8 |
| 5 | Jerarquía de bloques en «Decidir hoy» | **No es de G26**: es G27 (E7). Sigo pidiendo que la fila de resultados entre en la primera pantalla a 1024×680 |

## 5.7 Muestrario UI (E11): secciones que G26 suma

Se agregan al muestrario (modo depuración), en este orden, antes de las secciones de G22/G24, que se conservan:

1. **Escalas:** las 14 en barras de 12 casilleros con su número, claro y oscuro lado a lado, y los contrastes de K1 a K19 leídos
   del CSS en vivo (`getComputedStyle`) con su resultado ✓/✗ (es una prueba visual de que el CSS y la spec coinciden).
2. **Superficies:** fondo, superficie, elevado y hundido apilados; una tarjeta con divisor; un `Hundido`; el **contraejemplo**
   «caja dentro de caja» marcado como prohibido.
3. **Tipografía:** las 8 filas de 4.3 con un renglón de ejemplo, y una línea con dígitos tabulares alineados.
4. **Chip:** matriz tono × (corto, largo, solo número, con y sin ícono opcional) en las tres superficies.
5. **SinDato:** los tres tamaños, con y sin motivo.
6. **Boton:** la matriz de 5.3 completa (5 variantes × 7 estados), con un botón de cada una forzado en `:hover` y `:focus-visible` con
   una clase de prueba (`data-forzar-estado`).
7. **Cifra:** `metrica`, `kpi`, `cuerpo`; completa y compacta; sin dato; en un contenedor de 168 px.
8. **Tarjeta:** todos los estados de 5.5.
9. **Densidad:** un interruptor «Cómoda / Compacta» **dentro** del muestrario que alterna `data-densidad` y muestra una tabla de 5 filas,
   una lista y una fila de métricas.

---

# PARTE 6 · Densidad (E8)

## 6.1 Tokens

La preferencia «Cómoda / Compacta» ya existe (`AparienciaTab`, `data-densidad` en `<html>`). Lo que falta es que **la
lean los componentes**: hoy `Tabla` fija `h-10` y `py-2`, y solo `FilaFuente` usa `--esp-celda-y`.

| Token | Cómoda (por defecto) | Compacta | Quién lo lee |
|---|---|---|---|
| `--esp-tarjeta` | 20 | 16 | `Tarjeta` (padding) |
| `--esp-tarjeta-metrica` (nuevo) | 16 | 12 | `TarjetaMetrica` (G24 §1.2) |
| `--esp-celda-y` | **8** (hoy 10: fuera de la grilla de 4) | 4 | celdas de `Tabla` |
| `--esp-celda-x` | 12 | 8 | celdas de `Tabla` |
| `--alto-fila` (nuevo) | 40 | 32 | `min-height` de fila de `Tabla` |
| `--alto-fila-lista` (nuevo) | 56 | 48 | filas de lista (`FilaFuente`, `MultiSelectorPanel` mantiene sus 44 mínimos: son táctiles) |
| `--gap-grilla` | 16 | 12 | grillas de tarjetas |
| `--gap-seccion` | 24 | 16 | espacio entre secciones de una pantalla |

**Qué no cambia con la densidad:** el alto de botones y campos (28/32/36, mínimo táctil 24), el tamaño de letra, las
alturas de los controles del multiselector y del popover. La densidad aprieta el **espacio**, no los blancos de clic ni
la lectura. En compacta, la fila más baja mide 32 px (≥ 24).

`Tabla`: `className="h-10"` → `style` o clase `h-[var(--alto-fila)]`; `py-2` → `py-[var(--esp-celda-y)]`; `px-3` → `px-[var(--esp-celda-x)]`.
La prop `compacta` de `Tabla` (que hoy es `h-8` / `h-10`) queda solo como **forzado** para tablas que siempre son densas
(por ejemplo, el registro de actividad); sin la prop, manda la preferencia.

## 6.2 Dónde se persiste

- **Hoy:** `localStorage["inversor:densidad"]` (`"comoda"` | `"compacta"`) y, en paralelo, `PUT /api/v1/preferencias/densidad`
  (la clave ya está permitida en `adaptadores/base/preferencias.py`). Se aplica antes del primer render con
  `aplicarPreferenciasIniciales()` (sin parpadeo).
- **Cambio:** al arrancar, si `localStorage` no tiene la clave (instalación nueva, otro perfil de Edge, datos del navegador
  borrados), se lee `GET /api/v1/preferencias` y se aplica la del servidor. Eso hoy no ocurre: la densidad (y el tema) se
  pierden al borrar los datos del navegador, aunque el servidor las tenga guardadas. Vale lo mismo para `tema` y
  `sin_solo_color`.
- **Etiqueta:** «Densidad de tablas» → «Densidad» (también mueve tarjetas y listas), con descripción: «Compacta muestra más filas
  en pantalla. Los botones y los campos no cambian de tamaño.»

---

# PARTE 7 · Reglas automáticas

## 7.1 `scripts/validar_paleta.py` ampliado

Hoy valida solo las 8 series. Pasa a leer el CSS **resolviendo `var(--…)`** por tema (parser de bloques `:root` y
`[data-tema="oscuro"]` que sigue `var(--x)` hasta un hex). Reglas nuevas (todas fallan con exit 1, y se corren en los dos
temas):

| Id | Regla |
|---|---|
| V1 | Las 14 escalas × 12 pasos × 2 temas están en el CSS y **coinciden** con `python scripts/generar_escalas.py --verificar` (nadie edita hex a mano) |
| V2 | Los contrastes K1 a K15 de 1.4 (mínimos), calculados sobre los hex resueltos |
| V3 | Los semánticos de 2.1 existen en los dos temas y resuelven a un paso de escala (o a los literales permitidos: `--primario-texto`, `--scrim`, `--borde-tarjeta` oscuro, sombras) |
| V4 | Ninguna primitiva se usa fuera de `estilos/tokens.css` (2.3) |
| V5 | Todo `var(--x)` que aparece en `src/` está definido en `tokens.css` (excepto `--radix-*`, `--tw-*`, `--spacing`). Hoy falla con 3 nombres (§0, punto 1) |
| V6 | Toda clase semántica de Tailwind (`bg|text|border|ring|fill|stroke|divide|outline-<familia>…`) con una de las familias (`plano|superficie|elevado|hundido|hover|borde|texto|primario|acento|positivo|cautela|negativo|info|neutral`) existe en `@theme inline`. Hoy falla con `bg-superficie-2` |
| V7 | Sin hex ni `rgb()`/`rgba()`/`hsl()`/`oklch()` fuera de `tokens.css` (incluye `base.css`) |
| V8 | Las series (reglas actuales: ΔE adyacente ≥ 15, protan/deutan ≥ 8, `< 3:1` solo si hay «Ver como tabla») sobre los hex resueltos |
| V9 | Separación de niveles en oscuro: `superficie/plano` y `elevado/superficie` ≥ 1,12 (K16, K17); `hover/superficie` ≥ 1,15 (K19) |
| V10 | Cajas anidadas: cuenta por archivo `border border-borde… bg-(superficie\|hundido\|elevado)` (con `rounded`) fuera de la lista estructural (3.4); no puede subir respecto de `scripts/baseline_cajas.json` |
| V11 | Tipografía: tamaños `text-[Npx]` solo en {12, 13, 14, 16, 22, 24, 28, 32}; pesos solo `font-normal|medium|semibold`; existe `public/fuentes/*.woff2` (**advertencia**, no error, mientras la descarga sea pendiente de la persona) |
| V12 | Tokens de densidad definidos en `:root` y en `[data-densidad="compacta"]` (todos los de 6.1), y la compacta nunca baja `--alto-fila` de 32 |

`verificar.ps1` ya llama a `validar_paleta.py` (paso 12) y suma `generar_escalas.py --verificar` en el mismo paso.
Las pruebas del propio script van en `codigo/tests/` (sin red): una paleta rota a propósito en un directorio temporal tiene
que fallar cada regla.

## 7.2 ESLint

En `eslint.config.mjs`, `no-restricted-syntax` ya prohíbe hex sueltos y espaciado fuera de la grilla. Se suma:

- **No primitivas ni colores** (2.3): los tres selectores de arriba.
- **Grilla de 4 px en valores arbitrarios.** La regla de espaciado actual solo mira las clases de la escala de Tailwind
  (`p-1.5`, `gap-7`…). Falta `p-[13px]`, `h-[18px]`, `w-[90px]`. Selector (probado contra 0 a 400: acierta en todos los casos):

```js
{
  selector:
    "Literal[value=/(^|[\\s:])-?(p|px|py|pt|pb|pl|pr|m|mx|my|mt|mb|ml|mr|gap|gap-x|gap-y|space-x|space-y|h|w|min-h|min-w|max-h|max-w|size)-\\[(\\d*[13579]|\\d*[02468][26]|\\d*[13579][048]|[26]|\\d+\\.\\d+)px\\]/]",
  message: "Medida fuera de la grilla de 4 px: usá un múltiplo de 4 (o un token).",
},
```

Hoy lo incumplen cuatro: `mt-[3px]` (`CandidatosFeed`) → `mt-1` y se revisa la alineación del ícono; `mt-[2px]` (`MultiSelectorPanel`) → `mt-0.5`
no (también fuera) → alinear con `items-start` y `pt-1`; `h-[18px]` (interruptor) → `h-5` (20) con `w-9` (36); `w-[90px]`
(esqueleto) → `w-24` (96). Para `text-[…px]` rige V11.

- **Tamaños de letra fuera de escala** (V11) también como selector de ESLint, para que se vea en el editor.

---

# PARTE 8 · Criterios verificables

Se revisan con capturas de Playwright en **claro y oscuro**, a **1280×820 y 1024×680** (más 640×800 para zoom de 200 %), y con
axe. Cada fila dice cómo se comprueba. «Muestrario» = `/sistema/muestrario`.

## 8.1 Tokens y color

| Id | Criterio | Cómo |
|---|---|---|
| Z1 | `python scripts/generar_escalas.py --verificar` sale 0; el CSS no tiene hex que no estén en las tablas de 1.3 | Comando |
| Z2 | `validar_paleta.py` sale 0 con V1 a V12 (V11, con advertencia si faltan las fuentes) | Comando |
| Z3 | K1 a K19 con los números de 1.4 o mejores | Salida del validador |
| Z4 | Ningún componente usa primitivas ni colores sueltos | V4, V7, ESLint |
| Z5 | En oscuro, fondo / superficie / elevado se distinguen **sin mirar el borde**: la `Tarjeta` oscura no tiene borde computado visible (`border-color: transparent`) y aun así se distingue de `--plano` | Captura 1280 oscuro; `getComputedStyle` |
| Z6 | `--borde-campo` ≥ 3:1: se mide el borde **real renderizado** de `Campo`, `Selector`, casilla, radio e interruptor contra el fondo de su contenedor, en claro y oscuro, también dentro de un popover | Prueba con captura + cálculo en página |
| Z7 | Cifra principal ≥ 7:1: el color computado de las seis cifras de `FilaMetricas` y del «Sin dato» grande contra su fondo | `getComputedStyle` + fórmula |
| Z8 | Positivo y negativo **por modo**: el color computado de un chip ✓ y de un ✕ en claro es distinto del de oscuro y cumple 4,5:1 sobre su fondo | Prueba |

## 8.2 Superficies

| Id | Criterio | Cómo |
|---|---|---|
| S1 | Ninguna caja con borde y fondo propios dentro de `Tarjeta`/`Tabla` en `ui/` y `dominio/` (V10, baseline) | Comando |
| S2 | La `Tarjeta` en claro tiene borde `--borde-tarjeta`; en oscuro, no | Captura |
| S3 | Popover, diálogo y panel lateral: `--elevado`, borde `--borde-fuerte`, sombra | Captura del multiselector abierto y del diálogo |
| S4 | `heading-order` de axe sin violaciones con `nivelTitulo` | axe |

## 8.3 Tipografía

| Id | Criterio | Cómo |
|---|---|---|
| F1 | `getComputedStyle(h1).fontSize` = 22 px; `h2` de tarjeta = 16; cuerpo = 14; etiqueta = 12; cifra métrica = 28; kpi = 24; display = 32 | Prueba de página |
| F2 | Pesos computados solo 400, 500 o 600 en todo el muestrario | Recorrido del DOM |
| F3 | `font-variant-numeric` contiene `tabular-nums` en toda cifra (`[data-cifra]`, tablas, tarjetas) | `getComputedStyle` |
| F4 | `font-family` computada empieza con «Inter Variable». Con los archivos: `document.fonts.check('14px "Inter Variable"')` es `true`. **Sin los archivos (pendiente de la persona):** el criterio es que la pila de respaldo se aplique sin errores de consola ni de CSP | Prueba; consola |
| F5 | Si están los archivos: existen `OFL-Inter.txt` y `OFL-JetBrainsMono.txt` y el SHA-256 está anotado | Archivos |

## 8.4 Componentes

| Id | Criterio | Cómo |
|---|---|---|
| C1 | Los tres tonos de estado **siempre** tienen ícono: prueba de componente sobre los 5 tonos; `positivo`/`cautela`/`negativo` sin ícono no compila (TypeScript) | Vitest + `tsc` |
| C2 | Con visión `achromatopsia` y `deuteranopia`, ✓, ⚠ y ✕ se distinguen por forma | Captura con `Emulation.setEmulatedVisionDeficiency` |
| C3 | El chip largo se corta y no rompe la fila; el texto completo está en el `Globo` | Captura a 1024 |
| C4 | `SinDato`: mismo `font-weight` (400) y color (`--texto-2`) en «Costo total» y «% del aporte», y en `TarjetaMetrica` | `getComputedStyle` |
| B1 | La matriz de 5.3 renderiza los 7 estados × 5 variantes; ninguna celda deshabilitada tiene `opacity` ≠ 1 ni fondo | Muestrario |
| B2 | Botón `cargando` mantiene el foco (`document.activeElement` no cambia a `body`) | Vitest |
| B3 | Fantasma y enlace deshabilitados sin borde; primario, secundario y peligro con `border-style: dashed` | `getComputedStyle` |
| B4 | Contraste del botón primario K7, K8 en reposo y en hover forzado | Prueba |
| N-C1 | Con aporte de 999.999.999 a 1024×680, las seis cifras de la fila: `getClientRects().length === 1` y `scrollWidth <= clientWidth`; texto `$ 1.000 M` o `$ 1,12 M` según la tabla de G24 1.3 | e2e |
| N1 | La `top` de las seis cifras de la fila es idéntica (±0) a 1280 y a 1024 | `getBoundingClientRect()` |
| N2 | El motivo de «Comparar brokers» no empieza con el nombre del broker ni contiene «catálogo» ni «cedear» (minúscula) | Texto del DOM |
| N3 | Con 0 tarifas elegidas la ayuda del multiselector dice «Comparamos los que tengan tarifa cargada.» | Prueba de pantalla |
| N6 | «Qué comprar ahora»: del título al primer encabezado ≤ 16 px; sin `svg` visible en encabezados sin orden en reposo | `getBoundingClientRect()` |
| N7 | Configuración → Perfil: un solo control de selección de brokers; las tarjetas de abajo no tienen casilla | Texto del DOM |
| N8 | Avatar de IEB = «IEB»; ningún `estandar` visible sin tilde en la pantalla; `etiquetaPlan('estandar')` = «Estándar» | Prueba + captura `sistema-perfil` |
| T1 | `Tarjeta` en el muestrario: sin hijos con borde y fondo propios; `h2` o `h3` según `nivelTitulo` | DOM + axe |

## 8.5 Densidad

| Id | Criterio | Cómo |
|---|---|---|
| D1 | Con `data-densidad="compacta"` los tokens de 6.1 valen lo de la columna «Compacta» y `--alto-fila` ≥ 32 | `getComputedStyle(documentElement)` |
| D2 | Una `Tabla` de 5 filas mide 40 px por fila en cómoda y 32 en compacta (±0) | `getBoundingClientRect()` |
| D3 | El alto de `Boton`, `Campo` y `Selector` es igual en las dos densidades | Idem |
| D4 | La preferencia sobrevive a borrar `localStorage` si el servidor la tiene (GET de arranque) | Prueba con `msw` |
| D5 | «Sistema» sigue la preferencia del sistema operativo: con `prefers-color-scheme: light` da `data-tema="claro"` (corrige `matches ? "oscuro" : "oscuro"`) | Prueba con `matchMedia` simulado |

## 8.6 axe y capturas

- **axe:** etiquetas `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`, `best-practice` (hoy `a11y.spec.ts` usa
  `wcag2a`, `wcag2aa`, `wcag22aa`: se amplía). **Cero violaciones** en claro y oscuro, a 1280×820 y 1024×680, en el
  muestrario completo y en las pantallas ya cubiertas. Reglas a mirar: `color-contrast`, `button-name`, `aria-allowed-attr`,
  `scrollable-region-focusable`, `heading-order`, `nested-interactive`, `list`, `definition-list`.
- **Capturas:** el muestrario completo (`fullPage`) en los cuatro tamaños × tema; yo reviso contra las secciones de 5.7.
  Se regeneran **a propósito** (10.3).

---

# PARTE 9 · Textos literales (voseo)

Para copiar a `interfaz/src/textos/`.

| Dónde | Texto |
|---|---|
| `SinDato` | «Sin dato» |
| Motivo sin tarifa de CEDEARs (presentación) | «Todavía no tenemos la comisión de CEDEARs. Podés cargarla en Configuración → Perfil y brokers.» |
| Motivo de tramos | «Los tramos de comisión de {clase} no dicen desde qué monto rige cada uno. Revisá el tarifario.» |
| Ayuda del multiselector con 0 tarifas | «Comparamos los que tengan tarifa cargada.» |
| Configuración → título de las tarjetas | «Tus brokers» |
| Configuración → ayuda | «Elegí los brokers arriba. Acá definís el plan de comisiones y cuál es el principal.» |
| Densidad (etiqueta) | «Densidad» |
| Densidad (descripción) | «Compacta muestra más filas en pantalla. Los botones y los campos no cambian de tamaño.» |
| Prefijos `sr-only` del chip | «Correcto: », «Atención: », «Error: » |
| Planes | `estandar` → «Estándar» |

---

# PARTE 10 · Decisiones, objeciones y riesgos

## 10.1 Decisiones que tomé

1. **`--texto-3` apunta al paso 10 del gris**, no al 11. Necesito tres niveles de texto y la escala tiene dos pasos de texto.
   El paso 10 del gris se construye como texto (≥ 4,5:1 sobre gris 3). Es la única excepción a «roles fijos».
2. **El gris 8 está calibrado a 3:1.** Cuesta un salto en la escala (0,82 → ~0,62 en claro), pero es lo único que cumple
   1.4.11 sin inventar un token aparte. `--borde-fuerte` (gris 7) queda para lo decorativo.
3. **Tarjeta sin borde solo en oscuro.** En claro el contraste entre niveles (1,06 y 1,13) no alcanza; el borde lo suple.
4. **Series sin cambios** (anclas = valores actuales). Tocarlas mueve los gráficos y el criterio de distinción ya validado.
5. **Se mantienen 24 px (`--texto-kpi`) y 13 px (`--texto-cuerpo-sm`)** además de la escala de E4. E4 pide métrica 28 y
   cuerpo 14. Sin el 24, las cinco cifras secundarias de la fila de G24 pasarían a 28 y se perdería la jerarquía de M4.
   Sin el 13, cambian 71 usos (tablas, botones) de golpe. Los dos quedan marcados como «denso» y «secundaria».
6. **Íconos de estado:** `CircleX` en lugar de `OctagonAlert` para ✕ (G24 ya lo había propuesto).
7. **`SinDato` es texto, no chip.** Cumple el «chip uniforme» de E10 en espíritu (un solo componente) y la objeción N4
   (peso normal, sin destacar).

## 10.2 Objeciones al diseño (para quien decide)

- **O1. Inter y JetBrains Mono necesitan descargar archivos.** `AGENTS.md` pide permiso explícito. Si no se autoriza, G26
  cierra con la pila de respaldo (Segoe UI) y el punto E4 queda pendiente de la persona. Las capturas se regeneran con Segoe
  UI, y **se vuelven a regenerar** el día que lleguen los archivos (Inter es más ancha: algunas filas pueden cambiar de
  renglón). Recomiendo pedir el permiso antes de cerrar G26 para regenerar una sola vez.
- **O2. Las series claras `--s2` a `--s5` no llegan a 3:1** contra la superficie (2,02 a 2,83). Es deuda anterior. Se compensa con
  «Ver como tabla»; no la arreglo porque cambiar los colores rompe la distinción validada entre series.
- **O3. `--texto` claro baja de 18,9 a 14,0 en el peor caso** (sobre `--elevado`; sobre `--superficie` mide 15,9). Es un cambio
  deliberado: el texto casi negro puro vibra sobre el gris tintado. Sigue 2 veces por encima del 7:1.
- **O4. Cambiar el borde de campo a 3:1 se nota.** Los campos, casillas e interruptores quedan con un marco claramente más
  marcado, sobre todo en oscuro (de 1,6:1 a 3,15:1). Es lo que exige WCAG 1.4.11; no hay forma más suave de cumplirlo.
- **O5. Los `Chip` de estado ganan 16 px de ancho** (el ícono). En tablas angostas pueden cortar su texto. Se prueba en las
  pantallas con más chips (`Cartera`, `LoteOrdenes`, `SeccionInforme`) y, si no entra, el texto se acorta, nunca se quita el ícono.
- **O6. «Densidad compacta» no toca botones ni campos** a propósito (objetivo táctil). Si la persona espera «todo más
  chico», no lo va a ver; la descripción de 6.2 lo avisa.
- **O7. Lo que no entra en G26:** E7 (tres zonas de «Decidir hoy», objeción 5), E9 (procedencia uniforme), E10 (cierre de DS6 a
  DS13, gráficos con crosshair) y las cajas anidadas de `pantallas/` (3.4) son de G27.

## 10.3 Riesgo principal: cambiar la paleta mueve todas las capturas

`visual.spec.ts` compara con `maxDiffPixelRatio: 0.01`. Cambian los fondos, los bordes y el texto de **todas** las
pantallas, y el tamaño de títulos. Se mueven:

| Capturas | Cantidad | Qué cambia |
|---|---|---|
| `visual.spec.ts-snapshots/*` (bonos, este-mes, estrategias, observatorio y sus 4 pestañas, planes, proyecciones, sistema-ia, sistema-perfil) | **30** archivos, claro y oscuro | Todo: fondos, bordes, texto, chips con ícono, títulos de 22 / 16 |
| `este-mes-*` y `sistema-perfil-*` | 6 + 2 | Además: cifras alineadas (N1), avatar IEB, «Estándar», un solo control de brokers (N7), franja de la tabla (N6) |
| `capturas_e9/muestrario_claro.png` y `_oscuro.png` | 2 | Muestrario nuevo (5.7) |
| Capturas del README (`CAPTURAS_README=1 npx playwright test --project=readme`) | todas | Son de G28: se regeneran allí, no en G26 |

Plan: (1) implementar y pasar axe y V1 a V12 **antes** de tocar capturas; (2) regenerar una vez con
`npx playwright test --project=visual --update-snapshots` en un commit aparte, titulado «Capturas regeneradas a propósito (G26)»;
(3) yo reviso todas contra 8.6 en claro y oscuro a 1280×820 y 1024×680 y marco lo que no cuadre. **No se actualiza ninguna captura
para esconder un cambio no deseado**: si una pantalla cambia más de lo que dice esta tabla, es un error a corregir.

## 10.4 Dependencias que confirma quien desarrolla

1. Que Tailwind 4 resuelva `bg-hover`, `border-borde-campo` y `border-borde-tarjeta` con las entradas nuevas de `@theme inline`.
2. El orden de carga: `tokens.css` define primitivas y semánticos; `base.css` no define colores.
3. Que `data-tema` siga en `<html>` (si algo lo mueve, 2.2 deja de valer).
4. Los ids de clase de costo (`cedear`, etc.) y su etiqueta plural en `TablaCompras`, para la función `motivoVisible`.
5. Que el filtro de `Tabla` y el `EstadoVacio` admitan `incrustada` sin romper `Tabla.test`.
6. El script no agrega dependencias: usa solo `math` y `argparse`.

---

# Apéndice A · Código de referencia de `generar_escalas.py`

Es el código con el que se midió todo. Ejecutarlo da exactamente las tablas de 1.3. Pegarlo en `scripts/generar_escalas.py`,
agregar `argparse` con `--css`, `--md` y `--verificar`, y escribir las primitivas en el CSS.

```python
"""Generador de escalas de 12 pasos en OKLCH (referencia para scripts/generar_escalas.py)."""
from __future__ import annotations
import math, json

# ---------- color ----------
def a_lineal(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def de_lineal(c):
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055

def oklch_a_lineal(L, C, h):
    a = C * math.cos(math.radians(h)); b = C * math.sin(math.radians(h))
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
            -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
            -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)

def en_gamut(rgb, e=1e-6): return all(-e <= x <= 1 + e for x in rgb)

def clamp_croma(L, C, h):
    """Mantiene L y h; baja C hasta entrar en sRGB (bisección, 24 iteraciones)."""
    if en_gamut(oklch_a_lineal(L, C, h)): return C
    lo, hi = 0.0, C
    for _ in range(24):
        mid = (lo + hi) / 2
        if en_gamut(oklch_a_lineal(L, mid, h)): lo = mid
        else: hi = mid
    return lo

def a_hex(L, C, h):
    C2 = clamp_croma(L, C, h)
    rgb = oklch_a_lineal(L, C2, h)
    v = [round(de_lineal(x) * 255) for x in rgb]
    return "#%02x%02x%02x" % tuple(v), C2

def hex_a_oklch(hx):
    h = hx.lstrip("#"); r, g, b = (a_lineal(int(h[i:i+2], 16) / 255) for i in (0, 2, 4))
    l = math.cbrt(0.4122214708*r + 0.5363325363*g + 0.0514459929*b)
    m = math.cbrt(0.2119034982*r + 0.6806995451*g + 0.1073969566*b)
    s = math.cbrt(0.0883024619*r + 0.2817188376*g + 0.6299787005*b)
    L = 0.2104542553*l + 0.7936177850*m - 0.0040720468*s
    A = 1.9779984951*l - 2.4285922050*m + 0.4505937099*s
    B = 0.0259040371*l + 0.7827717662*m - 0.8086757660*s
    return L, math.hypot(A, B), math.degrees(math.atan2(B, A)) % 360

def lum(hx):
    h = hx.lstrip("#"); r, g, b = (a_lineal(int(h[i:i+2], 16) / 255) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b

def contraste(a, b):
    l1, l2 = sorted((lum(a), lum(b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)

# ---------- definición de escalas ----------
PASO = 0.002  # resolución de la búsqueda de L

# Escaleras de L de los pasos 1 a 7 (los demás se resuelven)
GRIS_L = {
    "claro":  [0.995, 0.972, 0.950, 0.930, 0.908, 0.885, 0.820],
    "oscuro": [0.160, 0.232, 0.282, 0.318, 0.352, 0.400, 0.480],
}
# gris: croma absoluto por paso (tinte azul leve), hue 255
GRIS_C = {
    "claro":  [0.002, 0.004, 0.006, 0.008, 0.010, 0.012, 0.014, 0.015, 0.016, 0.016, 0.015, 0.012],
    "oscuro": [0.008, 0.010, 0.012, 0.014, 0.016, 0.018, 0.020, 0.020, 0.019, 0.017, 0.012, 0.005],
}
GRIS_H = 255.0

COL_L = {
    "claro":  [0.992, 0.978, 0.955, 0.930, 0.900, 0.865, 0.815, 0.745],
    "oscuro": [0.170, 0.200, 0.245, 0.285, 0.325, 0.375, 0.445, 0.530],
}
COL_F = {  # factores de croma sobre C9, pasos 1..12
    "claro":  [0.04, 0.10, 0.22, 0.35, 0.47, 0.58, 0.72, 0.88, 1.00, 1.00, 0.90, 0.32],
    "oscuro": [0.10, 0.16, 0.30, 0.42, 0.54, 0.66, 0.80, 0.94, 1.00, 1.00, 0.90, 0.22],
}
# objetivos de contraste (mínimo medido sobre hex)
OBJ = {
    "gris":  {"claro": dict(p8=3.15, p10=4.9, p11=7.8, p12=14.0),
              "oscuro": dict(p8=3.15, p10=4.9, p11=8.0, p12=12.5)},
    "color": {"claro": dict(p9=3.1, p11=5.2, p12=10.0),
              "oscuro": dict(p9=3.1, p11=6.0, p12=11.0)},
}

def _buscar(f_ok, inicio, fin):
    """Recorre L desde `inicio` hacia `fin` en pasos de PASO y devuelve el primer L donde f_ok es verdadero."""
    n = int(abs(fin - inicio) / PASO) + 1
    sgn = 1 if fin > inicio else -1
    for i in range(n + 1):
        L = inicio + sgn * i * PASO
        if f_ok(L): return round(L, 3)
    raise ValueError("sin solución")

def escala_gris(modo):
    L = list(GRIS_L[modo]) + [None] * 5
    C, h = GRIS_C[modo], GRIS_H
    hx = {}
    for i in range(7): hx[i + 1] = a_hex(L[i], C[i], h)[0]
    fondos = [hx[1], hx[2], hx[3]]
    claro = modo == "claro"
    def peor(c): return min(contraste(c, f) for f in fondos)
    def paso(i, objetivo, desde, hasta):
        return _buscar(lambda l: peor(a_hex(l, C[i-1], h)[0]) >= objetivo, desde, hasta)
    o = OBJ["gris"][modo]
    if claro:
        L[7] = paso(8, o["p8"], 0.80, 0.30); L[9] = paso(10, o["p10"], L[7], 0.10)
        L[10] = paso(11, o["p11"], L[9], 0.05); L[11] = paso(12, o["p12"], L[10], 0.0)
    else:
        L[7] = paso(8, o["p8"], 0.47, 0.95); L[9] = paso(10, o["p10"], L[7], 0.98)
        L[10] = paso(11, o["p11"], L[9], 0.99); L[11] = paso(12, o["p12"], L[10], 1.0)
    L[8] = round((L[7] + L[9]) / 2, 3)
    out = []
    for i in range(12):
        hexa, c2 = a_hex(L[i], C[i], h)
        out.append(dict(paso=i + 1, L=L[i], C=round(c2, 4), h=h, hex=hexa))
    return out

def escala_color(modo, h, c9, l9_semilla, gris, blanco_texto=None, ancla_hex=None):
    """Escala cromática. `ancla_hex` fija el paso 9 (series); `blanco_texto` exige contraste del blanco sobre 9 y 10."""
    claro = modo == "claro"
    g = {r["paso"]: r["hex"] for r in gris}
    fondos = [g[1], g[2], g[3]]
    o = OBJ["color"][modo]
    L = [None] * 12
    if ancla_hex:
        L9, c9, h = hex_a_oklch(ancla_hex)
        hex9 = ancla_hex
    else:
        L9 = l9_semilla
        ok = lambda l: min(contraste(a_hex(l, c9, h)[0], f) for f in fondos[:2]) >= o["p9"] and (blanco_texto is None or contraste("#ffffff", a_hex(l, c9, h)[0]) >= blanco_texto)
        # desde la semilla hacia el lado que mejora el contraste con el fondo
        if ok(L9): pass
        else: L9 = _buscar(ok, L9, 0.30 if claro else 0.95)
        hex9 = a_hex(L9, c9, h)[0]
    L[8] = L9
    L[9] = L9 + (-0.045 if claro else 0.040)
    if blanco_texto is not None and not claro:
        L[9] = _buscar(lambda l: contraste("#ffffff", a_hex(l, c9, h)[0]) >= 4.6, L[9], L9)
    f = COL_F[modo]
    for i in range(8):
        base = COL_L[modo][i]
        if i >= 5:  # pasos 6 a 8: nunca más cerca del 9 que 0,03 por paso (anclas muy claras u oscuras)
            base = min(0.97, max(base, L9 + 0.03 * (8 - i + 1))) if claro else min(base, L9 - 0.03 * (8 - i + 1))
        L[i] = base
    hexes = {}
    for i in range(10):
        if i == 8: hexes[9] = hex9; continue
        hexes[i + 1] = a_hex(L[i], c9 * f[i], h)[0]
    refs = fondos + [hexes[3], hexes[4]]
    def peor(c): return min(contraste(c, r) for r in refs)
    if claro:
        L[10] = _buscar(lambda l: peor(a_hex(l, c9 * f[10], h)[0]) >= o["p11"], L9 - 0.05, 0.05)
        L[11] = _buscar(lambda l: peor(a_hex(l, c9 * f[11], h)[0]) >= o["p12"], L[10], 0.0)
    else:
        L[10] = _buscar(lambda l: peor(a_hex(l, c9 * f[10], h)[0]) >= o["p11"], L9 + 0.05, 0.99)
        L[11] = _buscar(lambda l: peor(a_hex(l, c9 * f[11], h)[0]) >= o["p12"], L[10], 1.0)
    out = []
    for i in range(12):
        if i == 8:
            hexa = hex9; c2 = c9 if ancla_hex else clamp_croma(L9, c9, h)
        else:
            hexa, c2 = a_hex(L[i], c9 * f[i], h)
        out.append(dict(paso=i + 1, L=round(L[i], 3), C=round(c2, 4), h=round(h, 1), hex=hexa))
    return out

# ---------- escalas del sistema ----------
SEMANTICAS = {
    # nombre: (h, c9, semilla L9 claro, semilla L9 oscuro, exige blanco)
    "azul":   dict(h=262.0, c9=0.200, l9=dict(claro=0.520, oscuro=0.540), blanco=dict(claro=5.5, oscuro=4.9)),
    "verde":  dict(h=155.0, c9=0.150, l9=dict(claro=0.640, oscuro=0.700), blanco=None),
    "ambar":  dict(h=85.0,  c9=0.150, l9=dict(claro=0.720, oscuro=0.780), blanco=None),
    "rojo":   dict(h=27.0,  c9=0.210, l9=dict(claro=0.590, oscuro=0.670), blanco=None),
}
# series: anclas = valores actuales (R7), paso 9 de cada modo
SERIES = {
    "serie-1": dict(nombre="azul",     claro="#257de0", oscuro="#338ced"),
    "serie-2": dict(nombre="naranja",  claro="#f47230", oscuro="#e76624"),
    "serie-3": dict(nombre="turquesa", claro="#00b894", oscuro="#00a888"),
    "serie-4": dict(nombre="amarillo", claro="#f2a600", oscuro="#d28e05"),
    "serie-5": dict(nombre="rosa",     claro="#ee7fac", oscuro="#e24d8b"),
    "serie-6": dict(nombre="verde",    claro="#008a17", oscuro="#0aac23"),
    "serie-7": dict(nombre="violeta",  claro="#6a4ce2", oscuro="#9887ef"),
    "serie-8": dict(nombre="rojo",     claro="#ec4647", oscuro="#eb6263"),
}

def generar():
    res = {}
    for modo in ("claro", "oscuro"):
        gris = escala_gris(modo)
        res[("gris", modo)] = gris
        for n, p in SEMANTICAS.items():
            res[(n, modo)] = escala_color(modo, p["h"], p["c9"], p["l9"][modo], gris,
                                          blanco_texto=(p["blanco"][modo] if p["blanco"] else None))
        for n, p in SERIES.items():
            res[(n, modo)] = escala_color(modo, 0, 0, 0, gris, ancla_hex=p[modo])
    return res
```

