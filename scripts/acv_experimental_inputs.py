"""Comprueba la vigencia de las fronteras experimentales antes de promoverlas."""

from __future__ import annotations

from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from build_sampling_ingestion import (
    NORMALIZED_COMMON_FIELDS,
    OBSERVATIONS_PATH,
    SUMMARY_FIELDS,
    SUMMARY_PATH,
    ingest_all,
    summarize_intrajornada,
)
from build_sampling_integration import MASS_TRANSFORMATION_OUTPUT, OUTPUT
from sampling_ingestion_config import assert_configured_journeys_ready, configured_sources
from validate_sampling_integration import _rows, validate_estimates


def _require_current_csv(path: Path, fields: list[str], expected: list[dict]) -> None:
    serialized = [
        {field: "" if row.get(field) is None else str(row[field]) for field in fields}
        for row in expected
    ]
    if _rows(path) != serialized:
        raise ValueError(
            f"{path.name} no corresponde a las fuentes experimentales vigentes. "
            "Ejecute la ingestión, la integración y sus validadores en el orden canónico."
        )


@lru_cache(maxsize=1)
def _extract_current_sources(signatures: tuple[tuple[str, bytes], ...]) -> list[dict]:
    """Reutiliza la lectura dentro del mismo proceso mientras coincida el contenido."""
    return ingest_all()


def require_acv_promotion_ready() -> tuple[list[dict], list[dict]]:
    """Valida las entradas sin escribir ni sustituir los estimadores publicados."""
    # La lectura canónica detecta cambios en el contenido o la configuración de
    # las fuentes, aunque las fechas del sistema de archivos sean iguales.
    assert_configured_journeys_ready()
    signatures = tuple(
        (repr(source), sha256(source["absolute_path"].read_bytes()).digest())
        for source in configured_sources()
    )
    observations = _extract_current_sources(signatures)
    _require_current_csv(OBSERVATIONS_PATH, NORMALIZED_COMMON_FIELDS, observations)
    summaries = _rows(SUMMARY_PATH)
    _require_current_csv(SUMMARY_PATH, SUMMARY_FIELDS, summarize_intrajornada(observations))
    estimates = _rows(OUTPUT)
    mass_rows = _rows(MASS_TRANSFORMATION_OUTPUT)
    validate_estimates(summaries, estimates, mass_rows)
    return estimates, mass_rows


def require_manuscript_inputs(label: str) -> None:
    estimates, transformations = require_acv_promotion_ready()
    has_m3 = any("M3" in row["jornadas_elegibles"].split(";") for row in estimates)
    if has_m3 and label == "PROVISIONAL M1–M2":
        raise RuntimeError(
            "La plantilla PROVISIONAL M1–M2 es incompatible con la corrida M3. "
            "Se requiere adecuar el manuscrito y actualizar sus insumos académicos."
        )
    if label == "M3" and not has_m3:
        raise RuntimeError("La metodología definitiva requiere la integración experimental M3.")
    if label not in {"M3", "PROVISIONAL M1–M2"}:
        raise ValueError(f"Versión documental desconocida: {label}")
    if label == "M3":
        from validate_academic_consistency import validate_m3_academic_inputs, validate_methodology_tables
        from validate_acv_outputs import validate_promoted_inputs

        validate_promoted_inputs(estimates, transformations)
        validate_methodology_tables()
        validate_m3_academic_inputs()
