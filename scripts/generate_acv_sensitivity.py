"""Sensibilidad determinística de la corrida definitiva del ACV.

La evaluación reutiliza el inventario productivo y la caracterización EF 3.1 en
memoria. No modifica los parámetros, las emisiones ni los impactos canónicos.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "lca-ipcc-manure-sensitivity"
import matplotlib.pyplot as plt
import pandas as pd

from compute_acv_impact_equivalents import (
    CLIMATE_COMPONENTS,
    compute_impacts,
    load_factors,
    load_functional_reference,
)
from compute_operational_inventory import build_inventory, load_parameters
from imn_operational_factors import add_operational_emissions, load_imn_factors
from reactive_n_ledger import productive_emission_rows
from scientific_numeric_presentation import axis_tick, fixed, significant


ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "processed"
OUTPUT = ROOT / "outputs" / "sensibilidad_acv"
CANONICAL_STAGE_IMPACTS = PROCESSED / "acv_impacto_por_etapa_escenario.csv"
CANONICAL_SCENARIO_IMPACTS = PROCESSED / "acv_impacto_total_por_escenario.csv"
SENSITIVITY_STAGE_IMPACTS = OUTPUT / "sensibilidad_impactos_por_etapa.csv"
SENSITIVITY_SCENARIO_IMPACTS = OUTPUT / "sensibilidad_impactos_por_escenario.csv"
SENSITIVITY_COMPARISON = OUTPUT / "sensibilidad_comparacion_escenarios.csv"
SENSITIVITY_EXPLORATION = OUTPUT / "sensibilidad_comparacion_ampliada.csv"
SENSITIVITY_THRESHOLD = OUTPUT / "sensibilidad_umbral_mcf.csv"
SENSITIVITY_PUMP = OUTPUT / "sensibilidad_bombeo.csv"
SENSITIVITY_FIGURE = OUTPUT / "figura_sensibilidad_climatica.png"
SENSITIVITY_MANIFEST = OUTPUT / "README.md"
SENSITIVITY_PROVENANCE = OUTPUT / "vigencia_sensibilidad.json"
REFERENCE_B0 = 0.24
REFERENCE_MCF = 38.0
LIQUID_STAGES = (("A", 3), ("B", 1))
MCF_SCREENING_VALUES = (0.0, 19.0, 38.0, 57.0, 76.0, 100.0)
MCF_NEAR_CROSSING = (1.5, 2.0, 2.25, 2.4, 2.5, 2.6, 2.65, 2.7, 2.8, 2.9, 3.0, 3.25, 3.5, 4.0)
B0_VALUES = (0.204, REFERENCE_B0, 0.276)
THRESHOLD_B0_ORDER = (REFERENCE_B0, B0_VALUES[0], B0_VALUES[2])
PUMP_FIELD_OVERRIDES = {"pump_washes_per_day": 2 / 3, "pump_wash_minutes": 7.0}
MASSES = PROCESSED / "masa_total_escenario_etapa.csv"
FACTORS = PROCESSED / "acv_factores_equivalencia.csv"
RESOURCES = PROCESSED / "acv_inventario_recursos_operativos.csv"
CLIMATE = "impacto_calentamiento_global_kg_co2eq"
IMPACT_COLUMNS = {
    "Cambio climático": ("impacto_calentamiento_global_kg_co2eq", "kg CO₂-eq/año"),
    "Eutrofización terrestre": ("impacto_eutrofizacion_terrestre_mol_neq", "mol N-eq/año"),
    "Eutrofización marina": ("impacto_eutrofizacion_marina_kg_neq", "kg N-eq/año"),
}
CANONICAL_INPUTS = (
    MASSES,
    FACTORS,
    RESOURCES,
    PROCESSED / "acv_parametros_escenario_etapa.csv",
    PROCESSED / "acv_parametros_operativos.csv",
    PROCESSED / "acv_factores_imn_recursos_operativos.csv",
    PROCESSED / "reactive_n_ledger.csv",
    PROCESSED / "reactive_n_ledger_parameters.csv",
    PROCESSED / "ipcc_sistemas_manejo_estiercol_factores.csv",
    PROCESSED / "ipcc_sistema_manejo_por_etapa.csv",
    PROCESSED / "ipcc_factores_manejo_overrides_etapa.csv",
    PROCESSED / "ACV_resumen_emisiones.csv",
)
CANONICAL_GUARDS = (*CANONICAL_INPUTS, CANONICAL_STAGE_IMPACTS, CANONICAL_SCENARIO_IMPACTS)
SENSITIVITY_CODE = tuple(ROOT / "scripts" / name for name in (
    "generate_acv_sensitivity.py", "reactive_n_ledger.py", "ecuaciones_acv.py",
    "acv_factores_manejo_estiercol.py", "acv_masa_seca.py", "acv_parametros_etapa.py",
    "compute_acv_impact_equivalents.py", "compute_operational_inventory.py",
    "imn_operational_factors.py", "scientific_numeric_presentation.py",
))
FRESHNESS_REL_TOL = 1e-11
FRESHNESS_ABS_TOL = 1e-12


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _artifact_hash(path: Path) -> str:
    # Git puede convertir los saltos de línea al extraer texto en Windows.
    data = path.read_bytes()
    if path.suffix in {".csv", ".py", ".md", ".svg"}:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def _operational_case(*, field_pump: bool = False) -> pd.DataFrame:
    if not field_pump:
        return pd.read_csv(RESOURCES)
    parameters = load_parameters() | PUMP_FIELD_OVERRIDES
    inventory = build_inventory(
        parameters,
        load_functional_reference(MASSES),
        washing_period="Alternativa energética comunicada en campo en 2026",
    )
    return add_operational_emissions(inventory, load_imn_factors())


def _impact_case(
    *, b0: float | None = None, liquid_mcf: float | None = None,
    resources: pd.DataFrame | None = None,
) -> pd.DataFrame:
    mcf = None
    if liquid_mcf is not None:
        mcf = {key: liquid_mcf for key in LIQUID_STAGES}
    emission_rows = productive_emission_rows(
        b0_m3_ch4_per_kg_vs=b0,
        mcf_overrides_pct=mcf,
    )
    return characterize_emissions(
        emission_rows, load_functional_reference(MASSES),
        _operational_case() if resources is None else resources,
    )


def characterize_emissions(
    emission_rows: dict[tuple[str, int], dict[str, float | int]],
    reference: float,
    resources: pd.DataFrame,
) -> pd.DataFrame:
    emissions = pd.DataFrame(emission_rows.values()).sort_values(["Escenario", "Etapa"])
    emission_columns = [column for column in emissions if column not in {"Escenario", "Etapa"}]
    emissions[emission_columns] = emissions[emission_columns].apply(
        pd.to_numeric, errors="coerce"
    ).fillna(0.0)
    factors = load_factors(FACTORS)
    return compute_impacts(emissions, factors, reference, resources)


def _case_definitions(*, extended: bool = False) -> list[dict[str, object]]:
    cases: list[dict[str, object]] = []
    mcf_values = MCF_SCREENING_VALUES + MCF_NEAR_CROSSING if extended else MCF_SCREENING_VALUES
    for value in sorted(mcf_values):
        cases.append({
            "id": f"MCF_{value:g}",
            "factor": "MCF del almacenamiento líquido",
            "case": "Referencia" if value == REFERENCE_MCF else f"Exploración {axis_tick(value)} %",
            "value": value,
            "unit": "%",
            "b0": REFERENCE_B0,
            "mcf": value,
            "mode": "Un factor",
        })
    for label, value in (("−15 %", B0_VALUES[0]), ("Referencia", B0_VALUES[1]), ("+15 %", B0_VALUES[2])):
        cases.append({
            "id": f"B0_{value:.3f}",
            "factor": "Potencial máximo de producción de metano (B₀)",
            "case": label,
            "value": value,
            "unit": "m³ CH₄/kg SV",
            "b0": value,
            "mcf": REFERENCE_MCF,
            "mode": "Un factor",
        })
    if extended:
        for b0 in (B0_VALUES[0], B0_VALUES[2]):
            for mcf in sorted(set(MCF_SCREENING_VALUES + MCF_NEAR_CROSSING) - {REFERENCE_MCF}):
                cases.append({
                    "id": f"MCF_{mcf:g}_B0_{b0:.3f}",
                    "factor": "MCF y B₀",
                    "case": f"MCF {axis_tick(mcf)} % y B₀ {fixed(b0, 3)}",
                    "value": mcf, "unit": "%", "b0": b0, "mcf": mcf,
                    "mode": "Exploración conjunta",
                })
        cases.append({
            "id": "Bombeo_campo", "factor": "Electricidad de bombeo",
            "case": "Dos lavados cada tres días, siete minutos por lavado",
            "value": 7.0, "unit": "min/lavado", "b0": REFERENCE_B0,
            "mcf": REFERENCE_MCF, "mode": "Perturbación operativa",
        })
    return cases


def _freshness_error(detail: str) -> RuntimeError:
    return RuntimeError(
        "Los resultados de sensibilidad climática están incompletos, son incompatibles "
        f"o no corresponden al ACV canónico vigente: {detail} "
        "Regenerarlos antes del manuscrito con: "
        "python scripts/generate_acv_sensitivity.py"
    )


def _require_columns(frame: pd.DataFrame, required: set[str], label: str) -> None:
    missing = sorted(required - set(frame.columns))
    if missing:
        raise _freshness_error(f"{label} no contiene las columnas requeridas {missing}.")


def _finite_float(value: object, context: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise _freshness_error(f"{context} no es numérico: {value!r}.") from exc
    if not math.isfinite(number):
        raise _freshness_error(f"{context} no es finito: {value!r}.")
    return number


def _assert_fresh_close(actual: object, expected: object, context: str) -> float:
    actual_number = _finite_float(actual, context)
    expected_number = _finite_float(expected, f"referencia canónica de {context}")
    if not math.isclose(
        actual_number,
        expected_number,
        rel_tol=FRESHNESS_REL_TOL,
        abs_tol=FRESHNESS_ABS_TOL,
    ):
        raise _freshness_error(
            f"{context} difiere del valor canónico "
            f"({actual_number!r} frente a {expected_number!r})."
        )
    return abs(actual_number - expected_number)


def _provenance_payload(
    *,
    canonical_stage_path: Path,
    canonical_scenario_path: Path,
    sensitivity_stage_path: Path,
    sensitivity_scenario_path: Path,
    comparison_path: Path,
    threshold_path: Path,
    figure_path: Path,
) -> dict[str, object]:
    output_dir = figure_path.parent
    return {
        "schema_version": 2,
        "reference_parameters": {
            "mcf_pct": REFERENCE_MCF,
            "b0_m3_ch4_per_kg_sv": REFERENCE_B0,
            "bombeo_campo": PUMP_FIELD_OVERRIDES,
        },
        "canonical_sha256": {
            "stage_impacts": _artifact_hash(canonical_stage_path),
            "scenario_impacts": _artifact_hash(canonical_scenario_path),
            **{path.name: _artifact_hash(path) for path in CANONICAL_INPUTS},
        },
        "calculation_sha256": {path.name: _artifact_hash(path) for path in SENSITIVITY_CODE},
        "sensitivity_sha256": {
            "stage_impacts": _artifact_hash(sensitivity_stage_path),
            "scenario_impacts": _artifact_hash(sensitivity_scenario_path),
            "comparison": _artifact_hash(comparison_path),
            "threshold": _artifact_hash(threshold_path),
            "climate_figure_png": sha256(figure_path),
            "climate_figure_svg": _artifact_hash(figure_path.with_suffix(".svg")),
            "exploration": _artifact_hash(output_dir / SENSITIVITY_EXPLORATION.name),
            "pump": _artifact_hash(output_dir / SENSITIVITY_PUMP.name),
            "manifest": _artifact_hash(output_dir / SENSITIVITY_MANIFEST.name),
        },
    }


def write_sensitivity_provenance(
    *,
    provenance_path: Path = SENSITIVITY_PROVENANCE,
    canonical_stage_path: Path = CANONICAL_STAGE_IMPACTS,
    canonical_scenario_path: Path = CANONICAL_SCENARIO_IMPACTS,
    sensitivity_stage_path: Path = SENSITIVITY_STAGE_IMPACTS,
    sensitivity_scenario_path: Path = SENSITIVITY_SCENARIO_IMPACTS,
    comparison_path: Path = SENSITIVITY_COMPARISON,
    threshold_path: Path = SENSITIVITY_THRESHOLD,
    figure_path: Path = SENSITIVITY_FIGURE,
) -> None:
    """Registra huellas de la corrida sin recalcular el modelo científico."""

    payload = _provenance_payload(
        canonical_stage_path=canonical_stage_path,
        canonical_scenario_path=canonical_scenario_path,
        sensitivity_stage_path=sensitivity_stage_path,
        sensitivity_scenario_path=sensitivity_scenario_path,
        comparison_path=comparison_path,
        threshold_path=threshold_path,
        figure_path=figure_path,
    )
    provenance_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def validate_sensitivity_freshness(
    *,
    provenance_path: Path = SENSITIVITY_PROVENANCE,
    canonical_stage_path: Path = CANONICAL_STAGE_IMPACTS,
    canonical_scenario_path: Path = CANONICAL_SCENARIO_IMPACTS,
    sensitivity_stage_path: Path = SENSITIVITY_STAGE_IMPACTS,
    sensitivity_scenario_path: Path = SENSITIVITY_SCENARIO_IMPACTS,
    comparison_path: Path = SENSITIVITY_COMPARISON,
    threshold_path: Path = SENSITIVITY_THRESHOLD,
    figure_path: Path = SENSITIVITY_FIGURE,
) -> dict[str, float]:
    """Comprueba que la sensibilidad pertenece a los impactos canónicos vigentes.

    La tolerancia relativa de 1e-11 y la absoluta de 1e-12 solo absorben ruido
    de punto flotante de doble precisión. Los valores internos no se redondean.
    """

    paths = {
        "registro de vigencia": provenance_path,
        "impactos canónicos por etapa": canonical_stage_path,
        "impactos canónicos por escenario": canonical_scenario_path,
        "sensibilidad por etapa": sensitivity_stage_path,
        "sensibilidad por escenario": sensitivity_scenario_path,
        "comparación de sensibilidad": comparison_path,
        "umbral MCF": threshold_path,
        "figura climática": figure_path,
        "figura climática SVG": figure_path.with_suffix(".svg"),
        **{
            path.name: figure_path.parent / path.name
            for path in (SENSITIVITY_EXPLORATION, SENSITIVITY_PUMP, SENSITIVITY_MANIFEST)
        },
        **{path.name: path for path in (*CANONICAL_INPUTS, *SENSITIVITY_CODE)},
    }
    missing = [f"{label}: {path}" for label, path in paths.items() if not path.is_file()]
    if missing:
        raise _freshness_error("faltan archivos requeridos: " + "; ".join(missing) + ".")

    try:
        provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise _freshness_error(f"el registro de vigencia no es legible: {exc}.") from exc
    expected_provenance = _provenance_payload(
        canonical_stage_path=canonical_stage_path,
        canonical_scenario_path=canonical_scenario_path,
        sensitivity_stage_path=sensitivity_stage_path,
        sensitivity_scenario_path=sensitivity_scenario_path,
        comparison_path=comparison_path,
        threshold_path=threshold_path,
        figure_path=figure_path,
    )
    if provenance != expected_provenance:
        raise _freshness_error(
            "las huellas del registro de vigencia no coinciden con los impactos "
            "canónicos o con los productos de sensibilidad presentes."
        )

    canonical_stage = pd.read_csv(canonical_stage_path)
    canonical_scenario = pd.read_csv(canonical_scenario_path)
    stage = pd.read_csv(sensitivity_stage_path, encoding="utf-8-sig")
    scenario = pd.read_csv(sensitivity_scenario_path, encoding="utf-8-sig")
    comparison = pd.read_csv(comparison_path, encoding="utf-8-sig")
    exploration = pd.read_csv(figure_path.parent / SENSITIVITY_EXPLORATION.name, encoding="utf-8-sig")
    threshold = pd.read_csv(threshold_path, encoding="utf-8-sig")

    impact_columns = {category: column for category, (column, _unit) in IMPACT_COLUMNS.items()}
    impact_units = {category: unit for category, (_column, unit) in IMPACT_COLUMNS.items()}
    categories = set(impact_columns)
    expected_stages = {("A", stage_number) for stage_number in range(1, 5)} | {
        ("B", stage_number) for stage_number in range(1, 3)
    }
    expected_scenarios = {"A", "B"}

    _require_columns(
        canonical_stage,
        {"Escenario", "Etapa", *impact_columns.values()},
        "la salida canónica por etapa",
    )
    _require_columns(
        canonical_scenario,
        {"Escenario", *impact_columns.values()},
        "la salida canónica por escenario",
    )
    canonical_stage_keys = {
        (str(row.Escenario), int(row.Etapa))
        for row in canonical_stage[["Escenario", "Etapa"]].itertuples(index=False)
    }
    if canonical_stage_keys != expected_stages or len(canonical_stage) != len(expected_stages):
        raise _freshness_error("la salida canónica no contiene exactamente las seis etapas A1–B2.")
    canonical_scenarios = set(canonical_scenario["Escenario"].astype(str))
    if canonical_scenarios != expected_scenarios or len(canonical_scenario) != 2:
        raise _freshness_error("la salida canónica no contiene exactamente los escenarios A y B.")

    common_columns = {
        "Caso",
        "Factor evaluado",
        "Caso del factor",
        "Valor del parámetro",
        "Unidad del parámetro",
        "Categoría de impacto",
        "Modalidad",
        "MCF (%)",
        "B₀ (m³ CH₄/kg SV)",
    }
    _require_columns(
        stage,
        common_columns | {"Escenario", "Etapa", "Impacto", "Unidad del impacto"},
        "la sensibilidad por etapa",
    )
    _require_columns(
        scenario,
        common_columns | {"Escenario", "Impacto", "Unidad del impacto"},
        "la sensibilidad por escenario",
    )
    _require_columns(
        comparison,
        common_columns
        | {
            "Impacto escenario A",
            "Impacto escenario B",
            "Diferencia B − A",
            "Unidad del impacto",
        },
        "la comparación de sensibilidad",
    )

    _require_columns(exploration, set(comparison.columns), "la comparación ampliada")
    summary_cases = {item["id"] for item in _case_definitions()}
    if set(comparison["Caso"]) != summary_cases or set(exploration["Caso"]) & summary_cases:
        raise _freshness_error("la separación de los casos principales y ampliados es incompatible.")
    comparison = pd.concat([comparison, exploration], ignore_index=True)
    definitions = {str(item["id"]): item for item in _case_definitions(extended=True)}
    case_ids = set(definitions)
    expected_stage_keys = {
        (case_id, scenario_key, f"{scenario_key}{stage_number}", category)
        for case_id in case_ids
        for scenario_key, stage_number in expected_stages
        for category in categories
    }
    actual_stage_keys = set(
        zip(
            stage["Caso"].astype(str),
            stage["Escenario"].astype(str),
            stage["Etapa"].astype(str),
            stage["Categoría de impacto"].astype(str),
        )
    )
    if actual_stage_keys != expected_stage_keys or len(stage) != len(expected_stage_keys):
        raise _freshness_error(
            "la sensibilidad por etapa tiene una categoría, etapa, caso o clave duplicada faltante."
        )
    expected_scenario_keys = {
        (case_id, scenario_key, category)
        for case_id in case_ids
        for scenario_key in expected_scenarios
        for category in categories
    }
    actual_scenario_keys = set(
        zip(
            scenario["Caso"].astype(str),
            scenario["Escenario"].astype(str),
            scenario["Categoría de impacto"].astype(str),
        )
    )
    if actual_scenario_keys != expected_scenario_keys or len(scenario) != len(expected_scenario_keys):
        raise _freshness_error(
            "la sensibilidad por escenario tiene una categoría, escenario, caso o clave duplicada faltante."
        )
    expected_comparison_keys = {
        (case_id, category) for case_id in case_ids for category in categories
    }
    actual_comparison_keys = set(
        zip(
            comparison["Caso"].astype(str),
            comparison["Categoría de impacto"].astype(str),
        )
    )
    if actual_comparison_keys != expected_comparison_keys or len(comparison) != len(
        expected_comparison_keys
    ):
        raise _freshness_error(
            "la comparación tiene una categoría, caso o clave duplicada faltante."
        )

    for case_id, definition in definitions.items():
        for frame_label, frame in (
            ("sensibilidad por etapa", stage),
            ("sensibilidad por escenario", scenario),
            ("comparación", comparison),
        ):
            rows = frame[frame["Caso"].astype(str).eq(case_id)]
            for column, expected in (
                ("Factor evaluado", definition["factor"]),
                ("Caso del factor", definition["case"]),
                ("Unidad del parámetro", definition["unit"]),
                ("Modalidad", definition["mode"]),
            ):
                if not rows[column].astype(str).eq(str(expected)).all():
                    raise _freshness_error(
                        f"{frame_label}, caso {case_id}, contiene metadatos incompatibles en {column}."
                    )
            for column, key in (("Valor del parámetro", "value"), ("MCF (%)", "mcf"),
                                ("B₀ (m³ CH₄/kg SV)", "b0")):
                for value in rows[column]:
                    _assert_fresh_close(value, definition[key], f"{column} de {frame_label}, caso {case_id}")
            for category, unit in impact_units.items():
                category_rows = rows[rows["Categoría de impacto"].eq(category)]
                if not category_rows["Unidad del impacto"].astype(str).eq(unit).all():
                    raise _freshness_error(
                        f"{frame_label}, caso {case_id}, usa una unidad incompatible para {category}."
                    )

    canonical_stage_index = canonical_stage.set_index(["Escenario", "Etapa"])
    canonical_scenario_index = canonical_scenario.set_index("Escenario")
    reference_case_ids = ("MCF_38", "B0_0.240")
    maximum_stage_error = 0.0
    maximum_scenario_error = 0.0
    maximum_comparison_error = 0.0
    for case_id in reference_case_ids:
        for scenario_key, stage_number in sorted(expected_stages):
            for category, canonical_column in impact_columns.items():
                row = stage[
                    stage["Caso"].eq(case_id)
                    & stage["Escenario"].eq(scenario_key)
                    & stage["Etapa"].eq(f"{scenario_key}{stage_number}")
                    & stage["Categoría de impacto"].eq(category)
                ].iloc[0]
                error = _assert_fresh_close(
                    row["Impacto"],
                    canonical_stage_index.loc[(scenario_key, stage_number), canonical_column],
                    f"{case_id}, {scenario_key}{stage_number}, {category}",
                )
                maximum_stage_error = max(maximum_stage_error, error)
        for category, canonical_column in impact_columns.items():
            comparison_row = comparison[
                comparison["Caso"].eq(case_id)
                & comparison["Categoría de impacto"].eq(category)
            ].iloc[0]
            values: dict[str, float] = {}
            for scenario_key in sorted(expected_scenarios):
                scenario_row = scenario[
                    scenario["Caso"].eq(case_id)
                    & scenario["Escenario"].eq(scenario_key)
                    & scenario["Categoría de impacto"].eq(category)
                ].iloc[0]
                canonical_value = canonical_scenario_index.loc[scenario_key, canonical_column]
                error = _assert_fresh_close(
                    scenario_row["Impacto"],
                    canonical_value,
                    f"{case_id}, escenario {scenario_key}, {category}",
                )
                maximum_scenario_error = max(maximum_scenario_error, error)
                comparison_value = comparison_row[f"Impacto escenario {scenario_key}"]
                error = _assert_fresh_close(
                    comparison_value,
                    canonical_value,
                    f"comparación {case_id}, escenario {scenario_key}, {category}",
                )
                maximum_comparison_error = max(maximum_comparison_error, error)
                values[scenario_key] = _finite_float(comparison_value, "impacto comparado")
            _assert_fresh_close(
                comparison_row["Diferencia B − A"],
                values["B"] - values["A"],
                f"diferencia B − A de {case_id}, {category}",
            )

    _require_columns(
        threshold,
        {"B₀ (m³ CH₄/kg SV)", "Existe inversión", "MCF crítico (%)"},
        "la tabla de umbrales MCF",
    )
    if tuple(threshold["B₀ (m³ CH₄/kg SV)"]) != THRESHOLD_B0_ORDER:
        raise _freshness_error("la tabla de umbrales no contiene los tres valores de B₀.")
    threshold_error = 0.0
    climate = comparison[comparison["Categoría de impacto"].eq("Cambio climático")]
    for b0, result in threshold.set_index("B₀ (m³ CH₄/kg SV)").iterrows():
        endpoints = climate[climate["B₀ (m³ CH₄/kg SV)"].eq(b0)].set_index("MCF (%)")
        at_zero, at_hundred = (
            float(endpoints.loc[value, "Diferencia B − A"]) for value in (0.0, 100.0)
        )
        expected = _domain_root(at_zero, at_hundred)
        reversal = "Sí" if at_zero * at_hundred < 0.0 else "No"
        if result["Existe inversión"] != reversal:
            raise _freshness_error(f"clasificación del umbral incompatible para B₀={b0}.")
        if expected is None:
            if pd.notna(result["MCF crítico (%)"]):
                raise _freshness_error(f"se informó un umbral sin cruce único para B₀={b0}.")
        else:
            error = _assert_fresh_close(result["MCF crítico (%)"], expected, f"MCF crítico con B₀={b0}")
            threshold_error = max(threshold_error, error)

    return {
        "maximum_stage_error": maximum_stage_error,
        "maximum_scenario_error": maximum_scenario_error,
        "maximum_comparison_error": maximum_comparison_error,
        "threshold_error": threshold_error,
    }


def _totals(impacts: pd.DataFrame) -> pd.DataFrame:
    columns = [column for column, _ in IMPACT_COLUMNS.values()]
    return impacts.groupby("Escenario", as_index=False)[columns].sum().sort_values("Escenario")


def _lower_scenario(a: float, b: float, tolerance: float = 1e-12) -> str:
    if abs(b - a) <= tolerance * max(1.0, abs(a), abs(b)):
        return "Empate numérico"
    return "A" if a < b else "B"


def _validate_central(central: pd.DataFrame) -> float:
    official = pd.read_csv(CANONICAL_STAGE_IMPACTS)
    official = official.sort_values(["Escenario", "Etapa"]).reset_index(drop=True)
    central = central.sort_values(["Escenario", "Etapa"]).reset_index(drop=True)
    if list(zip(official["Escenario"], official["Etapa"])) != list(zip(central["Escenario"], central["Etapa"])):
        raise AssertionError("El caso central no conserva las seis etapas canónicas.")
    maximum = 0.0
    for column, _ in IMPACT_COLUMNS.values():
        error = (central[column] - official[column]).abs()
        maximum = max(maximum, float(error.max()))
        scale = official[column].abs().clip(lower=1.0)
        if not (error <= 1e-11 * scale).all():
            raise AssertionError(f"El caso central no reproduce la salida oficial en {column}.")
    totals = _totals(central).set_index("Escenario")
    reference = float(central["referencia_funcional_estiercol_fresco_kg"].iloc[0])
    canonical = pd.read_csv(CANONICAL_SCENARIO_IMPACTS).set_index("Escenario")
    for scenario, row in totals.iterrows():
        _assert_fresh_close(reference, canonical.loc[scenario, "referencia_funcional_estiercol_fresco_kg"],
                            f"flujo anual del escenario {scenario}")
        for column, _ in IMPACT_COLUMNS.values():
            _assert_fresh_close(row[column], canonical.loc[scenario, column], f"{scenario}, {column}")
            normalized = column + "_por_kg_estiercol_fresco"
            _assert_fresh_close(row[column] / reference, canonical.loc[scenario, normalized],
                                f"{scenario}, {normalized}")
    return maximum


def _domain_root(at_zero: float, at_hundred: float) -> float | None:
    """Raíz única de una diferencia afín dentro del dominio cerrado."""
    if at_zero == at_hundred or at_zero * at_hundred > 0.0:
        return None
    return -at_zero * 100.0 / (at_hundred - at_zero)


def _critical_mcf(b0: float = REFERENCE_B0) -> dict[str, object]:
    def difference(impacts: pd.DataFrame) -> float:
        totals = _totals(impacts).set_index("Escenario")
        return float(totals.loc["B", CLIMATE] - totals.loc["A", CLIMATE])

    at_zero, at_hundred = (
        difference(_impact_case(b0=b0, liquid_mcf=value)) for value in (0.0, 100.0)
    )
    critical = _domain_root(at_zero, at_hundred)
    # Verificación independiente de los extremos: la pendiente se obtiene de
    # las masas de CH₄ líquido y su factor EF 3.1 en una evaluación al 38 %.
    central = _impact_case(b0=b0, liquid_mcf=REFERENCE_MCF)
    methane = central.set_index(["Escenario", "Etapa"])["ch4_total_kg"]
    factor = float(load_factors(FACTORS)[
        ("Methane biogenic", "air unspecified", "Cambio climático")
    ]["factor"])
    slope = (methane.loc[("B", 1)] - methane.loc[("A", 3)]) * factor / REFERENCE_MCF
    intercept = difference(central) - slope * REFERENCE_MCF
    _assert_fresh_close(at_zero, intercept, "ordenada de la diferencia climática")
    _assert_fresh_close(at_hundred, intercept + 100 * slope, "diferencia climática al 100 %")
    analytical = -intercept / slope if slope else None

    result = {
        "B₀ (m³ CH₄/kg SV)": b0,
        "Dominio explorado": "0–100 %",
        "Existe inversión": "Sí" if at_zero * at_hundred < 0.0 else "No",
        "MCF crítico (%)": critical,
        "Raíz analítica (%)": analytical,
        "Distancia del 38 % al umbral (puntos porcentuales)": (
            REFERENCE_MCF - critical if critical is not None else None
        ),
        "Diferencia B − A en 0 % (kg CO₂-eq/año)": at_zero,
        "Diferencia B − A en 100 % (kg CO₂-eq/año)": at_hundred,
        "Pendiente (kg CO₂-eq/año por punto porcentual)": slope,
        "Diferencia B − A en el umbral (kg CO₂-eq/año)": None,
        "MCF inferior de verificación (%)": None,
        "Diferencia B − A inferior (kg CO₂-eq/año)": None,
        "MCF superior de verificación (%)": None,
        "Diferencia B − A superior (kg CO₂-eq/año)": None,
    }
    if critical is None:
        return result
    _assert_fresh_close(critical, analytical, f"raíz analítica para B₀={b0}")
    residual = difference(_impact_case(b0=b0, liquid_mcf=critical))
    if abs(residual) > 1e-8:
        raise AssertionError(f"El MCF crítico no cierra la diferencia climática: {residual}")
    result["Diferencia B − A en el umbral (kg CO₂-eq/año)"] = residual
    if 0.0 < critical < 100.0:
        step = min(0.01, critical / 2, (100 - critical) / 2)
        below, above = critical - step, critical + step
        delta_below, delta_above = (
            difference(_impact_case(b0=b0, liquid_mcf=value)) for value in (below, above)
        )
        if delta_below * delta_above >= 0.0 or delta_below * at_zero <= 0.0:
            raise AssertionError(f"La evaluación a ambos lados no confirma el cruce para B₀={b0}.")
        result.update({
            "MCF inferior de verificación (%)": below,
            "Diferencia B − A inferior (kg CO₂-eq/año)": delta_below,
            "MCF superior de verificación (%)": above,
            "Diferencia B − A superior (kg CO₂-eq/año)": delta_above,
        })
    return result


def _write_figure(comparison: pd.DataFrame, threshold: pd.DataFrame) -> None:
    climate = comparison[comparison["Categoría de impacto"].eq("Cambio climático")]
    main_mcf = climate[
        climate["Factor evaluado"].eq("MCF del almacenamiento líquido")
    ].sort_values("MCF (%)")
    b0_cases = climate[climate["Caso"].str.startswith("B0_")].sort_values("B₀ (m³ CH₄/kg SV)")
    fig = plt.figure(figsize=(8.0, 6.2), layout="constrained")
    panels = fig.add_gridspec(2, 2)
    domain = fig.add_subplot(panels[0, :])
    crossing = fig.add_subplot(panels[1, 0])
    b0_axis = fig.add_subplot(panels[1, 1])
    colors = {"A": "#126e64", "B": "#a04520"}
    styles = {"A": "-", "B": "--"}
    for scenario in ("A", "B"):
        column = f"Impacto escenario {scenario}"
        domain.plot(main_mcf["MCF (%)"], main_mcf[column], color=colors[scenario],
                    linestyle=styles[scenario], label=f"Escenario {scenario}")
        b0_axis.plot(b0_cases["B₀ (m³ CH₄/kg SV)"], b0_cases[column],
                     color=colors[scenario], linestyle=styles[scenario], marker="o")
    domain.axvline(REFERENCE_MCF, color="#555555", linestyle=":", label="Referencia (38 %)")
    domain.set(xlabel="MCF líquido (%)", ylabel="Cambio climático (kg CO₂-eq/año)", xlim=(0, 100))
    domain.legend(facecolor="white", framealpha=1, edgecolor="none", loc="upper left", fontsize=8)

    crossing.axhline(0, color="#656565", linewidth=0.8)
    for b0, color, style in zip(B0_VALUES, ("#5d4f7c", "#222222", "#306994"), ("--", "-", ":")):
        cases = climate[climate["B₀ (m³ CH₄/kg SV)"].eq(b0) & climate["MCF (%)"].between(1.5, 4)].sort_values("MCF (%)")
        label = f"B₀ = {fixed(b0, 3, strip_trailing_zeros=False)}"
        crossing.plot(cases["MCF (%)"], cases["Diferencia B − A"], color=color,
                      linestyle=style, label=label)
        root = threshold.loc[threshold["B₀ (m³ CH₄/kg SV)"].eq(b0), "MCF crítico (%)"].iloc[0]
        if pd.notna(root):
            crossing.plot(root, 0, marker="o", markersize=4, color=color)
    crossing.set(xlabel="MCF líquido cerca del cruce (%)", ylabel="Diferencia B − A (kg CO₂-eq/año)")
    crossing.legend(frameon=False, loc="upper left", fontsize=8, title="m³ CH₄/kg SV", title_fontsize=8)

    b0_axis.axvline(REFERENCE_B0, color="#555555", linestyle=":")
    b0_axis.set(xlabel="B₀ con MCF del 38 % (m³ CH₄/kg SV)", ylabel="Cambio climático (kg CO₂-eq/año)")
    b0_axis.set_xticks(B0_VALUES, labels=[fixed(value, 3, strip_trailing_zeros=False) for value in B0_VALUES])
    for ax in (domain, crossing, b0_axis):
        ax.grid(axis="y", color="#d9d9d9", linewidth=0.6)
        ax.spines[["top", "right"]].set_visible(False)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda value, _pos: axis_tick(value)))
    crossing.xaxis.set_major_formatter(plt.FuncFormatter(lambda value, _pos: axis_tick(value)))
    fig.savefig(SENSITIVITY_FIGURE, dpi=300, bbox_inches="tight")
    svg_path = SENSITIVITY_FIGURE.with_suffix(".svg")
    fig.savefig(svg_path, bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)
    svg_lines = svg_path.read_text(encoding="utf-8").splitlines()
    svg_path.write_text("\n".join(line.rstrip() for line in svg_lines) + "\n", encoding="utf-8")


def _validate_perturbation(impacts: pd.DataFrame, central: pd.DataFrame, *, field_pump: bool) -> None:
    invariant = ["Escenario", "Etapa", "n2o_total_kg", "nh3_total_kg", "no3_total_kg",
                 "nox_total_kg_as_no2", "referencia_funcional_estiercol_fresco_kg",
                 "impacto_eutrofizacion_terrestre_mol_neq", "impacto_eutrofizacion_marina_kg_neq",
                 "clima_diesel_ef31_kg_co2eq"]
    if field_pump:
        invariant += ["ch4_total_kg", "clima_manejo_ef31_kg_co2eq"]
    else:
        invariant += CLIMATE_COMPONENTS[1:]
    pd.testing.assert_frame_equal(impacts[invariant], central[invariant], rtol=1e-11, atol=1e-12)


def _pump_table(central: pd.DataFrame, field: pd.DataFrame, climate: pd.DataFrame) -> pd.DataFrame:
    parameters = load_parameters()
    application = pd.read_csv(MASSES).set_index(["escenario", "etapa"])["agua_l"]
    water = float(application.loc[("A", 4)])
    _assert_fresh_close(application.loc[("B", 2)], water, "agua de lavado por escenario")
    diesel = central[central["flujo"].eq("Diésel")].reset_index(drop=True)
    pd.testing.assert_frame_equal(
        field[field["flujo"].eq("Diésel")].reset_index(drop=True), diesel,
        rtol=1e-11, atol=1e-12,
    )
    rows = []
    for ident, label, inventory, params in (
        ("MCF_38", "Referencia publicada", central, parameters),
        ("Bombeo_campo", "Alternativa comunicada en campo", field, parameters | PUMP_FIELD_OVERRIDES),
    ):
        electricity = inventory[inventory["flujo"].eq("Electricidad")].set_index("escenario")
        for column in ("cantidad_anual", "clima_electricidad_imn_kg_co2eq"):
            _assert_fresh_close(electricity.loc["B", column], electricity.loc["A", column],
                                f"bombeo común, {label}, {column}")
        values = climate.loc[ident]
        rows.append({
            "Caso": label,
            "Lavados por día": params["pump_washes_per_day"],
            "Minutos por lavado": params["pump_wash_minutes"],
            "Electricidad por escenario (kWh/año)": electricity.loc["A", "cantidad_anual"],
            "Aporte eléctrico por escenario (kg CO₂-eq/año)": electricity.loc["A", "clima_electricidad_imn_kg_co2eq"],
            "Agua por escenario (L/año)": water,
            "Ciclo del tractor (días)": params["tractor_cycle_days"],
            "Diésel por escenario (L/año)": diesel.loc[0, "cantidad_anual"],
            "Escenario A (kg CO₂-eq/año)": values["Impacto escenario A"],
            "Escenario B (kg CO₂-eq/año)": values["Impacto escenario B"],
            "Diferencia B − A (kg CO₂-eq/año)": values["Diferencia B − A"],
            "Reducción de A respecto a B (%)": values["Reducción de A respecto a B (%)"],
            "Escenario de menor impacto": values["Escenario de menor impacto"],
        })
    table = pd.DataFrame(rows)
    _assert_fresh_close(*table["Diferencia B − A (kg CO₂-eq/año)"], "diferencia absoluta del bombeo")
    return table


def _impact_metrics(value: float, baseline: float, reference: float, unit: str) -> dict[str, object]:
    return {
        "Impacto": value, "Unidad del impacto": unit,
        "Impacto por unidad funcional": value / reference,
        "Unidad por unidad funcional": unit.replace("/año", "/kg de estiércol fresco"),
        "Cambio respecto a referencia": value - baseline,
        "Cambio por unidad funcional": (value - baseline) / reference,
        "Variación respecto a referencia (%)": (value / baseline - 1) * 100 if baseline else (
            0.0 if value == 0.0 else None
        ),
    }


def main() -> None:
    from validate_acv_outputs import main as validate_current_acv

    before = {path: sha256(path) for path in CANONICAL_GUARDS}
    validate_current_acv()
    reference = load_functional_reference(MASSES)
    central_resources = _operational_case()
    official = _impact_case(resources=central_resources)
    central = _impact_case(b0=REFERENCE_B0, liquid_mcf=REFERENCE_MCF, resources=central_resources)
    pd.testing.assert_frame_equal(central, official, rtol=1e-11, atol=1e-12)
    maximum_central_error = _validate_central(central)
    field_resources = _operational_case(field_pump=True)
    central_stage = central.set_index(["Escenario", "Etapa"])
    central_totals = _totals(central).set_index("Escenario")

    stage_rows = []
    scenario_rows = []
    comparison_rows = []
    for definition in _case_definitions(extended=True):
        field_pump = definition["id"] == "Bombeo_campo"
        impacts = _impact_case(
            b0=definition["b0"], liquid_mcf=definition["mcf"],
            resources=field_resources if field_pump else central_resources,
        )
        _validate_perturbation(impacts, central, field_pump=field_pump)
        totals = _totals(impacts).set_index("Escenario")
        metadata = {
            "Caso": definition["id"], "Factor evaluado": definition["factor"],
            "Caso del factor": definition["case"], "Valor del parámetro": definition["value"],
            "Unidad del parámetro": definition["unit"], "Modalidad": definition["mode"],
            "MCF (%)": definition["mcf"], "B₀ (m³ CH₄/kg SV)": definition["b0"],
        }
        indexed = impacts.set_index(["Escenario", "Etapa"])
        for category, (column, unit) in IMPACT_COLUMNS.items():
            for (scenario, stage), row in indexed.iterrows():
                methane = float(row["ch4_total_kg"]) if column == CLIMATE else None
                stage_rows.append({
                    **metadata, "Escenario": scenario, "Etapa": f"{scenario}{stage}",
                    "Categoría de impacto": category,
                    **_impact_metrics(float(row[column]), float(central_stage.loc[(scenario, stage), column]),
                                      reference, unit),
                    "Metano (kg CH₄/año)": methane,
                    "Metano (kg CH₄/kg de estiércol fresco)": methane / reference if methane is not None else None,
                })
            a, b = (float(totals.loc[key, column]) for key in ("A", "B"))
            ref_a, ref_b = (float(central_totals.loc[key, column]) for key in ("A", "B"))
            lower = _lower_scenario(a, b)
            for scenario, value, baseline in (("A", a, ref_a), ("B", b, ref_b)):
                scenario_rows.append({
                    **metadata, "Escenario": scenario, "Categoría de impacto": category,
                    **_impact_metrics(value, baseline, reference, unit),
                })
            comparison_rows.append({
                **metadata, "Categoría de impacto": category,
                "Impacto escenario A": a, "Impacto escenario B": b,
                "Unidad del impacto": unit, "Diferencia B − A": b - a,
                "Impacto A por unidad funcional": a / reference,
                "Impacto B por unidad funcional": b / reference,
                "Diferencia B − A por unidad funcional": (b - a) / reference,
                "Unidad por unidad funcional": unit.replace("/año", "/kg de estiércol fresco"),
                "Diferencia B respecto a A (%)": (b / a - 1.0) * 100.0,
                "Reducción de A respecto a B (%)": (1.0 - a / b) * 100.0,
                "Escenario de menor impacto": lower,
                "Clasificación estable respecto a referencia": (
                    "Sí" if lower == _lower_scenario(ref_a, ref_b) else "No"
                ),
            })

    comparison = pd.DataFrame(comparison_rows)
    critical = pd.DataFrame([_critical_mcf(b0) for b0 in THRESHOLD_B0_ORDER])
    climate = comparison[comparison["Categoría de impacto"].eq("Cambio climático")].set_index("Caso")
    pump = _pump_table(central_resources, field_resources, climate)
    main_cases = comparison["Caso"].isin([item["id"] for item in _case_definitions()])
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for path, table in (
        (SENSITIVITY_STAGE_IMPACTS, pd.DataFrame(stage_rows)),
        (SENSITIVITY_SCENARIO_IMPACTS, pd.DataFrame(scenario_rows)),
        (SENSITIVITY_COMPARISON, comparison[main_cases]),
        (SENSITIVITY_EXPLORATION, comparison[~main_cases]),
        (SENSITIVITY_THRESHOLD, critical),
        (SENSITIVITY_PUMP, pump),
    ):
        table.to_csv(path, index=False, encoding="utf-8-sig", lineterminator="\n")
    _write_figure(comparison, critical)

    if before != {path: sha256(path) for path in CANONICAL_GUARDS}:
        changed = [str(path.relative_to(ROOT)) for path in before if before[path] != sha256(path)]
        raise AssertionError(f"La sensibilidad modificó salidas canónicas: {changed}")
    _write_manifest(critical, pump, reference, maximum_central_error)
    write_sensitivity_provenance()
    validate_sensitivity_freshness()
    print("Sensibilidad climática M3 PASS. Caso central y archivos canónicos verificados.")


def _write_manifest(
    critical: pd.DataFrame, pump: pd.DataFrame, reference: float, maximum_central_error: float,
) -> None:
    thresholds = "\n".join(
        f"| {fixed(b0, 3, strip_trailing_zeros=False)} | "
        f"{significant(root, 4) if pd.notna(root) else 'Sin raíz única'} | {reversal} |"
        for b0, root, reversal in critical[["B₀ (m³ CH₄/kg SV)", "MCF crítico (%)",
                                            "Existe inversión"]].itertuples(index=False, name=None)
    )
    electric = pump["Electricidad por escenario (kWh/año)"]
    reduction = pump["Reducción de A respecto a B (%)"]
    manifest = f"""# Sensibilidad del análisis de ciclo de vida

