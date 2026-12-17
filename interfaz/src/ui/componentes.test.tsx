import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import {
  Alerta,
  Boton,
  CampoMonto,
  CeldaCalor,
  Chip,
  Dialogo,
  EncabezadoPagina,
  EnlaceExterno,
  EstadoVacio,
  PaletaComandos,
  Tabla,
  Tarjeta,
} from "./index";

describe("componentes base del sistema de diseño", () => {
  it("CampoMonto ajusta de a ±10.000 con Flecha Arriba/Abajo y formatea al salir", async () => {
    const user = userEvent.setup();
    function PruebaMonto() {
      const [val, setVal] = useState<number | null>(100_000);
      return <CampoMonto etiqueta="Aporte" valor={val} alCambiar={setVal} />;
    }

    render(<PruebaMonto />);
    const input = screen.getByLabelText("Aporte") as HTMLInputElement;
    expect(input.value).toBe("$ 100.000");

    await user.click(input);
    await user.keyboard("{ArrowUp}");
    expect(input.value).toBe("110000");

    await user.keyboard("{ArrowDown}");
    expect(input.value).toBe("100000");

    await user.tab();
    expect(input.value).toBe("$ 100.000");
  });

  it("EnlaceExterno solo renderiza enlaces https y bloquea javascript:", () => {
    const { rerender } = render(<EnlaceExterno href="https://www.bcra.gob.ar">BCRA</EnlaceExterno>);
    const link = screen.getByRole("link", { name: "BCRA" });
    expect(link.getAttribute("rel")).toBe("noopener noreferrer");
    expect(link.getAttribute("target")).toBe("_blank");

    rerender(<EnlaceExterno href="javascript:alert(1)">Riesgoso</EnlaceExterno>);
    expect(screen.queryByRole("link", { name: "Riesgoso" })).toBeNull();
    expect(screen.getByText("Riesgoso")).toBeTruthy();
  });

  it("Tabla ordena columnas y marca aria-sort", async () => {
    const user = userEvent.setup();
    const filas = [
      { id: "AL30", valor: 60 },
      { id: "GD35", valor: 80 },
    ];
    render(
      <Tabla
        filas={filas}
        claveFila={(f) => f.id}
        columnas={[
          {
            clave: "id",
            titulo: "Especie",
            ordenarPor: (f) => f.id,
            renderizar: (f) => f.id,
          },
          {
            clave: "valor",
            titulo: "Precio",
            alineacion: "derecha",
            ordenarPor: (f) => f.valor,
            renderizar: (f) => f.valor,
          },
        ]}
      />,
    );

    const botonOrden = screen.getByRole("button", { name: /Precio/ });
    await user.click(botonOrden);
    const th = botonOrden.closest("th");
    expect(th?.getAttribute("aria-sort")).toBe("descending");
  });

  it("PaletaComandos ejecuta un comando seleccionado y Dialogo cierra con botón", async () => {
    const user = userEvent.setup();
    const onEjecutar = vi.fn();
    const onCerrar = vi.fn();

    const { rerender } = render(
      <PaletaComandos
        abierta={true}
        alCambiarAbierta={() => undefined}
        comandos={[
          {
            id: "ir-bonos",
            etiqueta: "Bonos soberanos",
            grupo: "Mercados",
            alEjecutar: onEjecutar,
          },
        ]}
      />,
    );

    await user.click(screen.getByText("Bonos soberanos"));
    expect(onEjecutar).toHaveBeenCalledTimes(1);

    rerender(
      <Dialogo abierto={true} alCerrar={onCerrar} titulo="Confirmación">
        <p>Detalle</p>
      </Dialogo>,
    );
    await user.click(screen.getByRole("button", { name: "Cerrar" }));
    expect(onCerrar).toHaveBeenCalledTimes(1);
  });

  it("Tarjeta, Chip, Alerta, Boton, CeldaCalor y EstadoVacio renderizan textos claros", () => {
    render(
      <Tarjeta titulo="Resumen" subtitulo="Datos vigentes">
        <Chip tono="positivo" conIcono>
          Al día
        </Chip>
        <Alerta variante="info" titulo="Nota">
          Prueba visual
        </Alerta>
        <CeldaCalor valor={0.025} sinSoloColor />
        <Boton variante="primario">Continuar</Boton>
        <EstadoVacio titulo="Nada aún" descripcion="Cuando haya datos los vas a ver acá." />
      </Tarjeta>,
    );
    expect(screen.getByText("Resumen")).toBeTruthy();
    expect(screen.getByText("+2,5%")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Continuar" })).toBeTruthy();
  });

  it("EncabezadoPagina renderiza título H1, meta y única acción primaria", () => {
    render(
      <EncabezadoPagina
        titulo="Resumen actual"
        meta={<span>Corrida #8 · Datos al 16 dic 2026</span>}
        controles={<span>Perfil</span>}
        acciones={
          <>
            <Boton variante="secundario">Aprobar corrida</Boton>
            <Boton variante="primario">Generar informe</Boton>
          </>
        }
      />,
    );

    const h1 = screen.getByRole("heading", { level: 1, name: "Resumen actual" });
    expect(h1).toBeTruthy();
    expect(screen.getByText("Corrida #8 · Datos al 16 dic 2026")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Aprobar corrida" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Generar informe" })).toBeTruthy();
  });
});
