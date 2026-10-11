"""Especialista determinista: elige fronteras; nunca transforma el texto."""

import re

from produccion.domain.cuts import CutManifest, CutRecord, CutterInput
from produccion.domain.fingerprints import content_hash, fingerprint
from produccion.domain.production_keys import cut_path

# Una oración «con cifras» trae dígitos o cantidades dichas en palabras para la locución.
FIGURE = re.compile(r"\d|%|\bpor ciento\b|\bmil\b|\b[mb]ill[oó]n(?:es)?\b", re.IGNORECASE)


class ScriptCutter:
    agent_id = "script_cutter"

    def run(self, source: CutterInput, instruction_sha256: str) -> CutManifest:
        source = CutterInput.model_validate(source.model_dump())
        ranges = [(a.start, a.act) for a in source.acts] or [(0, None)]
        cuts = []
        for index, (start, act) in enumerate(ranges):
            end = ranges[index + 1][0] if index + 1 < len(ranges) else len(source.text)
            block = source.text[start:end]
            # Puntuación seguida de espacio o separación de párrafos. Decimales intactos.
            boundaries = [m.end() for m in re.finditer(r'[.!?…]["»”\')]*\s+|\n[ \t]*\n', block)]
            offset = 0
            current = ""
            for boundary in sorted(set(boundaries + [len(block)])):
                sentence = block[offset:boundary]
                offset = boundary
                # Un corte no junta dos oraciones con cifras: cada dato tendrá su propio visual.
                if (
                    current.strip()
                    and sentence.strip()
                    and (
                        len((current + sentence).split()) > source.target_words
                        or (FIGURE.search(sentence) and FIGURE.search(current))
                    )
                ):
                    cuts.append(self._cut(len(cuts) + 1, current, act, source.source_version))
                    current = ""
                current += sentence
            if not current.strip():
                raise ValueError("Un acto no puede contener únicamente espacios.")
            cuts.append(self._cut(len(cuts) + 1, current, act, source.source_version))
        return CutManifest(
            contract_version=2 if source.source_version == 1 else 3,
            source_id=source.source_id,
            source_version=source.source_version,
            source_sha256=source.source_sha256,
            instruction_sha256=instruction_sha256,
            input_sha256=fingerprint(source),
            cuts=cuts,
            total_words=len(source.text.split()),
            pending=[]
            if source.acts
            else ["Actos sin identificar; conservar act=null para Visual."],
        )

    @staticmethod
    def _cut(order: int, text: str, act: str | None, script_version: int) -> CutRecord:
        cut_id = f"corte_{order:03d}"
        return CutRecord(
            cut_id=cut_id,
            order=order,
            act=act,
            text=text,
            words=len(text.split()),
            sha256=content_hash(text),
            path=cut_path(script_version, cut_id),
        )
