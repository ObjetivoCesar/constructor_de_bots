"""Contratos cerrados del recorrido local 0.2.0, complementarios a las escrituras 0.1.0."""
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator


class Closed(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Send(Closed):
    request_id: UUID
    text: str = Field(min_length=1, max_length=20000)


class Display(Closed):
    message_id: UUID
    text: str = Field(min_length=1, max_length=20000)


class Message(Closed):
    id: UUID
    role: Literal["user", "assistant"]
    raw_text: str = Field(min_length=1, max_length=20000)
    created_at: datetime
    shown_at: datetime | None
    turn_id: UUID
    ordinal: int


class Citation(Closed):
    mensaje: UUID
    texto: str = Field(min_length=1)


class Tag(Closed):
    nombre: str = Field(min_length=1, max_length=100)
    cita: str = Field(min_length=1, max_length=500)


FIELD_KEY = Literal[
    "nombre","empresa","profesion","ciudad","telefono","correo","cargo","direccion","web",
    "bio","productos_servicios","etiquetas","google_business",
    "instagram","facebook","linkedin","tiktok","youtube","x","menu_digital",
]
FINALIDAD_KEY = Literal["tarjeta"]


def _reject_blank(value: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} vacío o solo espacios")
    return value


class Fact(Closed):
    campo: FIELD_KEY
    valor: str = Field(min_length=1, max_length=500)
    cita: str = Field(min_length=1, max_length=500)
    corrige: bool = Field(strict=True)
    titular: Literal["titular", "tercero", "por_aclarar"] = "titular"
    tipo: Literal["alta", "rectificacion", "alternativa", "duda"] | None = None
    finalidad: FINALIDAD_KEY = "tarjeta"
    evidencia_cambio: str = Field(default="", max_length=500)

    @field_validator("valor", "cita")
    @classmethod
    def non_blank_fact(cls, v: str, info):
        return _reject_blank(v, info.field_name)

    @field_validator("finalidad", mode="before")
    @classmethod
    def normalize_finalidad(cls, v):
        if v is None:
            return "tarjeta"
        if isinstance(v, str):
            norm = v.strip().casefold()
            if not norm:
                return "tarjeta"
            return norm
        return v

    @field_validator("titular", mode="before")
    @classmethod
    def normalize_titular(cls, v):
        if v is None or (isinstance(v, str) and not v.strip()):
            return "titular"
        return v.strip().casefold() if isinstance(v, str) else v

    @field_validator("tipo", mode="before")
    @classmethod
    def normalize_tipo(cls, v):
        if v is None or (isinstance(v, str) and not v.strip()):
            return None
        if isinstance(v, str) and v.strip().casefold() == "null":
            return None
        return v.strip().casefold() if isinstance(v, str) else v


class DoubtCandidate(Closed):
    valor: str = Field(min_length=1, max_length=500)
    mensaje_id: UUID
    cita: str = Field(min_length=1, max_length=500)
    titular: Literal["titular", "por_aclarar"] = "titular"

    @field_validator("valor", "cita")
    @classmethod
    def non_blank_cand(cls, v: str, info):
        return _reject_blank(v, info.field_name)


class DoubtQuestion(Closed):
    id: str = Field(min_length=1, max_length=120)
    origen: Literal["respuesta", "tardia"]
    texto: str = Field(min_length=1, max_length=4000)
    opciones: list[str] = Field(default_factory=list)
    message_id: UUID | None = None
    turn_id: UUID
    shown_at: datetime | None = None
    reformulaciones: int = Field(default=0, ge=0, le=1)

    @field_validator("id", "texto")
    @classmethod
    def non_blank_q(cls, v: str, info):
        return _reject_blank(v, info.field_name)


class DoubtResolution(Closed):
    valor: str = Field(min_length=1, max_length=500)
    origen: Literal["posicion", "texto_explicito", "rectificacion"]
    posicion: int | None = Field(default=None, ge=1, strict=True)
    mencion_original: list[DoubtCandidate] = Field(default_factory=list)
    pregunta_mostrada: DoubtQuestion | None = None
    seleccion_turn_id: UUID
    seleccion_message_id: UUID
    seleccion_cita: str = Field(min_length=1, max_length=500)

    @field_validator("valor", "seleccion_cita")
    @classmethod
    def non_blank_res(cls, v: str, info):
        return _reject_blank(v, info.field_name)

    @model_validator(mode="after")
    def coherent(self):
        if self.origen == "posicion":
            if self.posicion is None or self.pregunta_mostrada is None:
                raise ValueError("Resolución por posición requiere posicion y pregunta_mostrada")
        return self


class FieldDoubt(Closed):
    id: str = Field(min_length=1, max_length=120)
    campo: FIELD_KEY
    finalidad: FINALIDAD_KEY = "tarjeta"
    titular: Literal["titular", "por_aclarar"] = "titular"
    estado: Literal["pendiente", "resuelta", "descartada"] = "pendiente"
    motivo: Literal["multiples_candidatos", "conflicto_con_ficha", "titular_ambiguo", "sin_confirmacion_clara"]
    valor_previo: str | None = None
    version_previa_id: UUID | None = None
    candidatos: list[DoubtCandidate] = Field(default_factory=list)
    pregunta: DoubtQuestion | None = None
    pregunta_opciones: DoubtQuestion | None = None
    resolucion: DoubtResolution | None = None
    creada_en_turn_id: UUID
    actualizada_en_turn_id: UUID

    @model_validator(mode="after")
    def coherent(self):
        if self.estado == "resuelta" and self.resolucion is None:
            raise ValueError("Duda resuelta requiere resolucion")
        if self.estado == "pendiente" and self.resolucion is not None:
            raise ValueError("Duda pendiente no puede tener resolucion")
        return self


class ResolvedCandidateInput(Closed):
    campo: FIELD_KEY
    duda_id: str | None = Field(default=None, max_length=120)
    accion: Literal["elegir_opcion", "escribir_valor", "ambiguo", "aplazar"]
    posicion: int | None = Field(default=None, ge=1, strict=True)
    valor: str | None = Field(default=None, max_length=500)
    cita: str = Field(min_length=1, max_length=500)

    @field_validator("duda_id", mode="before")
    @classmethod
    def normalize_duda_id(cls, v):
        if v is None:
            return None
        if isinstance(v, str):
            stripped = v.strip()
            if not stripped or stripped.casefold() == "null":
                return None
            return stripped
        return v

    @field_validator("valor", mode="before")
    @classmethod
    def normalize_valor(cls, v):
        if v is None:
            return None
        if isinstance(v, str):
            stripped = v.strip()
            if not stripped or stripped.casefold() == "null":
                return None
            return stripped
        return v

    @field_validator("cita")
    @classmethod
    def non_blank_cita(cls, v: str):
        return _reject_blank(v, "cita")

    @model_validator(mode="after")
    def coherent(self):
        if self.accion == "elegir_opcion" and self.posicion is None:
            raise ValueError("elegir_opcion requiere posicion entera >= 1")
        if self.accion == "escribir_valor" and not self.valor:
            raise ValueError("escribir_valor requiere valor no vacío")
        return self


class ClarificationDisplay(Closed):
    aclaracion_id: str = Field(min_length=1, max_length=120)
    text: str = Field(min_length=1, max_length=4000)

    @field_validator("aclaracion_id", "text")
    @classmethod
    def non_blank_clarif(cls, v: str, info):
        return _reject_blank(v, info.field_name)


class Summary(Closed):
    asunto: str
    pendientes: list[str]
    correcciones: list[str]
    citas: list[Citation] = Field(min_length=1)
    etiquetas: list[Tag]
    datos: list[Fact]
    resoluciones: list[ResolvedCandidateInput] = Field(default_factory=list)


class Report(Closed):
    asunto: str
    pendientes: list[str]
    correcciones: list[str]
    citas: list[Citation]
    ultimo_cliente: Message
    ultima_respuesta: Message
    version: int
    dudas: list[FieldDoubt] = Field(default_factory=list)
    incidentes: list[dict] = Field(default_factory=list)


class Context(Closed):
    status: Literal["OK","EMPTY"]
    report: Report | None
    ficha: dict[str, dict]
    etiquetas: list[dict]

    @model_validator(mode="after")
    def consistent(self):
        if (self.status == "EMPTY") != (self.report is None):
            raise ValueError("Lectura inconsistente")
        return self


class FollowUp(Closed):
    intencion: Literal["ofrecer", "solicitar", "aceptar", "rechazar", "aclarar",
                       "retomar", "reprogramar", "cancelar"]
    modalidad: Literal["personal", "humana", "por aclarar", "no aplica"]
    plazo: str = Field(default="", max_length=120)
    faltantes: list[Literal["asunto", "modalidad", "día", "hora", "antecedente",
                            "confirmación", "plazo"]] = Field(default_factory=list)


class Need(Closed):
    destino: Literal["comercial","directo","aclarar","soporte","administracion","seguimiento","oportunidad","humano"]
    tarea: str = Field(min_length=1)
    cita: str = Field(min_length=1)
    antecedente: str
    referencia: Literal["ultimo_cliente", "ultima_respuesta"] | None = None
    paso: str = Field(min_length=1)
    estado: str = Field(min_length=1)
    seguimiento: FollowUp | None = None


class SalesSignal(Closed):
    tipo: Literal["uso","precio","preparacion","decision"]
    cita: str = Field(min_length=1)

    @field_validator("tipo", mode="before")
    @classmethod
    def normalize_type(cls, value):
        if isinstance(value, str):
            return {"preparación": "preparacion", "decisión": "decision"}.get(value, value)
        return value


class Decision(Closed):
    necesidades: list[Need] = Field(min_length=1)
    senales: list[SalesSignal] = Field(default_factory=list, validation_alias=AliasChoices("senales","señales"))
    accion: Literal["avanzar","esperar","ninguna"] = "ninguna"


class Selection(Closed):
    faq: list[str]
    vacios: list[str]


class Evidence(Closed):
    disponible: dict
    recibido: dict
    producido: dict
    guardado: dict
    recuperado: dict
    version: Literal["0.2.0"] = "0.2.0"
