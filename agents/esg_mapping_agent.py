"""ESG mapping agent for BRSR and preliminary framework crosswalks."""

from engines.brsr_mapper import map_to_brsr
from engines.framework_crosswalk import (
    FRAMEWORK_LIMITATION,
    attach_framework_crosswalk
)
from engines.questionnaire_engine import (
    load_question_catalog,
    match_questions
)


def map_esg_metrics(metrics):
    brsr = map_to_brsr(metrics or [])
    crosswalk = attach_framework_crosswalk(metrics or [])
    mapped = sum(
        1 for record in brsr
        if str(record.get("mapping_status", "")).startswith("Mapped")
    )

    return {
        "agent": "ESG Mapping Agent",
        "responsibility": (
            "Map extracted metrics to BRSR and preliminary "
            "GRI, IFRS, ESRS and GHG Protocol references"
        ),
        "status": "Success",
        "brsr": brsr,
        "framework_crosswalk": crosswalk,
        "mapped_count": mapped,
        "unmapped_count": len(brsr) - mapped,
        "limitation": FRAMEWORK_LIMITATION
    }


def match_questionnaire(metrics, passages, reporting_year, catalog=None):
    questions = catalog if catalog is not None else load_question_catalog()
    matching = match_questions(
        questions,
        metrics,
        passages,
        reporting_year
    )
    matching.update({
        "agent": "ESG Mapping Agent",
        "responsibility": "Match questionnaire items to extracted evidence",
        "status": "Success"
    })
    return matching
