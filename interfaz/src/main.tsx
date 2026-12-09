import "./estilos/tokens.css";
import "./estilos/base.css";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider } from "@tanstack/react-router";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { asegurarSesion } from "./api/sesion";
import { TrabajoEnCursoProvider } from "./funciones/trabajos";
import { enrutador } from "./rutas/enrutador";

const clienteConsultas = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

const tt = (
  window as unknown as {
    trustedTypes?: {
      defaultPolicy?: unknown;
      createPolicy: (name: string, rules: { createHTML: (s: string) => string }) => unknown;
    };
  }
).trustedTypes;
if (tt && !tt.defaultPolicy) {
  tt.createPolicy("default", {
    createHTML(valor: string) {
      if (
        valor.startsWith("[data-radix-select-viewport]{") &&
        !valor.includes("<") &&
        !valor.includes(">") &&
        !valor.includes("url(")
      ) {
        return valor;
      }
      throw new TypeError("Asignación HTML bloqueada por Trusted Types.");
    },
  });
}

async function iniciar() {
  try {
    await asegurarSesion();
  } catch {
    // Si falla el canje inicial, las consultas reflejan el estado de sesión en la UI
  }

  const raiz = document.getElementById("root");
  if (!raiz) return;

  createRoot(raiz).render(
    <StrictMode>
      <QueryClientProvider client={clienteConsultas}>
        <TrabajoEnCursoProvider>
          <RouterProvider router={enrutador} />
        </TrabajoEnCursoProvider>
      </QueryClientProvider>
    </StrictMode>,
  );
}

void iniciar();
