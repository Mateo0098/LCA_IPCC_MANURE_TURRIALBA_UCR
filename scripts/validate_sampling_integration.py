"""Verifica aritméticamente la integración experimental desde sus entradas."""

from __future__ import annotations

import csv
import hashlib
import math
from pathlib import Path

from build_sampling_integration import MASS_TRANSFORMATION_OUTPUT, OUTPUT, SOURCE


SOLIDS = ("estiércol fresco", "estiércol precompostado")
SOLID_VARIABLES = ("N total", "humedad", "materia seca", "cenizas", "sólidos volátiles")
LIQUIDS = ("aguas verdes", "purines")
JOURNEYS = ("M1", "M2", "M3")
PROTECTED_ACV = (
    "acv_parametros_escenario_etapa.csv", "masa_total_escenario_etapa.csv",
    "ACV_resumen_emisiones.csv", "acv_impacto_por_etapa_escenario.csv",
    "acv_impacto_total_por_escenario.csv",
)


def _rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _index(rows: list[dict], *fields: str) -> dict[tuple, dict]:
    indexed = {}
    for row in rows:
        key = tuple(row[field] for field in fields)
        if key in indexed:
            raise ValueError(f"Identificador duplicado en validación: {key}")
        indexed[key] = row
    return indexed


def _close(actual: object, expected: float, label: object) -> None:
    if not math.isclose(float(actual), expected, rel_tol=1e-13, abs_tol=1e-15):
        raise ValueError(f"{label}: observado {actual}, esperado {expected}")


def validate_estimates(summaries: list[dict], estimates: list[dict], mass_rows: list[dict]) -> None:
    source = _index(summaries, "jornada", "material", "variable")
    output = _index(estimates, "material", "variable")
    specs = {
        (m, v): (JOURNEYS, "gravimetría", False)
        for m in SOLIDS for v in SOLID_VARIABLES
    }
    specs.update({
        (SOLIDS[0], "N total"): (JOURNEYS, "Kjeldahl", False),
        (SOLIDS[1], "N total"): (JOURNEYS, "Dumas (combustión seca)", False),
        **{(m, "N total"): (("M2", "M3"), "Kjeldahl", False) for m in LIQUIDS},
        **{(m, "densidad"): (JOURNEYS, "densidad reportada", True) for m in LIQUIDS},
        **{(SOLIDS[1], v): (JOURNEYS, "Dumas (combustión seca)", True)
           for v in ("carbono", "relación C/N")},
    })
    if output.keys() != specs.keys():
        raise ValueError("Variables experimentales integradas incompletas o inesperadas")

    for (material, variable), (journeys, method, descriptive) in specs.items():
        key = (material, variable)
        row = output[key]
        expected_usage = "solo_caracterizacion" if descriptive else "elegible"
        expected_state = "solo_caracterizacion" if descriptive else "final"
        values = {}
        for journey in journeys:
            source_row = source.get((journey, *key))
            if descriptive and source_row is None:
                continue
            if (source_row is None or source_row["metodo"] != method
                    or source_row["uso_modelo"] != expected_usage):
                raise ValueError(f"{key}: falta una jornada compatible: {journey}")
            values[journey] = float(source_row["promedio_jornada"])
        if material in LIQUIDS and variable == "N total" and ("M1", *key) in source:
            raise ValueError(f"{key}: N total M1 fue reconstruido")
        metadata = (row["estado_integracion"], row["jornadas_elegibles"], row["numero_jornadas_elegibles"])
        if metadata != (expected_state, ";".join(values), str(len(values))):
            raise ValueError(f"{key}: estado o jornadas elegibles incorrectos: {metadata}")
        units = {source[(journey, *key)]["unidad"] for journey in values}
        if variable in {"N total", "carbono"} and "%" in units:
            units.remove("%")
            units.add("% masa")
        if variable == "relación C/N" and "Relación" in units:
            units.remove("Relación")
            units.add("adimensional")
        if row["metodo_o_compatibilidad"] != method or (units and units != {row["unidad"]}):
            raise ValueError(f"{key}: método o unidad de la integración incompatible")
        reported = [item.split("=", 1) for item in row["promedios_jornada"].split(";") if item]
        if [j for j, _ in reported] != list(values):
            raise ValueError(f"{key}: orden, duplicación o ausencia de jornadas en promedios publicados")
        for j, reported_value in reported:
            _close(reported_value, values[j], (j, *key))
        if not values:
            if row["valor_integrado"] or row["desviacion_estandar_entre_jornadas"]:
                raise ValueError(f"{key}: estimador o dispersión sin datos")
            continue
        mean = math.fsum(values.values()) / len(values)
        _close(row["valor_integrado"], mean, key)
        _close(row["minimo_entre_jornadas"], min(values.values()), (*key, "mínimo"))
        _close(row["maximo_entre_jornadas"], max(values.values()), (*key, "máximo"))
        sd = row["desviacion_estandar_entre_jornadas"]
        if len(values) > 1:
            variance = math.fsum((value - mean) ** 2 for value in values.values()) / (len(values) - 1)
            _close(sd, math.sqrt(variance), (*key, "DE"))
        elif sd:
            raise ValueError(f"{key}: desviación con una sola jornada")

    mass = _index(mass_rows, "tipo_fila", "jornada")
    if mass.keys() != {("jornada", j) for j in JOURNEYS} | {("integracion", "")}:
        raise ValueError("Transformación de masa incompleta o inesperada")
    factor_by_journey = []
    for journey in JOURNEYS:
        row = mass[("jornada", journey)]
        dm_f, dm_p, ash_f, ash_p = (
            float(source[(journey, material, variable)]["promedio_jornada"])
            for variable in ("materia seca", "cenizas") for material in SOLIDS
        )
        for field, value in zip(
            ("materia_seca_fresco", "materia_seca_precompostado", "cenizas_fresco", "cenizas_precompostado"),
            (dm_f, dm_p, ash_f, ash_p),
            strict=True,
        ):
            _close(row[field], value, (journey, field))
        factor = (dm_f * ash_f) / (dm_p * ash_p)
        _close(row["dry_matter_retention_ratio"], ash_f / ash_p, (journey, "retención de materia seca"))
        _close(row["mass_ratio_precomp_over_fresh"], factor, (journey, "factor de masa"))
        _close(row["mass_loss_pct"], 100 * (1 - factor), (journey, "pérdida de masa"))
        factor_by_journey.append(factor)
    combined = mass[("integracion", "")]
    if (combined["estado_integracion"], combined["jornadas_elegibles"], combined["numero_jornadas"]) != ("final", ";".join(JOURNEYS), "3"):
        raise ValueError("Transformación integrada sin las tres jornadas válidas")
    factor = math.fsum(factor_by_journey) / len(factor_by_journey)
    _close(combined["mass_ratio_integrado"], factor, "factor integrado")
    _close(combined["mass_loss_pct_integrado"], 100 * (1 - factor), "pérdida integrada")


def main() -> None:
    protected = [SOURCE.parent / filename for filename in PROTECTED_ACV]
    before = {path: hashlib.sha256(path.read_bytes()).digest() for path in protected}
    validate_estimates(_rows(SOURCE), _rows(OUTPUT), _rows(MASS_TRANSFORMATION_OUTPUT))
    after = {path: hashlib.sha256(path.read_bytes()).digest() for path in protected}
    if after != before:
        raise RuntimeError("Los archivos protegidos del ACV cambiaron durante la validación")
    print("VALIDACIÓN CORRECTA: 12 estimadores definitivos, 4 descriptivos y transformación M1–M3. Archivos del ACV íntegros.")


if __name__ == "__main__":
    main()
