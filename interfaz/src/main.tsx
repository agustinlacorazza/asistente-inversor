import "./estilos/tokens.css";
import "./estilos/base.css";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider } from "@tanstack/react-router";
import { Component, StrictMode, type ErrorInfo, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { z } from "zod";
import { asegurarSesion } from "./api/sesion";

z.config({ jitless: true });
import { reportarErrorCliente } from "./api/registroCliente";
import { MonedaVistaProvider } from "./funciones/moneda";
import { sincronizarPreferenciasDelServidor } from "./funciones/preferencias";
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

class LimiteErrores extends Component<{ children: ReactNode }, { error: Error | null }> {
  state: { error: Error | null } = { error: null };

  static getDerivedStateFromError(error: Error): { error: Error } {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("Error inesperado en la interfaz:", error, info.componentStack);
    reportarErrorCliente(
      "react",
      error.message || "Error inesperado en pantalla",
      info.componentStack ?? error.stack,
    );
  }

  render() {
    if (this.state.error) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-plano p-6 text-texto">
          <div className="max-w-md rounded-[var(--radio-lg)] border border-borde-tarjeta bg-superficie p-6">
            <h1 className="m-0 text-titulo font-semibold text-texto">
              Algo salió mal en esta pantalla
            </h1>
            <p className="mt-2 text-sm text-texto-2">{this.state.error.message}</p>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="mt-4 inline-flex h-9 cursor-pointer items-center rounded-[var(--radio-md)] bg-primario-fondo px-4 text-sm font-medium text-primario-texto"
            >
              Recargar pantalla
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

async function iniciar() {
  window.addEventListener("error", (ev) => {
    const msg = ev.message || (ev.error instanceof Error ? ev.error.message : "Error de script");
    const det =
      ev.error instanceof Error ? ev.error.stack : `${ev.filename ?? ""}:${ev.lineno ?? ""}`;
    reportarErrorCliente("window.error", msg, det);
  });
  window.addEventListener("unhandledrejection", (ev) => {
    const razon = ev.reason;
    const msg =
      razon instanceof Error ? razon.message : String(razon ?? "Promesa rechazada sin capturar");
    const det = razon instanceof Error ? razon.stack : undefined;
    reportarErrorCliente("promesa", msg, det);
  });

  try {
    await asegurarSesion();
  } catch {
    // Si falla el canje inicial, las consultas reflejan el estado de sesión en la UI
  }

  // G26 D4: si el navegador no recuerda tema ni densidad, se toman las del servidor antes del primer render
  await sincronizarPreferenciasDelServidor();

  const raiz = document.getElementById("root");
  if (!raiz) return;

  createRootFromDom(raiz);
}

function createRootFromDom(raiz: HTMLElement) {
  createRoot(raiz).render(
    <StrictMode>
      <LimiteErrores>
        <QueryClientProvider client={clienteConsultas}>
          <MonedaVistaProvider>
            <TrabajoEnCursoProvider>
              <RouterProvider router={enrutador} />
            </TrabajoEnCursoProvider>
          </MonedaVistaProvider>
        </QueryClientProvider>
      </LimiteErrores>
    </StrictMode>,
  );
}

void iniciar();
