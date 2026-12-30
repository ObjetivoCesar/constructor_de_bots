"""Bibliotecario de Datos · extensión local S3, independiente de los contratos 0.1.0."""
from typing import Literal
from uuid import UUID
from datetime import datetime
from pydantic import Field, model_validator
from .memory_contracts import Closed


class Schedule(Closed):
    version: Literal["0.2.0"] = "0.2.0"
    turn: UUID
    index: int = Field(default=0, ge=0)
    zone: Literal["America/Bogota", "America/Guayaquil", "UTC"]
    local: datetime | None = None

    @model_validator(mode="after")
    def wall_time(self):
        if self.local and self.local.tzinfo:
            raise ValueError("Se requiere hora local sin desplazamiento")
        return self


class Create(Schedule):
    request: UUID
    due: datetime
    mode: Literal["personal", "humana"]
    subject: Literal["consulta", "demostración", "registro"]


class Change(Closed):
    request: UUID
    revision: int = Field(ge=1)
    action: Literal["cancelar", "reprogramar", "realizar", "iniciar"]
    reason: str = Field(min_length=10, max_length=240)
    local: datetime | None = None

    @model_validator(mode="after")
    def valid(self):
        if len("".join(self.reason.split())) < 10 or (self.local is not None) != (self.action == "reprogramar"):
            raise ValueError("Se requiere motivo y solo reprogramar admite fecha")
        if self.local and self.local.tzinfo:
            raise ValueError("Hora local sin desplazamiento")
        return self


class Witness(Closed):
    previous: datetime | Literal["programada", "en curso"]
    next: datetime | Literal["cancelada", "realizada", "en curso"]
    reason: str = Field(min_length=10)
    actor: Literal["cliente", "agenda"]
    revision: int


class Return(Closed):
    reference: UUID
    code: str = Field(default="", max_length=128)


class Redeem(Closed):
    ticket: UUID