## Sensibilidad climática

Corrida definitiva con M3 y régimen de lavado publicado. El flujo de referencia
es {fixed(reference, 2)} kg de estiércol fresco por año. La unidad funcional
corresponde a 1 kg de estiércol fresco depositado. El caso central reprodujo
los impactos oficiales por etapa con una diferencia absoluta máxima de
{significant(maximum_central_error, 3)} en las respectivas unidades internas.

## Sensibilidad de un factor

El factor de conversión de metano (MCF, por sus siglas en inglés) se varió
conjuntamente para A3 y B1, con referencia de 38 %. Este valor corresponde a
un mes de almacenamiento líquido en clima tropical húmedo, según la tabla
10.17 del Refinamiento 2019 del IPCC. La residencia local aproximada es de
tres días. El valor mensual se usa como aproximación conservadora y se
conserva sin escalamiento temporal. El dominio 0–100 % permite localizar
inversiones matemáticas. La incertidumbre empírica local sigue sin cuantificarse.

El potencial máximo de producción de metano (B₀) se aplicó conjuntamente a
A1, A2, A3 y B1 en 0,204, 0,240 y 0,276 m³ CH₄/kg SV. La tabla 10.16A
del IPCC indica ±15 % para sus valores por defecto. Con el MCF de referencia,
A conserva el menor impacto climático para los tres valores de B₀.

