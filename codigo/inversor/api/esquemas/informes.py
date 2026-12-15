"""Contratos de informes, análisis con IA (7 secciones) y variante (`16` §2.4 y §2.5)."""

from __future__ import annotations

import math
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Literal

from pydantic import Field

from inversor.aplicacion.modelos_ia import EstadoAnalisis, SeccionIA
from inversor.nucleo.fechas import ahora_utc, hoy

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
    contradice_tesis: bool = False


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


class SeccionVisionAPI(Modelo):
    tesis: dict[str, Any]
    revision: dict[str, Any] | None = None


ContenidoSeccion = (
    SeccionParrafosAPI
    | SeccionResumenAPI
    | SeccionRegionAPI
    | SeccionVigilarAPI
    | SeccionPropuestaAPI
    | SeccionVisionAPI
)


class SeccionAPI(Modelo):
    seccion: SeccionIA
    estado: Literal["pendiente", "generando", "lista", "fallida", "no_disponible", "parcial"]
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
    secciones_total: Literal[8] = 8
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


def _sanear_json(valor: Any) -> Any:
    """Normaliza floats no finitos (NaN/Inf) a None para serialización JSON segura."""
    if isinstance(valor, float):
        return valor if math.isfinite(valor) else None
    if isinstance(valor, Decimal):
        return valor if valor.is_finite() else None
    if isinstance(valor, dict):
        return {str(k): _sanear_json(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_sanear_json(v) for v in valor]
    return valor


def _a_decimal_o_none(valor: Any) -> Decimal | None:
    if valor is None or valor == "":
        return None
    if isinstance(valor, bool):
        return None
    if isinstance(valor, float) and not math.isfinite(valor):
        return None
    try:
        dec = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return dec if dec.is_finite() else None


def _a_numero_o_cero(valor: Any) -> float:
    if valor is None or isinstance(valor, bool):
        return 0.0
    try:
        num = float(valor)
    except (ValueError, TypeError):
        return 0.0
    return num if math.isfinite(num) else 0.0


def _a_fecha(valor: Any) -> date:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = str(valor or "").strip()
    if texto:
        try:
            return date.fromisoformat(texto[:10])
        except ValueError:
            pass
        for fmt in ("%d/%m/%Y", "%d/%m/%y"):
            try:
                return datetime.strptime(texto, fmt).date()
            except ValueError:
                continue
    return hoy()


a_fecha_segura = _a_fecha


def _lista_str(valor: Any) -> list[str]:
    if not isinstance(valor, (list, tuple)):
        return []
    return [str(x) for x in valor if x is not None]


def _lista_dicts(valor: Any) -> list[dict[str, Any]]:
    if not isinstance(valor, (list, tuple)):
        return []
    return [_sanear_json(x) for x in valor if isinstance(x, dict)]


def _dict_saneado(valor: Any) -> dict[str, Any]:
    if not isinstance(valor, dict):
        return {}
    return _sanear_json(valor)


def _tablero_saneado(valor: Any) -> dict[str, list[dict[str, Any]]]:
    if not isinstance(valor, dict):
        return {}
    salida: dict[str, list[dict[str, Any]]] = {}
    for k, v in valor.items():
        salida[str(k)] = _lista_dicts(v)
    return salida


def convertir_fila_cartera(f: dict[str, Any]) -> FilaCarteraAPI:
    return FilaCarteraAPI(
        ticker=str(f.get("ticker") or ""),
        clase=str(f.get("clase") or ""),
        peso=round(_a_numero_o_cero(f.get("peso")) / 100.0, 6),
        estrategico=round(_a_numero_o_cero(f.get("estrategico", 0.0)) / 100.0, 6),
        motivo=str(f.get("motivo") or ""),
    )


def convertir_compra(c: dict[str, Any]) -> CompraAPI:
    extra = _sanear_json({k: v for k, v in c.items() if k not in ("ticker", "cantidad", "precio", "monto", "nota")})
    cant_raw = c.get("cantidad")
    cant = (
        cant_raw
        if isinstance(cant_raw, (int, float)) and not isinstance(cant_raw, bool) and math.isfinite(float(cant_raw))
        else None
    )
    monto = _a_decimal_o_none(c.get("monto") or 0)
    return CompraAPI(
        ticker=str(c.get("ticker") or ""),
        cantidad=cant,
        precio=_a_decimal_o_none(c.get("precio")),
        monto=monto if monto is not None else Decimal("0"),
        nota=str(c.get("nota") or ""),
        costo_estimado=extra if extra else None,
    )


def analisis_a_resumen(reg: dict[str, Any] | None) -> AnalisisResumenAPI | None:
    if not reg or not isinstance(reg, dict):
        return None
    prov = reg.get("proveedor")
    prov_ok = prov if prov in ("gemini", "claude", "openai", "openrouter", "local") else None
    creado = a_momento(reg.get("creado")) or ahora_utc()
    try:
        estado = EstadoAnalisis(reg["estado"])
    except (KeyError, ValueError):
        estado = EstadoAnalisis.FALLO
    return AnalisisResumenAPI(
        version=int(reg.get("version") or 1),
        estado=estado,
        secciones_listas=int(reg.get("secciones_listas") or 0),
        secciones_total=8,
        proveedor=prov_ok,  # type: ignore[arg-type]
        creado=creado,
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
                        contradice_tesis=bool(a.get("contradice_tesis", False)),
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
            elif sec_enum == SeccionIA.VISION:
                tesis_raw = cont_raw.get("tesis")
                if isinstance(tesis_raw, dict):
                    rev_raw = cont_raw.get("revision")
                    cont_obj = SeccionVisionAPI(
                        tesis=_sanear_json(tesis_raw),
                        revision=_sanear_json(rev_raw) if isinstance(rev_raw, dict) else None,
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
                    contradice_tesis=bool(a.get("contradice_tesis", False)),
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
    fecha = _a_fecha(datos.get("fecha"))
    try:
        cid = int(datos.get("corrida") or 0)
    except (ValueError, TypeError):
        cid = 0
    rec = datos.get("recomendacion") if isinstance(datos.get("recomendacion"), dict) else {}
    ccl_cifra = Cifra(
        valor=_a_decimal_o_none(datos.get("ccl")),
        procedencia=ProcedenciaAPI(
            fuente="dolar:ccl",
            referencia="Último dólar CCL guardado",
            fecha_dato=fecha,
            obtenido=None,
            metodo="directo",
        ),
    )
    clases_norm = [
        {
            **_sanear_json(c),
            "peso": round(_a_numero_o_cero(c.get("peso")) / 100.0, 6),
        }
        for c in _lista_dicts(rec.get("clases"))
    ]
    aporte_dec = _a_decimal_o_none(rec.get("aporte") or 0)
    sin_asignar_dec = _a_decimal_o_none(rec.get("sin_asignar") or 0)
    cambios_raw = rec.get("cambios") if isinstance(rec.get("cambios"), (list, tuple)) else ()
    cambios = [_sanear_json(c) if isinstance(c, dict) else str(c) for c in cambios_raw if c is not None]
    recom_api = RecomendacionAPI(
        filas=[convertir_fila_cartera(f) for f in _lista_dicts(rec.get("filas"))],
        clases=clases_norm,
        aporte=aporte_dec if aporte_dec is not None else Decimal("0"),
        compras=[convertir_compra(c) for c in _lista_dicts(rec.get("compras"))],
        sin_asignar=sin_asignar_dec if sin_asignar_dec is not None else Decimal("0"),
        cambios=cambios,
        recortes=_lista_str(rec.get("recortes")),
        explicacion=_lista_str(rec.get("explicacion")),
        riesgos=_lista_str(rec.get("riesgos")),
    )
    generado_dt = a_momento(datos.get("generado")) or datetime(fecha.year, fecha.month, fecha.day, tzinfo=timezone.utc)
    estres_raw = datos.get("estres")
    flujos_raw = datos.get("flujos")
    flujos: dict[str, Any] | list[dict[str, Any]]
    if isinstance(flujos_raw, dict):
        flujos = _sanear_json(flujos_raw)
    else:
        flujos = _lista_dicts(flujos_raw)
    return InformeAPI(
        version=str(datos.get("version") or "3"),
        fecha=fecha,
        generado=generado_dt,
        estado=str(datos.get("estado") or "PARCIAL"),
        corrida=cid,
        criticos=_lista_str(datos.get("criticos")),
        avisos=_lista_str(datos.get("avisos")),
        fuentes=_lista_dicts(datos.get("fuentes")),
        ccl=ccl_cifra,
        perfil=_dict_saneado(datos.get("perfil")),
        tablero=_tablero_saneado(datos.get("tablero")),
        situacion=_dict_saneado(datos.get("situacion")),
        renta_variable=_lista_dicts(datos.get("renta_variable")),
        acciones_ar=_lista_dicts(datos.get("acciones_ar")),
        bonos=_lista_dicts(datos.get("bonos")),
        bonos_sin_analizar=_lista_dicts(datos.get("bonos_sin_analizar")),
        pesos=_dict_saneado(datos.get("pesos")),
        fondos=_lista_dicts(datos.get("fondos")),
        backtests=_dict_saneado(datos.get("backtests")),
        series=_dict_saneado(datos.get("series")),
        recomendacion=recom_api,
        proyeccion=_dict_saneado(datos.get("proyeccion")) if isinstance(datos.get("proyeccion"), dict) else None,
        estres=_lista_dicts(estres_raw) if estres_raw is not None else None,
        supuestos=_dict_saneado(datos.get("supuestos")) if isinstance(datos.get("supuestos"), dict) else None,
        planes=_dict_saneado(datos.get("planes")) if isinstance(datos.get("planes"), dict) else None,
        flujos=flujos,
        resumen=_lista_str(datos.get("resumen")),
        aprobada=a_momento(datos.get("aprobada")),
        variante_elegida=variante_elegida,
        analisis=analisis_resumen,
        enlaces=EnlacesInformeAPI(
            html=f"/api/v1/informes/{cid}/archivo.html",
            md=f"/api/v1/informes/{cid}/archivo.md",
        ),
    )
