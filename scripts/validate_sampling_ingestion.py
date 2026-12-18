#!/usr/bin/env python3
"""Validación estructural y metodológica de las jornadas declaradas."""

from __future__ import annotations

import csv
import math
from collections import Counter, defaultdict

from build_sampling_ingestion import observation_key

from sampling_ingestion_config import (
    PROJECT_ROOT,
    SOURCE_STATE_COMPLETE,
    configured_sources,
    journey_source_status,
)


OBSERVATIONS = PROJECT_ROOT / "processed" / "muestreos_observaciones_normalizadas.csv"
SUMMARY = PROJECT_ROOT / "processed" / "muestreos_resumen_intrajornada.csv"


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def _validate_source_cardinality(
    errors: list[str], source: dict, source_rows: list[dict]
) -> None:
    """Valida muestras, réplicas y determinaciones obligatorias por fuente."""
    samples = {row["identificador_muestra"] for row in source_rows}
    expected_samples = int(
        source.get("expected_samples", source.get("expected_samples_by_material", 0))
    )
    if source["kind"] == "gravimetric_xlsx":
        for material in {"estiércol fresco", "estiércol precompostado"}:
            material_rows = [
                row for row in source_rows if row["tipo_material"] == material
            ]
            material_samples = {
                row["identificador_muestra"] for row in material_rows
            }
            if len(material_samples) != expected_samples:
                fail(
                    errors,
                    f"{source['jornada']} {material}: {len(material_samples)} "
                    f"muestras; esperadas {expected_samples}",
                )
            for sample in material_samples:
                for variable in {
                    "humedad",
                    "materia seca",
                    "cenizas",
                    "sólidos volátiles",
                }:
                    reps = {
                        row["replica_analitica"]
                        for row in material_rows
                        if row["identificador_muestra"] == sample
                        and row["variable"] == variable
                    }
                    if reps != {"1", "2", "3"}:
                        fail(
                            errors,
                            "Réplicas gravimétricas incorrectas: "
                            f"{source['jornada']} {sample} {variable}: {sorted(reps)}",
                        )
                    eligible_reps = {
                        str(row["replica_analitica"])
                        for row in material_rows
                        if row["identificador_muestra"] == sample and row["variable"] == variable
                        and row.get("elegibilidad_observacion", "elegible") != "excluida"
                    }
                    selective = source["jornada"] == "M3" and sample == "M3-EP-3" and variable in {"cenizas", "sólidos volátiles"}
                    expected_eligible = {"3"} if selective else {"1", "2", "3"}
                    if eligible_reps != expected_eligible:
                        fail(errors, f"Elegibilidad gravimétrica incorrecta: {sample} {variable}: {sorted(eligible_reps)}")
            if source["jornada"] == "M3":
                for row in material_rows:
                    expected_excluded = row["identificador_muestra_origen"] in {"B31", "B32"} and row["variable"] in {"cenizas", "sólidos volátiles"}
                    if (row.get("elegibilidad_observacion") == "excluida") != expected_excluded:
                        fail(errors, f"Exclusión M3 fuera de alcance: {row['identificador_muestra_origen']} {row['variable']}")
                    if expected_excluded and (row.get("decision_elegibilidad") != "M3-04B" or not row.get("motivo_elegibilidad")):
                        fail(errors, "Exclusión M3 sin decisión o motivo")
        return

    if len(samples) != expected_samples:
        fail(
            errors,
            f"{source['path']}: {len(samples)} muestras; esperadas {expected_samples}",
        )

    required_variables: set[str] = set()
    if source["kind"] == "lasa_pdf":
        if source["jornada"] == "M3" and any(row["id_reporte_laboratorio"] != "043-26 B v2" for row in source_rows):
            fail(errors, "LASA M3 requiere la revisión documental v2 aprobada")
        required_variables = {"N total"}
        for sample in samples:
            reps = {
                row["replica_analitica"]
                for row in source_rows
                if row["identificador_muestra"] == sample
                and row["variable"] == "N total"
            }
            if reps != {"1", "2", "3"}:
                fail(
                    errors,
                    f"Réplicas LASA incorrectas: {source['jornada']} "
                    f"{sample}: {sorted(reps)}",
                )
    elif (
        source["kind"] == "cia_xlsx"
        and source["material"] == "estiércol precompostado"
    ):
        required_variables = {"N total", "carbono"}
    elif source["kind"] == "cia_xlsx" and source["material"] in {
        "aguas verdes",
        "purines",
    } and source["metodo"] == "Kjeldahl":
        required_variables = {"N total"}

    if source["jornada"] == "M3" and source["kind"] == "cia_xlsx":
        required_variables.add("relación C/N" if source["material"] == "estiércol precompostado" else "densidad")
        expected = Counter({(sample, variable): 1 for sample in samples for variable in required_variables})
        observed = Counter((row["identificador_muestra"], row["variable"]) for row in source_rows)
        if observed != expected or any(row["replica_analitica"] for row in source_rows):
            fail(errors, f"M3 {source['material']}: se requiere un resultado CIA por compuesta y variable")

    for variable in required_variables:
        variable_samples = {
            row["identificador_muestra"]
            for row in source_rows
            if row["variable"] == variable
        }
        if variable_samples != samples or len(variable_samples) != expected_samples:
            fail(
                errors,
                f"{source['jornada']} {source['material']} {variable}: "
                f"{len(variable_samples)} muestras con resultado; "
                f"esperadas {expected_samples}",
            )


