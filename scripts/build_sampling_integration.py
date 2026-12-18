"""Construye la integración interjornada definitiva."""

from __future__ import annotations

import csv
import math
import statistics
from pathlib import Path

from sampling_integration_rules import (
    INTEGRATION_FILENAME,
    INTEGRATION_RULES,
    MASS_TRANSFORMATION_RULE,
    RULES_BY_KEY,
    SOLID_JOURNEYS,
)
from scientific_numeric_presentation import estimate_with_uncertainty, significant


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "processed" / "muestreos_resumen_intrajornada.csv"
OUTPUT = ROOT / "processed" / INTEGRATION_FILENAME
REPORT = ROOT / "auditoria_integracion_estadistica_interjornada.md"
MASS_TRANSFORMATION_OUTPUT = ROOT / "processed" / "muestreos_transformacion_masa_interjornada.csv"

FIELDNAMES = [
    "material", "variable", "unidad", "metodo_o_compatibilidad", "jornadas_disponibles",
    "jornadas_elegibles", "numero_jornadas_elegibles", "promedios_jornada",
    "valor_integrado", "desviacion_estandar_entre_jornadas",
    "minimo_entre_jornadas", "maximo_entre_jornadas", "estado_integracion", "uso_previsto",
    "regla_integracion", "observacion_metodologica",
]

MASS_TRANSFORMATION_FIELDS = [
    "tipo_fila", "jornada", "materia_seca_fresco", "materia_seca_precompostado",
    "cenizas_fresco", "cenizas_precompostado", "dry_matter_retention_ratio",
    "mass_ratio_precomp_over_fresh", "mass_loss_pct", "estado",
    "jornadas_elegibles", "numero_jornadas", "mass_ratio_integrado",
    "mass_loss_pct_integrado", "estado_integracion",
]


def _fmt(value: float | None) -> str:
    return "" if value is None else str(value)


def _read_source() -> list[dict]:
    with SOURCE.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    identities = [(row["jornada"], row["material"], row["variable"]) for row in rows]
    if len(identities) != len(set(identities)):
        raise ValueError("La fuente contiene identificadores intrajornada duplicados")
    return rows


def _index_journeys(rows: list[dict]) -> dict[str, dict]:
    indexed = {}
    for row in rows:
        jornada = row["jornada"]
        if jornada not in SOLID_JOURNEYS:
            raise ValueError(f"Jornada desconocida: {jornada}")
        if jornada in indexed:
            raise ValueError(f"Jornada duplicada para {row['material']}/{row['variable']}: {jornada}")
        indexed[jornada] = row
    return indexed


def _eligible_values(rule: dict, available: dict[str, dict]) -> tuple[dict[str, float], str]:
    key = (rule["material"], rule["variable"])
    descriptive = rule["tipo_regla"] == "solo_caracterizacion"
    expected_usage = "solo_caracterizacion" if descriptive else "elegible"
    values = {}
    units = set()
    for requirement in rule["jornadas"]:
        jornada = requirement["jornada"]
        row = available.get(jornada)
        if not requirement["elegibilidad_temporal"]:
            if row is not None:
                raise ValueError(f"{key}: {jornada} corresponde a especiación, no a N total")
            continue
        if row is None:
            if descriptive:
                continue
            raise ValueError(f"{key}: falta la jornada obligatoria {jornada}")
        if row["metodo"] != requirement["metodo_requerido"] or row["uso_modelo"] != expected_usage:
            raise ValueError(f"{key}: método o uso incompatible en {jornada}: {row['metodo']}, {row['uso_modelo']}")
        value = float(row["promedio_jornada"])
        if not math.isfinite(value):
            raise ValueError(f"{key}: promedio no finito en {jornada}")
        values[jornada] = value
        unit = row["unidad"]
        units.add("% masa" if unit == "%" and rule["variable"] in {"N total", "carbono"} else unit)
    expected_unit = {"N total": "% masa", "carbono": "% masa",
                     "relación C/N": "Relación", "densidad": "g/mL"}.get(rule["variable"], "%")
    if values and units != {expected_unit}:
        raise ValueError(f"{key}: unidades incompatibles: {sorted(units)}")
    return values, ("adimensional" if expected_unit == "Relación" else expected_unit)


