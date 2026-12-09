"""Contratos de informes, análisis con IA (7 secciones) y variante (`16` §2.4 y §2.5)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, Literal

from pydantic import Field

from inversor.aplicacion.modelos_ia import EstadoAnalisis, SeccionIA

from .comunes import (
    Cifra,
    DecimalTexto,
    Fraccion,
    Modelo,
    Momento,
    ProcedenciaAPI,
    ProveedorId,
    a_momento,
    proc_defecto,
)


class FilaCarteraAPI(Modelo):
    ticker: str
    clase: str
    peso: Fraccion
    estrategico: Fraccion
    motivo: str


class CompraAPI(Modelo):
    ticker: str
    cantidad: float | int | None = None
    precio: DecimalTexto | None = None
    monto: DecimalTexto
    nota: str = ""
    costo_estimado: dict[str, Any] | None = None


class RecomendacionAPI(Modelo):
    filas: list[FilaCarteraAPI]
    clases: list[dict[str, Any]]
    aporte: DecimalTexto
    compras: list[CompraAPI]
    sin_asignar: DecimalTexto
    cambios: list[str | dict[str, Any]]
    recortes: list[str]
    explicacion: list[str]
    riesgos: list[str]


class EnlacesInformeAPI(Modelo):
    html: str
    md: str


class AjusteAPI(Modelo):
    objetivo: str
    delta_pp_pedido: Fraccion
    delta_pp_aplicado: Fraccion
    motivo: str


class SeccionParrafosAPI(Modelo):
    parrafos: list[str]


class SeccionResumenAPI(Modelo):
    resumen: list[str]
    por_que: list[str]


class SeccionRegionAPI(Modelo):
    mes: str
    anio: str


class SeccionVigilarAPI(Modelo):
    que_vigilar: list[str]


class SeccionPropuestaAPI(Modelo):
    ajustes: list[AjusteAPI]
    razonamiento: list[str]
    riesgos: list[str]
    veredicto: Literal["aprobar", "observar"] | None = None
    objeciones: list[str]
    recortes: list[str]


ContenidoSeccion = SeccionParrafosAPI | SeccionResumenAPI | SeccionRegionAPI | SeccionVigilarAPI | SeccionPropuestaAPI


class SeccionAPI(Modelo):
    seccion: SeccionIA
    estado: Literal["pendiente", "generando", "lista", "fallida", "no_disponible"]
    intento: int
    contenido: ContenidoSeccion | None = None
    fuentes: dict[str, str] = Field(default_factory=dict)
    proveedor: ProveedorId | None = None
    modelo: str | None = None
    respaldo_de: str | None = None
    duracion_ms: int | None = None
    tokens_entrada: int | None = None
    tokens_salida: int | None = None
    costo_usd: DecimalTexto | None = None
    motivo: str | None = None
    quitadas: int = 0


class ResumenProyeccionAPI(Modelo):
    p10: Cifra[DecimalTexto]
    p50: Cifra[DecimalTexto]
    p90: Cifra[DecimalTexto]
    prob_meta: Cifra[float] | None = None


class VarianteAPI(Modelo):
    ajustes: list[AjusteAPI]
    filas: list[FilaCarteraAPI]
    compras: list[CompraAPI]
    recortes: list[str]
    proyeccion: ResumenProyeccionAPI | None = None


class AnalisisResumenAPI(Modelo):
    version: int
    estado: EstadoAnalisis
    secciones_listas: int
    secciones_total: Literal[7] = 7
    proveedor: ProveedorId | None = None
    creado: Momento
    terminado: Momento | None = None


class AnalisisAPI(AnalisisResumenAPI):
    modelo: str | None = None
    costo_usd: DecimalTexto | None = None
    reutilizado_de: int | None = None
    secciones: list[SeccionAPI]
    variante: VarianteAPI | None = None


class EleccionVariantePedido(Modelo):
    variante: Literal["reglas", "con_ajustes_ia"]
    analisis_version: int | None = None


class EleccionVarianteResp(Modelo):
    corrida_id: int
    variante: Literal["reglas", "con_ajustes_ia"]
    analisis_version: int | None = None
    momento: Momento


class InformeAPI(Modelo):
    version: str
    fecha: date
    generado: Momento
    estado: str
    corrida: int
    criticos: list[str]
    avisos: list[str]
    fuentes: list[dict[str, Any]]
    ccl: Cifra[DecimalTexto]
    perfil: dict[str, Any]
    tablero: dict[str, list[dict[str, Any]]]
    situacion: dict[str, Any]
    renta_variable: list[dict[str, Any]]
    acciones_ar: list[dict[str, Any]]
    bonos: list[dict[str, Any]]
    bonos_sin_analizar: list[dict[str, Any]]
    pesos: dict[str, Any]
    fondos: list[dict[str, Any]]
    backtests: dict[str, Any]
    series: dict[str, Any]
    recomendacion: RecomendacionAPI
    proyeccion: dict[str, Any] | None = None
    estres: list[dict[str, Any]] | None = None
    supuestos: dict[str, Any] | None = None
    planes: dict[str, Any] | None = None
    flujos: dict[str, Any] | list[dict[str, Any]]
    resumen: list[str]
    aprobada: Momento | None = None
    variante_elegida: Literal["reglas", "con_ajustes_ia"] = "reglas"
    analisis: AnalisisResumenAPI | None = None
    enlaces: EnlacesInformeAPI


class InformeResumenAPI(Modelo):
    id: int
    fecha: date
    estado: str
    aprobada: Momento | None = None
    variante_elegida: Literal["reglas", "con_ajustes_ia"] = "reglas"
    analisis: AnalisisResumenAPI | None = None


class ListaInformesAPI(Modelo):
    items: list[InformeResumenAPI]
    siguiente_antes_de: int | None = None


def convertir_fila_cartera(f: dict[str, Any]) -> FilaCarteraAPI:
    return FilaCarteraAPI(
        ticker=str(f["ticker"]),
        clase=str(f["clase"]),
        peso=round(float(f["peso"]) / 100.0, 6),
        estrategico=round(float(f.get("estrategico", 0.0)) / 100.0, 6),
        motivo=str(f.get("motivo") or ""),
    )


def convertir_compra(c: dict[str, Any]) -> CompraAPI:
    extra = {k: v for k, v in c.items() if k not in ("ticker", "cantidad", "precio", "monto", "nota")}
    precio = c.get("precio")
    return CompraAPI(
        ticker=str(c["ticker"]),
        cantidad=c.get("cantidad"),
        precio=Decimal(str(precio)) if precio is not None else None,
        monto=Decimal(str(c.get("monto") or 0)),
        nota=str(c.get("nota") or ""),
        costo_estimado=extra if extra else None,
    )


def analisis_a_resumen(reg: dict[str, Any] | None) -> AnalisisResumenAPI | None:
    if not reg:
        return None
    prov = reg.get("proveedor")
    prov_ok = prov if prov in ("gemini", "claude", "openai", "openrouter", "local") else None
    return AnalisisResumenAPI(
        version=int(reg["version"]),
        estado=EstadoAnalisis(reg["estado"]),
        secciones_listas=int(reg["secciones_listas"]),
        secciones_total=7,
        proveedor=prov_ok,  # type: ignore[arg-type]
        creado=a_momento(reg["creado"]),  # type: ignore[arg-type]
        terminado=a_momento(reg.get("terminado")),
    )


def analisis_a_api(reg: dict[str, Any], fecha_corrida: date) -> AnalisisAPI:
    resumen = analisis_a_resumen(reg)
    assert resumen is not None
    secciones: list[SeccionAPI] = []
    for s in reg["secciones"]:
        sec_enum = SeccionIA(s["seccion"])
        cont_raw = s.get("contenido")
        cont_obj: ContenidoSeccion | None = None
        if cont_raw is not None:
            if sec_enum in (SeccionIA.PLANES, SeccionIA.COSTOS):
                cont_obj = SeccionParrafosAPI(parrafos=list(cont_raw.get("parrafos", ())))
            elif sec_enum == SeccionIA.RESUMEN:
                cont_obj = SeccionResumenAPI(
                    resumen=list(cont_raw.get("resumen", ())),
                    por_que=list(cont_raw.get("por_que", ())),
                )
            elif sec_enum in (SeccionIA.ARGENTINA, SeccionIA.MUNDO):
                cont_obj = SeccionRegionAPI(mes=str(cont_raw.get("mes", "")), anio=str(cont_raw.get("anio", "")))
            elif sec_enum == SeccionIA.QUE_VIGILAR:
                cont_obj = SeccionVigilarAPI(que_vigilar=list(cont_raw.get("que_vigilar", ())))
            elif sec_enum == SeccionIA.PROPUESTA:
                ajustes = [
                    AjusteAPI(
                        objetivo=str(a["objetivo"]),
                        delta_pp_pedido=round(float(a["delta_pp_pedido"]) / 100.0, 6),
                        delta_pp_aplicado=round(float(a["delta_pp_aplicado"]) / 100.0, 6),
                        motivo=str(a.get("motivo") or ""),
                    )
                    for a in cont_raw.get("ajustes", ())
                ]
                cont_obj = SeccionPropuestaAPI(
                    ajustes=ajustes,
                    razonamiento=list(cont_raw.get("razonamiento", ())),
                    riesgos=list(cont_raw.get("riesgos", ())),
                    veredicto=cont_raw.get("veredicto"),
                    objeciones=list(cont_raw.get("objeciones", ())),
                    recortes=list(cont_raw.get("recortes", ())),
                )
        prov_s = s.get("proveedor")
        prov_ok = prov_s if prov_s in ("gemini", "claude", "openai", "openrouter", "local") else None
        secciones.append(
            SeccionAPI(
                seccion=sec_enum,
                estado=s["estado"],
                intento=int(s["intento"]),
                contenido=cont_obj,
                fuentes=dict(s.get("fuentes") or {}),
                proveedor=prov_ok,  # type: ignore[arg-type]
                modelo=s.get("modelo"),
                respaldo_de=s.get("respaldo_de"),
                duracion_ms=s.get("duracion_ms"),
                tokens_entrada=s.get("tokens_entrada"),
                tokens_salida=s.get("tokens_salida"),
                costo_usd=Decimal(str(s["costo_usd"])) if s.get("costo_usd") is not None else None,
                motivo=s.get("motivo"),
                quitadas=int(s.get("quitadas") or 0),
            )
        )

    var_api: VarianteAPI | None = None
    var_raw = reg.get("variante")
    if var_raw:
        proy_raw = var_raw.get("proyeccion")
        proy_api: ResumenProyeccionAPI | None = None
        if proy_raw:
            proc_p = proc_defecto("simulacion", "variante_ia", fecha_corrida, "calculado")
            proy_api = ResumenProyeccionAPI(
                p10=Cifra(valor=Decimal(str(proy_raw["p10"])), procedencia=proc_p),
                p50=Cifra(valor=Decimal(str(proy_raw["p50"])), procedencia=proc_p),
                p90=Cifra(valor=Decimal(str(proy_raw["p90"])), procedencia=proc_p),
                prob_meta=(
                    Cifra(valor=float(proy_raw["prob_meta"]), procedencia=proc_p)
                    if proy_raw.get("prob_meta") is not None
                    else None
                ),
            )
        var_api = VarianteAPI(
            ajustes=[
                AjusteAPI(
                    objetivo=str(a["objetivo"]),
                    delta_pp_pedido=round(float(a["delta_pp_pedido"]) / 100.0, 6),
                    delta_pp_aplicado=round(float(a["delta_pp_aplicado"]) / 100.0, 6),
                    motivo=str(a.get("motivo") or ""),
                )
                for a in var_raw.get("ajustes", ())
            ],
            filas=[convertir_fila_cartera(f) for f in var_raw.get("filas", ())],
            compras=[convertir_compra(c) for c in var_raw.get("compras", ())],
            recortes=list(var_raw.get("recortes", ())),
            proyeccion=proy_api,
        )

    return AnalisisAPI(
        **resumen.model_dump(),
        modelo=reg.get("modelo"),
        costo_usd=Decimal(str(reg["costo_usd"])) if reg.get("costo_usd") is not None else None,
        reutilizado_de=reg.get("reutilizado_de"),
        secciones=secciones,
        variante=var_api,
    )


def corrida_a_informe_api(
    datos: dict[str, Any],
    *,
    variante_elegida: Literal["reglas", "con_ajustes_ia"] = "reglas",
    analisis_resumen: AnalisisResumenAPI | None = None,
) -> InformeAPI:
    fecha = date.fromisoformat(str(datos["fecha"]))
    cid = int(datos["corrida"])
    rec = datos["recomendacion"]
    ccl_val = datos.get("ccl")
    ccl_cifra = Cifra(
        valor=Decimal(str(ccl_val)) if ccl_val is not None else None,
        procedencia=ProcedenciaAPI(
            fuente="dolar:ccl",
            referencia="Último dólar CCL guardado",
            fecha_dato=fecha,
            obtenido=None,
            metodo="directo",
        ),
    )
    clases_norm = [{**c, "peso": round(float(c["peso"]) / 100.0, 6)} for c in rec.get("clases", ())]
    recom_api = RecomendacionAPI(
        filas=[convertir_fila_cartera(f) for f in rec.get("filas", ())],
        clases=clases_norm,
        aporte=Decimal(str(rec.get("aporte") or 0)),
        compras=[convertir_compra(c) for c in rec.get("compras", ())],
        sin_asignar=Decimal(str(rec.get("sin_asignar") or 0)),
        cambios=list(rec.get("cambios", ())),
        recortes=list(rec.get("recortes", ())),
        explicacion=list(rec.get("explicacion", ())),
        riesgos=list(rec.get("riesgos", ())),
    )
    gen_raw = datos.get("generado") or f"{datos['fecha']}T00:00:00Z"
    generado_dt = a_momento(gen_raw)
    assert generado_dt is not None
    return InformeAPI(
        version=str(datos["version"]),
        fecha=fecha,
        generado=generado_dt,
        estado=str(datos["estado"]),
        corrida=cid,
        criticos=list(datos.get("criticos", ())),
        avisos=list(datos.get("avisos", ())),
        fuentes=list(datos.get("fuentes", ())),
        ccl=ccl_cifra,
        perfil=dict(datos.get("perfil") or {}),
        tablero=dict(datos.get("tablero") or {}),
        situacion=dict(datos.get("situacion") or {}),
        renta_variable=list(datos.get("renta_variable", ())),
        acciones_ar=list(datos.get("acciones_ar", ())),
        bonos=list(datos.get("bonos", ())),
        bonos_sin_analizar=list(datos.get("bonos_sin_analizar", ())),
        pesos=dict(datos.get("pesos") or {}),
        fondos=list(datos.get("fondos", ())),
        backtests=dict(datos.get("backtests") or {}),
        series=dict(datos.get("series") or {}),
        recomendacion=recom_api,
        proyeccion=datos.get("proyeccion"),
        estres=datos.get("estres"),
        supuestos=datos.get("supuestos"),
        planes=datos.get("planes"),
        flujos=datos.get("flujos") if datos.get("flujos") is not None else [],
        resumen=list(datos.get("resumen", ())),
        aprobada=a_momento(datos.get("aprobada")),
        variante_elegida=variante_elegida,
        analisis=analisis_resumen,
        enlaces=EnlacesInformeAPI(
            html=f"/api/v1/informes/{cid}/archivo.html",
            md=f"/api/v1/informes/{cid}/archivo.md",
        ),
    )
