from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Literal

from produccion.agents import contracts as c
from produccion.domain.audio import AudioBatch, AudioManifest
from produccion.domain.claims import ClaimAudit, ClaimAuditInput
from produccion.domain.cuts import CutManifest, CutterInput
from produccion.domain.delivery import DeliveryManifest, ProductionValidation
from produccion.domain.hito7 import (
    HostOutput,
    MetadataInput,
    MetadataOutput,
    MusicOutput,
    PackagingInput,
    PackagingOutput,
    ProductionInput,
)
from produccion.domain.models import Record
from produccion.domain.music_generation import MusicReceipt, MusicTrackInput
from produccion.domain.production_review import ProductionReview, ProductionReviewInput
from produccion.domain.video_assembly import AssemblyManifest
from produccion.domain.visual import VisualInput, VisualPlan
from produccion.domain.visual_assets import VisualAssets, VisualAssetsInput


@dataclass(frozen=True)
class AgentSpec:
    agent_id: str
    instructions_path: str
    input_type: type[Record]
    output_type: type[Record]
    milestone: int
    contract_version: int = 1
    execution: Literal["model", "local"] = "model"


def catalog() -> list[AgentSpec]:
    result = [
        AgentSpec(
            "orchestrator_general",
            "agentes/orchestrator_general.md",
            c.WorkInput,
            c.CoordinationOutput,
            4,
            execution="local",
        )
    ]
    departments = {
        "investigacion": [
            ("coordinador_investigacion", c.WorkInput, c.CoordinationOutput, 4),
            ("idea_producer", c.IdeaInput, c.IdeaOutput, 3),
            ("research_producer", c.ResearchInput, c.ResearchOutput, 4),
        ],
        "editorial": [
            ("coordinador_editorial", c.WorkInput, c.CoordinationOutput, 4),
            ("writer", c.WriterInput, c.ScriptOutput, 4),
            ("validator", c.ValidatorInput, c.ValidationOutput, 4),
            ("claim_auditor", ClaimAuditInput, ClaimAudit, 9),
        ],
        "audio": [
            ("coordinador_audio", c.WorkInput, c.CoordinationOutput, 5),
            ("script_cutter", CutterInput, CutManifest, 5),
            ("audio_producer", AudioBatch, AudioManifest, 5),
        ],
        "visual": [
            ("coordinador_visual", c.WorkInput, c.CoordinationOutput, 6),
            ("visual_producer", VisualInput, VisualPlan, 11),
            ("visual_asset_producer", VisualAssetsInput, VisualAssets, 8),
        ],
        "contenido_humano": [("host_segments_writer", ProductionInput, HostOutput, 7)],
        "musical": [
            ("coordinador_musical", c.WorkInput, c.CoordinationOutput, 13),
            ("music_producer", ProductionInput, MusicOutput, 7),
            ("music_track_producer", MusicTrackInput, MusicReceipt, 13),
        ],
        "postproduccion": [
            ("coordinador_postproduccion", c.WorkInput, c.CoordinationOutput, 13),
            ("video_assembler", c.WorkInput, AssemblyManifest, 13),
        ],
        "youtube": [
            ("packaging_producer", PackagingInput, PackagingOutput, 7),
            ("metadata_producer", MetadataInput, MetadataOutput, 7),
        ],
        "control_entrega": [
            ("production_reviewer", ProductionReviewInput, ProductionReview, 12),
            ("production_validator", c.WorkInput, ProductionValidation, 8),
            ("production_packager", c.WorkInput, DeliveryManifest, 8),
        ],
    }
    for department, entries in departments.items():
        for agent_id, input_type, output_type, milestone in entries:
            result.append(
                AgentSpec(
                    agent_id,
                    f"agentes/departamentos/{department}/{agent_id}.md",
                    input_type,
                    output_type,
                    milestone,
                    contract_version=4
                    if agent_id == "host_segments_writer"
                    else 3
                    if agent_id
                    in (
                        "packaging_producer",
                        "validator",
                        "claim_auditor",
                    )
                    else 2
                    if agent_id
                    in (
                        "research_producer",
                        "writer",
                        "validator",
                        "claim_auditor",
                        "script_cutter",
                        "audio_producer",
                        "visual_producer",
                        "visual_asset_producer",
                        "host_segments_writer",
                        "music_producer",
                        "packaging_producer",
                        "metadata_producer",
                        "production_validator",
                        "production_packager",
                    )
                    else 1,
                    execution="local"
                    if agent_id.startswith("coordinador_")
                    or department == "audio"
                    or (department == "control_entrega" and agent_id != "production_reviewer")
                    or department == "postproduccion"
                    or agent_id in ("visual_asset_producer", "music_track_producer")
                    else "model",
                )
            )
    return result


class AgentRegistry:
    def __init__(self, root: Path, specs: list[AgentSpec] | None = None):
        self.root = root.resolve()
        self.specs: dict[str, AgentSpec] = {}
        for spec in catalog() if specs is None else specs:
            if spec.agent_id in self.specs:
                raise ValueError(f"ID de agente duplicado: {spec.agent_id}")
            path = self.root / spec.instructions_path
            if not path.resolve().is_relative_to(self.root) or not path.is_file():
                raise ValueError(f"Instrucciones ausentes o fuera del sistema: {spec.agent_id}")
            self.specs[spec.agent_id] = spec

    def get(self, agent_id: str) -> AgentSpec:
        try:
            return self.specs[agent_id]
        except KeyError:
            raise ValueError(f"Agente desconocido: {agent_id}") from None

    def instructions(self, agent_id: str) -> str:
        path = (self.root / self.get(agent_id).instructions_path).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("Instrucciones fuera del sistema.")
        text = path.read_text(encoding="utf-8")
        if not text.strip():
            raise ValueError(f"Instrucciones vacías: {agent_id}")
        return text

    def instruction_hash(self, agent_id: str) -> str:
        return sha256(self.instructions(agent_id).encode()).hexdigest()