def _build_row(rule: dict, source_rows: list[dict]) -> dict:
    matching = [
        row for row in source_rows
        if (row["material"], row["variable"]) == (rule["material"], rule["variable"])
    ]
    available = _index_journeys(matching)
    values, unit = _eligible_values(rule, available)
    numeric = list(values.values())
    return {
        "material": rule["material"], "variable": rule["variable"], "unidad": unit,
        "metodo_o_compatibilidad": "; ".join(sorted({r["metodo"] for r in matching})),
        "jornadas_disponibles": ";".join(sorted(available)),
        "jornadas_elegibles": ";".join(values),
        "numero_jornadas_elegibles": str(len(values)),
        "promedios_jornada": ";".join(f"{j}={_fmt(value)}" for j, value in values.items()),
        "valor_integrado": _fmt(statistics.fmean(numeric) if numeric else None),
        "desviacion_estandar_entre_jornadas": _fmt(statistics.stdev(numeric) if len(numeric) >= 2 else None),
        "minimo_entre_jornadas": _fmt(min(numeric) if numeric else None),
        "maximo_entre_jornadas": _fmt(max(numeric) if numeric else None),
        "estado_integracion": "solo_caracterizacion" if rule["tipo_regla"] == "solo_caracterizacion" else "final",
        "uso_previsto": rule["uso_previsto"],
        "regla_integracion": rule["politica_integracion"],
        "observacion_metodologica": rule["observacion_metodologica"],
    }


def build_mass_transformation_rows(source_rows: list[dict]) -> list[dict]:
    """Estima razones húmedas por ceniza conservada; no mide una salida ni cierra el agua."""
    variables = {}
    for key in MASS_TRANSFORMATION_RULE["variables_requeridas"]:
        available = _index_journeys([
            row for row in source_rows if (row["material"], row["variable"]) == key
        ])
        variables[key], _ = _eligible_values(RULES_BY_KEY[key], available)

    journey_rows: list[dict] = []
    for jornada in MASS_TRANSFORMATION_RULE["jornadas_esperadas"]:
        values = {key: series[jornada] for key, series in variables.items()}
        dm_fresh = values[("estiércol fresco", "materia seca")]
        dm_precomp = values[("estiércol precompostado", "materia seca")]
        ash_fresh = values[("estiércol fresco", "cenizas")]
        ash_precomp = values[("estiércol precompostado", "cenizas")]
        if not all(0 < value <= 100 for value in (dm_fresh, dm_precomp, ash_fresh, ash_precomp)):
            raise ValueError(f"Materia seca o cenizas fuera del intervalo físico en {jornada}")
        retention = ash_fresh / ash_precomp
        mass_ratio = retention * (dm_fresh / dm_precomp)
        journey_rows.append({
            "tipo_fila": "jornada", "jornada": jornada,
            "materia_seca_fresco": _fmt(dm_fresh),
            "materia_seca_precompostado": _fmt(dm_precomp),
            "cenizas_fresco": _fmt(ash_fresh),
            "cenizas_precompostado": _fmt(ash_precomp),
            "dry_matter_retention_ratio": _fmt(retention),
            "mass_ratio_precomp_over_fresh": _fmt(mass_ratio),
            "mass_loss_pct": _fmt((1.0 - mass_ratio) * 100.0),
            "estado": "elegible", "jornadas_elegibles": "", "numero_jornadas": "",
            "mass_ratio_integrado": "", "mass_loss_pct_integrado": "",
            "estado_integracion": "",
        })
    factors = [float(row["mass_ratio_precomp_over_fresh"]) for row in journey_rows]
    integrated = statistics.fmean(factors)
    summary = {
        "tipo_fila": "integracion", "jornada": "", "materia_seca_fresco": "",
        "materia_seca_precompostado": "", "cenizas_fresco": "",
        "cenizas_precompostado": "", "dry_matter_retention_ratio": "",
        "mass_ratio_precomp_over_fresh": "", "mass_loss_pct": "", "estado": "",
        "jornadas_elegibles": ";".join(row["jornada"] for row in journey_rows),
        "numero_jornadas": str(len(journey_rows)), "mass_ratio_integrado": _fmt(integrated),
        "mass_loss_pct_integrado": _fmt((1.0 - integrated) * 100.0),
        "estado_integracion": "final",
    }
    return journey_rows + [summary]


