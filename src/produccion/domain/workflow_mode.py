"""Modo de gobierno fijado al crear el proyecto."""

from enum import StrEnum


class WorkflowMode(StrEnum):
    SUPERVISED = "supervisado"
    COMMERCIAL = "comercial_automatico"