def _validate_m3_summary_eligibility(errors, rows, summaries):
    groups = defaultdict(list)
    for row in rows:
        if row["jornada_muestreo"] == "M3":
            groups[(row["tipo_material"], row["variable"], row["metodo_analitico"])].append(row)
    indexed = {(row["material"], row["variable"], row["metodo"]): row for row in summaries if row["jornada"] == "M3"}
    if groups.keys() != indexed.keys():
        fail(errors, "Los grupos de observaciones y resúmenes M3 difieren")
    for key in groups.keys() & indexed.keys():
        originals = groups[key]
        eligible = [row for row in originals if row.get("elegibilidad_observacion") != "excluida"]
        by_sample = defaultdict(list)
        for row in eligible:
            by_sample[row["identificador_muestra"]].append(float(row["valor"]))
        if not by_sample:
            fail(errors, f"Grupo M3 sin observaciones elegibles: {key}")
            continue
        expected = {
            "numero_muestras_compuestas": len(by_sample),
            "numero_replicas_analiticas": sum(bool(row["replica_analitica"]) for row in eligible),
            "numero_datos_validos": len(eligible),
            "numero_observaciones_originales": len(originals),
            "numero_observaciones_excluidas": len(originals) - len(eligible),
        }
        actual = indexed[key]
        for field, value in expected.items():
            if str(actual.get(field, "")) != str(value):
                fail(errors, f"Conteo M3 incoherente en resumen {key}: {field}")
        mean = math.fsum(math.fsum(values) / len(values) for values in by_sample.values()) / len(by_sample)
        if not math.isclose(float(actual["promedio_jornada"]), mean, rel_tol=1e-13, abs_tol=1e-15):
            fail(errors, f"Promedio M3 incoherente con el peso igual por compuesta: {key}")


