import type { components } from "../../../api/esquema";

export type RespuestaTarifarios = components["schemas"]["RespuestaTarifariosAPI"];
export type TarifarioBroker = components["schemas"]["TarifarioBrokerAPI"];
export type ResultadoLecturaTarifa = components["schemas"]["ResultadoLecturaTarifaAPI"];
export type RespuestaActualizarTarifarios =
  components["schemas"]["RespuestaActualizarTarifariosAPI"];
export type EstadoTarifario = TarifarioBroker["estado"];
