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


class Fact(Closed):
    campo: Literal["nombre","empresa","profesion","ciudad","telefono","correo","cargo","direccion","web"]
    valor: str = Field(min_length=1, max_length=500)
    cita: str = Field(min_length=1, max_length=500)
    corrige: bool = Field(strict=True)


class Summary(Closed):
    asunto: str
    pendientes: list[str]
    correcciones: list[str]
    citas: list[Citation] = Field(min_length=1)
    etiquetas: list[Tag]
    datos: list[Fact]


class Report(Closed):
    asunto: str
    pendientes: list[str]
    correcciones: list[str]
    citas: list[Citation]
    ultimo_cliente: Message
    ultima_respuesta: Message
    version: int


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