def _report(rows: list[dict], mass_rows: list[dict]) -> str:
    lines = [
        "# Auditoría de integración estadística experimental M1–M3", "",
        "Los estimadores definitivos de los sólidos integran M1, M2 y M3. El nitrógeno total Kjeldahl de aguas verdes y purines integra M2 y M3. La especiación de M1 se conserva en la ingestión para trazabilidad.", "",
        "Cada jornada elegible aporta el mismo peso temporal. La desviación estándar (DE) entre jornadas describe la dispersión de sus promedios, separada de la variabilidad intrajornada. Las comparaciones son descriptivas.", "",
        "Esta auditoría verifica la capa experimental. La vigencia y coherencia del inventario y sus impactos se comprueban mediante la validación transversal del ACV.", "",
        "| Material | Variable | Unidad | M1 | M2 | M3 | Estimador integrado | DE entre jornadas | Estado |",
        "|---|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        values = dict(item.split("=", 1) for item in row["promedios_jornada"].split(";") if item)
        by_journey = [significant(float(values[j]), 4) if j in values else "—" for j in SOLID_JOURNEYS]
        value = row["valor_integrado"]
        sd = row["desviacion_estandar_entre_jornadas"]
        if value and sd and float(sd) > 0:
            estimate, dispersion = estimate_with_uncertainty(float(value), float(sd)).split(" ± ")
        else:
            estimate = significant(float(value), 4) if value else "—"
            dispersion = significant(float(sd), 2) if sd else "—"
        status = "Descriptivo" if row["estado_integracion"] == "solo_caracterizacion" else "Definitivo"
        lines.append("| " + " | ".join([
            row["material"], row["variable"], row["unidad"], *by_journey, estimate, dispersion, status,
        ]) + " |")

    for label, journey_field, integrated_field in (
        ("Razón de masa húmeda (kg/kg)", "mass_ratio_precomp_over_fresh", "mass_ratio_integrado"),
        ("Pérdida de masa húmeda (%)", "mass_loss_pct", "mass_loss_pct_integrado"),
    ):
        values = [float(row[journey_field]) for row in mass_rows[:-1]]
        estimate, dispersion = estimate_with_uncertainty(
            float(mass_rows[-1][integrated_field]), statistics.stdev(values)
        ).split(" ± ")
        lines.append("| " + " | ".join([
            "Fresco → precompostado", label, "—",
            *(significant(value, 4) for value in values), estimate, dispersion, "Definitivo",
        ]) + " |")
    lines += [
        "", "El factor de masa se calcula por jornada a partir de materia seca y cenizas. La pérdida integrada se deriva del promedio de los factores.", "",
        "En M3 se conservaron en la ingestión las observaciones de BI31 y BI32 y se excluyeron del promedio de cenizas y sólidos volátiles. La tercera compuesta de precompostado aporta BI33 con el mismo peso que las otras dos compuestas.", "",
        "El N del precompostado conserva su base analítica de material acondicionado por CIA a 80 °C durante 48 h. Su uso previsto es el contraste experimental en A2. Densidad, carbono y relación C/N se presentan como caracterización descriptiva.", "",
    ]
    return "\n".join(lines)


def _write(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    source_rows = _read_source()
    rows = [_build_row(rule, source_rows) for rule in INTEGRATION_RULES]
    mass_rows = build_mass_transformation_rows(source_rows)
    report = _report(rows, mass_rows)
    _write(OUTPUT, FIELDNAMES, rows)
    _write(MASS_TRANSFORMATION_OUTPUT, MASS_TRANSFORMATION_FIELDS, mass_rows)
    REPORT.write_text(report, encoding="utf-8", newline="\n")
    print(f"Generadas {len(rows)} filas en {OUTPUT.relative_to(ROOT)}")
    print(f"Generadas {len(mass_rows)} filas en {MASS_TRANSFORMATION_OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
