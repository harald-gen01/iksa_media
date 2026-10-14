"""Coordinador Musical, lado de la guía: encargar a Music Producer y verificar su entrega.

El archivado de la guía sigue en el registro común de textos de producción
(`Hito7Store`): es una herramienta de apoyo, no una decisión del departamento.
"""

from produccion.domain.hito7 import MusicOutput, ProductionInput
from produccion.orchestration.audio_inputs import AudioInputs
from produccion.orchestration.departments import read_input
from produccion.orchestration.production_feedback import feedback

ROLE = "music_producer"


class MusicGuideCoordination:
    def __init__(self, registry, store):
        self.inputs = AudioInputs(registry, store)

    def payload(self, state):
        """Encargo: guion y brief aprobados, cortes vigentes y el diagnóstico del revisor."""
        self.inputs.cuts(state)
        data = dict(
            script=read_input(state, state.active_script_id, approved=True),
            brief=read_input(state, state.active_brief_id, approved=True),
            cuts=read_input(state, state.active_cuts_id),
            **feedback(state, ROLE),
        )
        return ProductionInput(**data).model_dump(mode="json")

    def validate(self, state, raw):
        """La guía cumple su esquema, incluido el bloque `lyria`, y cubre cada corte una vez."""
        output = MusicOutput.model_validate(raw)
        ordered = [cut for scene in output.scenes for cut in scene.cut_ids]
        if ordered != state.cut_ids:
            raise ValueError("Las escenas deben cubrir una vez todos los cortes y en orden.")
        return output
