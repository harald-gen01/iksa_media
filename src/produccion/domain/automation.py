"""Estado operativo separado de las etapas y aprobaciones editoriales."""

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AutomationBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str
    agent_id: str | None = None
    work_key: str | None = None
    attempt_id: str | None = None
    safe_message: str
    diagnostic: str | None = None
    recoverable: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AutomationState(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["idle", "running", "blocked", "complete"] = "idle"
    execution: Literal["simulada", "real"]
    action: str | None = None
    reason: str | None = None
    block: AutomationBlock | None = None

    @model_validator(mode="after")
    def consistent_block(self):
        if (self.status == "blocked") != (self.block is not None):
            raise ValueError("El estado bloqueado requiere un diagnóstico operativo.")
        return self


class AutomationFailure(ValueError):
    def __init__(
        self, code, message, *, agent_id=None, work_key=None, attempt_id=None, diagnostic=None
    ):
        self.block = AutomationBlock(
            code=code,
            safe_message=message,
            agent_id=agent_id,
            work_key=work_key,
            attempt_id=attempt_id,
            diagnostic=diagnostic,
        )
        super().__init__(message)
