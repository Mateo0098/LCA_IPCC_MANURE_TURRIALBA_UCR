#!/usr/bin/env python3
"""Construye las capas multijornada declaradas y completas sin tocar el ACV."""

from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

from compute_sample_parameters import extract_gravimetric_normalized
from extract_analysis_results import (
    NORMALIZED_COMMON_FIELDS,
    extract_cia_normalized,
    extract_lasa_normalized,
)
from sampling_ingestion_config import (
    PROJECT_ROOT,
    assert_configured_journeys_ready,
    configured_sources,
)


OBSERVATIONS_PATH = PROJECT_ROOT / "processed" / "muestreos_observaciones_normalizadas.csv"
SUMMARY_PATH = PROJECT_ROOT / "processed" / "muestreos_resumen_intrajornada.csv"

SUMMARY_FIELDS = [
    "jornada", "material", "variable", "numero_muestras_compuestas",
    "numero_replicas_analiticas", "numero_datos_validos", "promedio_jornada",
    "desviacion_estandar_entre_muestras", "desviacion_analitica_intramuestra_media",
    "minimo_entre_muestras", "maximo_entre_muestras", "unidad", "metodo",
    "uso_modelo", "bandera_calidad",
    "numero_observaciones_originales", "numero_observaciones_excluidas",
]


def ingest_all() -> List[Dict[str, object]]:
    assert_configured_journeys_ready()
    observations: List[Dict[str, object]] = []
    extractors = {
        "cia_xlsx": extract_cia_normalized,
        "lasa_pdf": extract_lasa_normalized,
        "gravimetric_xlsx": extract_gravimetric_normalized,
    }
    for source in configured_sources():
        path = Path(source["absolute_path"])
        if not path.exists():
            raise FileNotFoundError(path)
        observations.extend(extractors[str(source["kind"])](source, PROJECT_ROOT))
    return observations


def _float(value: object) -> float:
    return float(str(value).replace(",", "."))


def observation_key(row: dict) -> tuple:
    return tuple(str(row[field]) for field in (
        "jornada_muestreo", "tipo_material", "identificador_muestra",
        "replica_analitica", "variable", "laboratorio",
    ))


def summarize_intrajornada(observations: Iterable[Dict[str, object]]) -> List[Dict[str, object]]:
    groups: Dict[Tuple[str, ...], List[Dict[str, object]]] = defaultdict(list)
    seen = set()
    for row in observations:
        identity = observation_key(row)
        if identity in seen:
            raise ValueError(f"Identificador de observación duplicado: {identity}")
        seen.add(identity)
        key = (
            str(row["jornada_muestreo"]), str(row["tipo_material"]), str(row["variable"]),
            str(row["unidad"]), str(row["metodo_analitico"]), str(row["uso_modelo"]),
        )
        groups[key].append(row)

    summaries: List[Dict[str, object]] = []
    for key, rows in sorted(groups.items()):
        jornada, material, variable, unidad, metodo, uso = key
        by_sample: Dict[str, List[float]] = defaultdict(list)
        analytical_count = 0
        for row in rows:
            if row.get("elegibilidad_observacion", "elegible") == "excluida":
                continue
            by_sample[str(row["identificador_muestra"])].append(_float(row["valor"]))
            if str(row.get("replica_analitica", "")).strip():
                analytical_count += 1

        if not by_sample:
            raise ValueError(f"Grupo sin observaciones elegibles: {key}")
        sample_means = [statistics.mean(values) for values in by_sample.values()]
        within_sds = [statistics.stdev(values) for values in by_sample.values() if len(values) > 1]
        quality_flags = {
            flag for row in rows
            for flag in str(row.get("bandera_calidad", "")).split(" | ") if flag
        }
        summaries.append({
            "jornada": jornada,
            "material": material,
            "variable": variable,
            "numero_muestras_compuestas": len(by_sample),
            "numero_replicas_analiticas": analytical_count,
            "numero_datos_validos": sum(len(values) for values in by_sample.values()),
            "numero_observaciones_originales": len(rows),
            "numero_observaciones_excluidas": len(rows) - sum(len(values) for values in by_sample.values()),
            "promedio_jornada": statistics.mean(sample_means),
            "desviacion_estandar_entre_muestras": statistics.stdev(sample_means) if len(sample_means) > 1 else 0.0,
            "desviacion_analitica_intramuestra_media": statistics.mean(within_sds) if within_sds else "",
            "minimo_entre_muestras": min(sample_means),
            "maximo_entre_muestras": max(sample_means),
            "unidad": unidad,
            "metodo": metodo,
            "uso_modelo": uso,
            "bandera_calidad": " | ".join(sorted(quality_flags)),
        })
    return summaries


def _write_csv(path: Path, fields: List[str], rows: Iterable[Dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            # csv usa str(float), que conserva una representación decimal de
            # ida y vuelta. No se redondean observaciones ni resúmenes antes de
            # escribir; el formato de presentación se aplica aguas abajo.
            writer.writerow(row)


def main() -> int:
    observations = ingest_all()
    summaries = summarize_intrajornada(observations)
    _write_csv(OBSERVATIONS_PATH, NORMALIZED_COMMON_FIELDS, observations)
    _write_csv(SUMMARY_PATH, SUMMARY_FIELDS, summaries)
    print(f"Observaciones: {len(observations)}")
    print(f"Resúmenes intrajornada: {len(summaries)}")
    print(OBSERVATIONS_PATH)
    print(SUMMARY_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
