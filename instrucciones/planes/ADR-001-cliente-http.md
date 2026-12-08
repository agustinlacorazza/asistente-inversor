# ADR-001 · Cliente HTTP único (`httpx2`) y transporte simulado para pruebas

**Fecha:** 08/12/2026
**Estado:** Aceptada (Etapa E0, `16_auditoria_y_contratos.md` D-02)

## Contexto
El protocolo inicial (`03_backend.md` §2) listaba `httpx` para pedidos externos y `respx` para pruebas de contrato. Al auditar el entorno actual y los SDKs oficiales de IA en PyPI el 08/12/2026 se verificó:

| Paquete | Versión en PyPI (08/12/2026) | Dependencia HTTP declarada |
|---|---|---|
| `anthropic` | `2.18.0` | `httpx2<3,>=2.0.0` |
| `openai` | `3.66.0` | `httpx2<3,>=2.12.0` |
| `google-genai` | `3.8.0` | `httpx2<3.0.0,>=2.0.0` (y `httpx` solo extra opcional) |
| `fastapi` | `0.165.2` | soporta `httpx2>=2.0.0` |
| `httpx2` | `2.18.1` | incluye `httpx2.MockTransport` nativo |
| `respx` | `0.23.1` | exige `httpx>=0.25.0` (no soporta `httpx2`) |

Usar `httpx` junto a `httpx2` duplicaría clientes HTTP en el ejecutable final y rompería la regla `16` D-02 ("un solo cliente HTTP").

## Decisión
1. El único cliente HTTP del proyecto es **`httpx2`** (`>=2.12,<3`), siempre con verificación TLS activa (`verify=True`).
2. Las pruebas de contrato y transporte simulado usan **`httpx2.MockTransport`** (incluido en `httpx2`).
3. Se retira **`respx`** de la lista cerrada de dependencias de desarrollo (`03_backend.md` §2).

## Consecuencias
- Un solo cliente HTTP compartido entre los adaptadores propios (fuentes, prueba de claves, pasarela) y los tres SDK oficiales de IA (`anthropic`, `openai`, `google-genai`).
- Cero dependencias de mocking externas para HTTP; `MockTransport` es parte del propio paquete `httpx2`.
- Esta decisión aplica a partir de E0 y se consume directamente en E4 (adaptadores HTTP de fuentes) y E8a (pasarela de IA).