def main() -> int:
    errors: list[str] = []
    with OBSERVATIONS.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    with SUMMARY.open(encoding="utf-8", newline="") as handle:
        summaries = list(csv.DictReader(handle))

    source_states = {
        jornada: journey_source_status(jornada) for jornada in ("M1", "M2", "M3")
    }
    for jornada in ("M1", "M2", "M3"):
        if source_states[jornada]["estado"] != SOURCE_STATE_COMPLETE:
            fail(errors, f"{jornada} no tiene una configuración completa de fuentes")
    counts_by_journey = Counter(row["jornada_muestreo"] for row in rows)
    if counts_by_journey.get("M1", 0) + counts_by_journey.get("M2", 0) != 176 or counts_by_journey.get("M3") != 102 or len(rows) != 278:
        fail(errors, f"Cardinalidad por jornada distinta de la referencia aprobada: {counts_by_journey}")

    required = {
        "jornada_muestreo", "tipo_material", "identificador_muestra",
        "identificador_muestra_origen", "repeticion_muestra", "replica_analitica", "nivel_observacion",
        "variable", "valor", "unidad", "base_medicion", "laboratorio",
        "metodo_analitico", "archivo_origen", "hoja_origen", "uso_modelo",
        "motivo_uso_modelo", "nota_precision_reporte", "condicion_muestra", "bandera_calidad",
    }
    missing_columns = required - set(rows[0] if rows else {})
    if missing_columns:
        fail(errors, f"Columnas obligatorias ausentes: {sorted(missing_columns)}")

    counts = Counter(observation_key(row) for row in rows)
    duplicates = [key for key, count in counts.items() if count > 1]
    if duplicates:
        fail(errors, f"Claves de observación duplicadas: {duplicates[:5]}")

    for row in rows:
        identity = observation_key(row)
        if row.get("elegibilidad_observacion") == "excluida" and (
            row["jornada_muestreo"] != "M3" or row["laboratorio"] != "Bioenergía"
        ):
            fail(errors, f"Exclusión fuera de la gravimetría M3: {identity}")
        if row["laboratorio"] == "CIA":
            if not row.get("fecha_emision", ""):
                fail(errors, f"Falta fecha de emisión CIA: {identity}")
        for field in required - {"bandera_calidad"}:
            if field not in {"replica_analitica", "nota_precision_reporte", "condicion_muestra"} and not str(row.get(field, "")).strip():
                fail(errors, f"Valor obligatorio vacío: {field} en {identity}")
        try:
            if not math.isfinite(float(row["valor"])):
                fail(errors, f"Valor no finito: {identity}")
        except ValueError:
            fail(errors, f"Valor no numérico o fórmula consumida: {row['valor']!r} en {identity}")
        if str(row["valor"]).lstrip().startswith("="):
            fail(errors, f"Se consumió una fórmula de Excel: {identity}")
        if not str(row["identificador_muestra"]).startswith(f'{row["jornada_muestreo"]}-'):
            fail(errors, f"Posible mezcla de jornadas: {identity}")

    rows_by_file = defaultdict(list)
    for row in rows:
        rows_by_file[row["archivo_origen"]].append(row)
    sources = configured_sources()
    if rows_by_file.keys() - {source["path"] for source in sources}:
        fail(errors, "Hay observaciones procedentes de archivos sin declarar")
    for source in sources:
        source_rows = rows_by_file[str(source["path"]).replace("\\", "/")]
        if not source_rows:
            fail(errors, f"Fuente sin observaciones: {source['path']}")
            continue
        _validate_source_cardinality(errors, source, source_rows)

    solid_rows = [
        row for row in rows
        if row["tipo_material"] in {"estiércol fresco", "estiércol precompostado"}
    ]
    expected_m1 = {
        ("Bioenergía", "estiércol fresco"): {"M1-BIO-EF-1", "M1-BIO-EF-2"},
        ("LASA", "estiércol fresco"): {"M1-LASA-EF-1", "M1-LASA-EF-2"},
        ("Bioenergía", "estiércol precompostado"): {"M1-BIO-EP-1", "M1-BIO-EP-2"},
        ("CIA", "estiércol precompostado"): {"M1-CIA-EP-1", "M1-CIA-EP-2"},
    }
    for key, expected in expected_m1.items():
        laboratory, material = key
        observed = {
            row["identificador_muestra"] for row in solid_rows
            if row["jornada_muestreo"] == "M1"
            and row["laboratorio"] == laboratory
            and row["tipo_material"] == material
        }
        if observed != expected:
            fail(errors, f"Identidad física M1 incorrecta para {laboratory}/{material}: {sorted(observed)}")
    for material, bio_lab, external_lab in (
        ("estiércol fresco", "Bioenergía", "LASA"),
        ("estiércol precompostado", "Bioenergía", "CIA"),
    ):
        bio_ids = {
            row["identificador_muestra"] for row in solid_rows
            if row["jornada_muestreo"] == "M1" and row["laboratorio"] == bio_lab
            and row["tipo_material"] == material
        }
        external_ids = {
            row["identificador_muestra"] for row in solid_rows
            if row["jornada_muestreo"] == "M1" and row["laboratorio"] == external_lab
            and row["tipo_material"] == material
        }
        if bio_ids & external_ids or len(bio_ids | external_ids) != 4:
            fail(errors, f"M1 no conserva cuatro muestras físicas disjuntas para {material}")

    shared_journeys = [
        jornada
        for jornada in ("M2", "M3")
        if source_states[jornada]["estado"] == SOURCE_STATE_COMPLETE
    ]
    for jornada in shared_journeys:
        for material, code, external_lab in (
            ("estiércol fresco", "EF", "LASA"),
            ("estiércol precompostado", "EP", "CIA"),
        ):
            expected_ids = {f"{jornada}-{code}-{number}" for number in (1, 2, 3)}
            bio_ids = {
                row["identificador_muestra"] for row in solid_rows
                if row["jornada_muestreo"] == jornada
                and row["laboratorio"] == "Bioenergía"
                and row["tipo_material"] == material
            }
            external_ids = {
                row["identificador_muestra"] for row in solid_rows
                if row["jornada_muestreo"] == jornada
                and row["laboratorio"] == external_lab
                and row["tipo_material"] == material
            }
            if bio_ids != expected_ids or external_ids != expected_ids:
                fail(
                    errors,
                    f"{jornada} no conserva los identificadores compartidos previstos para {material}",
                )

        gravimetric = [
            row for row in solid_rows
            if row["jornada_muestreo"] == jornada
            and row["laboratorio"] == "Bioenergía"
            and row["metodo_analitico"] == "gravimetría"
        ]
        for variable in {"humedad", "materia seca", "cenizas", "sólidos volátiles"}:
            variable_rows = [row for row in gravimetric if row["variable"] == variable]
            if len(variable_rows) != 18:
                fail(
                    errors,
                    f"{jornada} {variable}: {len(variable_rows)} observaciones "
                    "gravimétricas; esperadas 18",
                )
        expected_origins = {
            f"{prefix}{sample}{replica}"
            for prefix in ("A", "B")
            for sample in (1, 2, 3)
            for replica in (1, 2, 3)
        }
        observed_origins = {
            row["identificador_muestra_origen"] for row in gravimetric
        }
        if observed_origins != expected_origins:
            fail(
                errors,
                f"La hoja Data {jornada} no conserva la estructura efectiva "
                "A11–A33/B11–B33",
            )
        if any(
            row["celda_o_fila_origen"]
            != f'{row["identificador_muestra_origen"]} / '
            f'{row["identificador_muestra_origen"][0]}I'
            f'{row["identificador_muestra_origen"][1:]}'
            for row in gravimetric
        ):
            fail(
                errors,
                f"Los pares de secado/incineración {jornada} no corresponden "
                "a A11–AI33/B11–BI33",
            )

    for material in ("aguas verdes", "purines"):
        m1_n = [row for row in rows if row["jornada_muestreo"] == "M1" and row["tipo_material"] == material and row["variable"].startswith("N ")]
        if not m1_n or any(row["uso_modelo"] != "solo_trazabilidad" or row["metodo_analitico"] != "especiación" for row in m1_n):
            fail(errors, f"Decisión metodológica incorrecta para N M1 de {material}")
        if any(row["variable"] == "N total" for row in m1_n):
            fail(errors, f"Se generó artificialmente N total M1 para {material}")
        for jornada in shared_journeys:
            liquid_n = [
                row for row in rows
                if row["jornada_muestreo"] == jornada
                and row["tipo_material"] == material
                and row["variable"] == "N total"
            ]
            if not liquid_n or any(
                row["uso_modelo"] != "elegible"
                or row["metodo_analitico"] != "Kjeldahl"
                for row in liquid_n
            ):
                fail(
                    errors,
                    f"Decisión metodológica incorrecta para N {jornada} de {material}",
                )

    precomp_nc = [
        row for row in rows
        if row["tipo_material"] == "estiércol precompostado"
        and row["variable"] in {"N total", "carbono"}
    ]
    if not precomp_nc or any(row["metodo_analitico"] != "Dumas (combustión seca)" for row in precomp_nc):
        fail(errors, "N/C de precompostado no quedó documentado mediante Dumas")
    expected_base = "porcentaje determinado sobre muestra seca/acondicionada por CIA a 80 °C durante 48 h"
    if any(row["base_medicion"] != expected_base for row in precomp_nc):
        fail(errors, "N/C de precompostado no declara la base seca/acondicionada confirmada por el CIA")
    if any("80 °C durante 48 h" not in row["condicion_muestra"] or "no determinó humedad a 105 °C" not in row["condicion_muestra"] for row in precomp_nc):
        fail(errors, "Falta la condición de preparación CIA de N/C del precompostado")
    precomp_n = [row for row in precomp_nc if row["variable"] == "N total"]
    if any(row["uso_modelo"] != "elegible" for row in precomp_n):
        fail(errors, "El N de precompostado dejó de estar marcado como elegible")
    characterization = [
        row for row in rows if row["variable"] in {"densidad", "carbono", "relación C/N"}
    ]
    if any(row["uso_modelo"] != "solo_caracterizacion" for row in characterization):
        fail(errors, "Densidad, carbono o relación C/N heredó elegibilidad de la fuente")
    if any(
        row["variable"] in {"carbono", "relación C/N"}
        and ("base húmeda" in row["motivo_uso_modelo"].lower() or row["uso_modelo"] != "solo_caracterizacion")
        for row in rows
    ):
        fail(errors, "C o C/N recibió conversión húmeda o uso productivo")

    expected_liquid_m2 = {
        "M2-AV-1": 0.009886,
        "M2-AV-2": 0.009021,
        "M2-AV-3": 0.00886066666666667,
        "M2-PU-1": 0.0140366666666667,
        "M2-PU-2": 0.0140033333333333,
        "M2-PU-3": 0.0137733333333333,
    }
    liquid_m2 = {
        row["identificador_muestra"]: float(row["valor"])
        for row in rows
        if row["jornada_muestreo"] == "M2"
        and row["tipo_material"] in {"aguas verdes", "purines"}
        and row["variable"] == "N total"
    }
    if liquid_m2 != expected_liquid_m2:
        fail(errors, f"Los valores internos completos de N líquido M2 cambiaron: {liquid_m2}")
    liquid_notes = [
        row["nota_precision_reporte"] for row in rows
        if row["identificador_muestra"] in expected_liquid_m2 and row["variable"] == "N total"
    ]
    if len(liquid_notes) != 6 or any("segundo decimal" not in note or "presentación final" not in note for note in liquid_notes):
        fail(errors, "Falta la política CIA de reporte hasta el segundo decimal para N líquido M2")

    unit_groups = defaultdict(set)
    for row in rows:
        unit_groups[(row["jornada_muestreo"], row["tipo_material"], row["variable"], row["metodo_analitico"])].add(row["unidad"])
    incompatible = {key: units for key, units in unit_groups.items() if len(units) > 1}
    if incompatible:
        fail(errors, f"Unidades incompatibles dentro de un grupo: {incompatible}")

    summary_keys = [(r["jornada"], r["material"], r["variable"], r["metodo"]) for r in summaries]
    if len(summary_keys) != len(set(summary_keys)):
        fail(errors, "Hay claves duplicadas en el resumen intrajornada")
    _validate_m3_summary_eligibility(errors, rows, summaries)

    if errors:
        print("VALIDACIÓN FALLIDA")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"VALIDACIÓN CORRECTA: {len(rows)} observaciones y {len(summaries)} resúmenes intrajornada")
    print("M1: 2 muestras compuestas por fuente y material; 4 muestras físicas disjuntas por material")
    print("M2: 3 muestras físicas compartidas entre Bioenergía y laboratorio externo por material")
    print("Bioenergía M2: 3 réplicas por muestra y 18 observaciones por variable gravimétrica")
    print(f"M3: {source_states['M3']['estado']}; una declaración parcial bloquea la ingestión")
    print("Líquidos M1: especiación/solo_trazabilidad; líquidos M2/M3: Kjeldahl/elegible")
    print("Precompostado M1–M3: N/C por Dumas sobre muestra seca/acondicionada por CIA a 80 °C durante 48 h")
    print("Densidad, carbono y relación C/N: solo_caracterizacion, sin conversión húmeda ni consumidor productivo")
    print("N líquido M2: valores internos completos conservados; redondeo reservado para presentación")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
