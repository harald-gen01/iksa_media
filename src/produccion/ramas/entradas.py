"""Entrada del guionista leída del tronco y de la rama YouTube, sin modificarlos."""

from produccion.orchestration.departments import reference_date
from produccion.ramas.contratos import Evidence, ShortInput, SourceRef, VisualOption
from produccion.storage.authorization import artifact_document


def brief_facts(brief):
    yield from brief["datos_brutales"]
    yield from brief["hechos_sorprendentes"]["findings"]
    yield from brief["contradicciones"]
    for entity in brief["protagonistas"]:
        yield from entity["facts"]


def evidence(project):
    brief = artifact_document(project, project.active_brief_id)["output"]
    sources = {
        s["source_id"]: SourceRef(
            source_id=s["source_id"], title=s["title"], url=s["url"], published_on=s["published_on"]
        )
        for s in brief["fuentes"]
    }
    audit = artifact_document(project, project.active_claim_audit_id)["output"]
    items = []
    for claim in audit["claims"]:
        refs = [sources[i] for i in claim["source_ids"] if i in sources]
        if claim["verdict"] == "RESPALDADA" and claim["category"] == "hecho" and refs:
            items.append(
                Evidence(
                    evidence_id=f"claim:{claim['claim_id']}",
                    text=claim["assertion"],
                    as_of=None,
                    sources=refs,
                )
            )
    for n, fact in enumerate(brief_facts(brief), 1):
        refs = [sources[i] for i in fact["source_ids"] if i in sources]
        if fact["category"] == "hecho" and refs:
            items.append(
                Evidence(
                    evidence_id=f"brief:{n:03d}",
                    text=fact["statement"],
                    as_of=fact["as_of"],
                    sources=refs,
                )
            )
    return brief["tema"], items


def visuals(project):
    """Solo imágenes ya verificadas en la rama YouTube, con su tipo del plan."""
    plan = artifact_document(project, project.active_visual_plan_id)["output"]["visuals"]
    kinds = {v["visual_id"]: (v["type"], v["description"]) for v in plan}
    assets = artifact_document(project, project.active_visual_assets_id)["resources"]
    return [
        VisualOption(
            visual_id=a["visual_id"],
            type=kinds[a["visual_id"]][0],
            description=kinds[a["visual_id"]][1],
        )
        for a in assets
        if a["status"] == "verified" and a["visual_id"] in kinds
    ]


def short_input(project, platform, profile) -> ShortInput:
    topic, items = evidence(project)
    fmt = platform.format
    return ShortInput(
        platform_id=platform.platform_id,
        rules=platform.rules,
        rules_sha256=platform.sha256["reglas.md"],
        max_shorts=fmt.max_shorts,
        max_words=fmt.max_words,
        blocks=fmt.blocks,
        fact_blocks=fmt.fact_blocks,
        optional_fact_blocks=fmt.optional_fact_blocks,
        figure_blocks=fmt.figure_blocks,
        forbidden_phrases=fmt.forbidden_phrases,
        fixed_hashtags=profile.fixed_hashtags,
        reference_date=reference_date(project),
        channel_tone=project.channel_profile.tone,
        topic=topic,
        evidence=items,
        visuals=visuals(project),
    )