## Exploración conjunta

El umbral se obtiene de la diferencia climática afín B menos A y se comprueba
con una pendiente derivada independientemente del metano líquido caracterizado.
La tabla de umbrales incluye los cálculos a ambos lados del cruce.

| B₀ (m³ CH₄/kg SV) | MCF crítico (%) | Inversión dentro del dominio |
|---:|---:|:---:|
{thresholds}

Para los tres B₀ evaluados, B presenta menor impacto por debajo de su umbral y
A por encima. Cerca de los umbrales, la clasificación también depende de B₀.
La validez física de alcanzar un MCF de esa magnitud en Turrialba requiere
evidencia local sobre temperatura, historial de almacenamiento e inóculo.
La evaluación emplea combinaciones determinísticas con las demás entradas fijas.
Van Boxmeer et al. (2026) observaron en cámaras emisiones inferiores al 0,3 %
del potencial metanogénico durante los primeros tres días, con purín recién
preparado y temperaturas de 15 y 20 °C para los tratamientos bovinos. La edad
del material, el inóculo residual, la temperatura y la configuración de la
tanqueta condicionan la transferencia de ese resultado a Turrialba.
[Van Boxmeer et al. (2026)](https://doi.org/10.1002/jeq2.70186).

## Alternativa energética del bombeo

La frecuencia y la duración comunicadas en campo reducen la electricidad de
{significant(electric.iloc[0], 4)} a {significant(electric.iloc[1], 4)} kWh/año por escenario.
El ejercicio aísla el componente energético del lavado y conserva el volumen
anual de agua, la masa de referencia y el ciclo de tractor. La reducción
climática de A respecto de B aumenta en
{significant(reduction.iloc[1] - reduction.iloc[0], 3)} puntos porcentuales.
La diferencia absoluta B menos A, la eutrofización y el balance de nitrógeno
total y nitrógeno amoniacal total permanecen invariantes.

## Productos y reproducción

- Las tablas por etapa y escenario conservan precisión interna e incluyen valores
  anuales, por unidad funcional y cambios frente al caso central. La tabla por
  etapa incluye las emisiones de metano.
- La comparación principal contiene el barrido de referencia de MCF y los tres
  casos de B₀ con MCF al 38 %. La comparación ampliada contiene la resolución
  cercana al cruce, la exploración conjunta y la alternativa de bombeo.
- Las tablas de umbrales y bombeo presentan los resultados específicos de cada
  ejercicio. La figura climática en PNG y SVG muestra el dominio del MCF, su
  ampliación cerca de los cruces y el efecto de B₀ con el MCF de referencia.
- Regeneración y control de vigencia mediante `python scripts/generate_acv_sensitivity.py`.
  El registro de huellas cubre entradas productivas, código de cálculo y productos.
  Los valores relativos B respecto de A y A respecto de B usan, respectivamente,
  A y B en el denominador.

## Sensibilidad de nitrógeno y eutrofización

- `sensibilidad_n_comparacion.csv` presenta impactos anuales y por unidad
  funcional, diferencias B − A y la clasificación por categoría.
- `sensibilidad_n_por_etapa.csv` contiene masas, flujos de nitrógeno y emisiones.
  Las diferencias de transferencia del diagnóstico de aplicación quedan explícitas.
- `sensibilidad_n_aportes_centrales.csv` descompone la diferencia por etapa y sustancia.
- `sensibilidad_n_contraste_liquidos.csv` compara las referencias Kjeldahl con
  el nitrógeno propagado. `sensibilidad_n_umbral_aplicacion.csv` y
  `figura_umbral_eutrofizacion.png` muestran las condiciones de inversión al
  variar conjuntamente el nitrógeno total y amoniacal en la aplicación.
  La línea de la figura indica igual impacto. El diagnóstico mantiene las
  etapas previas fijas y carece de cierre del escenario completo.
- Regeneración con `python scripts/generate_acv_sensitivity.py --nitrogeno`.
  La opción `--verificar-nitrogeno` comprueba las huellas del bloque.
"""
    SENSITIVITY_MANIFEST.write_text(manifest, encoding="utf-8")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--nitrogeno", action="store_true", help="Genera el bloque de eutrofización.")
    selection.add_argument("--verificar-nitrogeno", action="store_true", help="Comprueba las huellas del bloque de eutrofización.")
    args = parser.parse_args()
    if args.nitrogeno or args.verificar_nitrogeno:
        from generate_nitrogen_sensitivity import generate, validate_freshness

        if args.nitrogeno:
            generate()
        else:
            validate_freshness()
            print("Vigencia de la sensibilidad de nitrógeno verificada.")
    else:
        main()
