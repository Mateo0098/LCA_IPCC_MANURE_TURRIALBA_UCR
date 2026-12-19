"""Bloque de eutrofización de generate_acv_sensitivity.py."""

from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path

import generate_acv_sensitivity as acv
import matplotlib.pyplot as plt
import pandas as pd

import compute_masa_etapas_escenarios as mass_model
from compute_operational_inventory import build_inventory, load_parameters
from imn_operational_factors import add_operational_emissions, load_imn_factors
from reactive_n_ledger import (
    TOLERANCE, build_ledger, emission_rows_from_ledger, load_inputs,
    productive_ledger_rows, soil_application, validate, wet_n_fraction, wet_vs_fraction,
)
from scientific_numeric_presentation import significant


OPERATION = acv.ROOT / "Academic_documents" / "references" / "parametros_operativos_sanchez_2026.csv"
PUBLICATION = OPERATION.with_name("Sanchez-ganado.pdf")
MASS_RATIO = acv.PROCESSED / "muestreos_transformacion_masa_interjornada.csv"
MASS_OVERRIDES = acv.PROCESSED / "masa_total_factor_overrides.csv"
CAMPAIGNS = acv.PROCESSED / "muestreos_resumen_intrajornada.csv"
INPUTS = (*acv.CANONICAL_GUARDS, OPERATION, PUBLICATION, MASS_RATIO, MASS_OVERRIDES, CAMPAIGNS)
CODE = (*acv.SENSITIVITY_CODE, Path(__file__), acv.ROOT / "scripts" / "compute_masa_etapas_escenarios.py",
        acv.ROOT / "scripts" / "sampling_integration_rules.py")
TABLES = (
    "sensibilidad_n_comparacion.csv", "sensibilidad_n_por_etapa.csv", "sensibilidad_n_aportes_centrales.csv",
    "sensibilidad_n_contraste_liquidos.csv", "sensibilidad_n_umbral_aplicacion.csv",
)
FIGURE = "figura_umbral_eutrofizacion.png"
PROVENANCE = "vigencia_sensibilidad_n.json"
CATEGORIES = {category: spec for category, spec in acv.IMPACT_COLUMNS.items() if spec[0] != acv.CLIMATE}
FRESH = ("M1", "M2", "M3")
LIQUID = ("M2", "M3", "Media M2–M3")


def _campaign_n() -> pd.Series:
    data = pd.read_csv(CAMPAIGNS, float_precision="round_trip")
    mask = (data["variable"].eq("N total") & data["unidad"].eq("% masa")
            & data["metodo"].eq("Kjeldahl") & data["uso_modelo"].eq("elegible"))
    return data.loc[mask].set_index(["material", "jornada"], verify_integrity=True)["promedio_jornada"]


def _generation_masses(operating, rate: float, keys) -> tuple[dict, float]:
    operating = replace(operating, fraccion_generacion_diaria=rate)
    balance = mass_model.compute_manure_balance(operating)
    factor = mass_model.load_mass_ratio(MASS_RATIO)
    rows = mass_model.apply_factor_overrides(
        mass_model.build_rows(operating, balance, factor), mass_model.load_factor_overrides(MASS_OVERRIDES, keys),
    )
    mass_model.validate_scenario_balances(rows, operating, balance)
    masses = {(row["escenario"], row["etapa"]): row for row in rows}
    assert math.isclose(masses[("A", 2)]["boniga_kg"], masses[("A", 1)]["boniga_kg"] * factor, abs_tol=1e-9)
    return masses, balance.estiercol_total_depositado_anual


def _validate_balance(management, applications, initial_n: float) -> None:
    validate(management, applications)
    a1, a2, a3, b1 = management
    assert (a1.n_total_out_kg, a1.tan_out_kg) == (a2.n_total_in_kg, a2.tan_in_kg)
    for row in management:
        assert 0 <= row.tan_in_kg <= row.n_total_in_kg
    for row in applications:
        assert 0 <= row.tan_applic_kg <= row.n_applic_kg
        assert min(row.nh3_n_app_kg, row.nox_n_app_kg, row.n2o_n_direct_soil_kg, row.n_leach_runoff_kg) >= 0
        assert abs(row.n2o_n_indirect_leach_kg) <= row.n_leach_runoff_kg
    for stages, application in (((a1, a2, a3), applications[0]), ((b1,), applications[1])):
        terminal_n = a2.n_total_out_kg if len(stages) == 3 else 0.0
        terminal_n += application.soil_n_remaining_after_direct_losses_kg
        losses = sum(row.nh3_n_kg + row.no_n_kg + row.n2_n_kg + row.n2o_n_direct_ipcc_kg
                     + row.water_n_loss_ipcc_kg for row in stages)
        losses += (application.nh3_n_app_kg + application.nox_n_app_kg + application.n2o_n_direct_soil_kg
                   + application.n_leach_runoff_kg)
        assert math.isclose(terminal_n + losses, initial_n, rel_tol=0, abs_tol=TOLERANCE)


def _comparison(impacts: pd.DataFrame, meta: dict) -> list[dict]:
    totals = acv._totals(impacts).set_index("Escenario")
    reference = impacts["referencia_funcional_estiercol_fresco_kg"].iat[0]
    records = []
    for category, (column, unit) in CATEGORIES.items():
        a, b = totals.loc[["A", "B"], column]
        records.append({**meta, "Categoría": category, "Unidad anual": unit,
                        "Estiércol de referencia (kg/año)": reference,
                        "Impacto A": a, "Impacto B": b, "B − A": b - a,
                        "Impacto A por UF": a / reference, "Impacto B por UF": b / reference,
                        "B − A por UF": (b - a) / reference, "B respecto a A (%)": 100 * (b - a) / a,
                        "Menor impacto": acv._lower_scenario(a, b)})
    return records


def _stages(impacts, management, applications, masses, meta) -> list[dict]:
    inventory = impacts.set_index(["Escenario", "Etapa"]).to_dict("index")
    mineralised = {row.stage[:2]: row.mineralised_n_kg for row in management}
    upstream = {"A4": management[2], "B2": management[3]}
    rows = []
    for ledger in productive_ledger_rows(management, applications):
        stage = ledger["stage"][:2]
        key = (stage[0], int(stage[1]))
        mass = masses[key]
        activity = float(mass["masa_total_kg_eq"])
        vs = wet_vs_fraction(*key) * activity if stage in mineralised else None
        predecessor = upstream.get(stage)
        rows.append({**meta, **ledger, "manure_kg_per_year": float(mass["boniga_kg"]),
                     "wash_water_l_per_year": float(mass["agua_l"]), "activity_kg_per_year": activity,
                     "vs_for_ch4_kg_per_year": vs, "mineralised_n_kg": mineralised.get(stage),
                     "unresolved_transfer_n_kg": predecessor.n_total_out_kg - ledger["n_total_in_kg"] if predecessor else None,
                     "unresolved_transfer_tan_kg": predecessor.tan_out_kg - ledger["tan_in_kg"] if predecessor else None,
                     **inventory[key]})
    return rows


def _contributions(central: pd.DataFrame) -> list[dict]:
    species = (
        ("NH₃", "Ammonia", "air unspecified", "nh3_total_kg"),
        ("NOₓ como NO₂", "Nitrogen oxides", "air unspecified", "nox_total_kg_as_no2"),
        ("NO₃⁻", "Nitrate", "fresh water", "no3_total_kg"),
    )
    factors = acv.load_factors(acv.FACTORS)
    records = []
    for row in central.to_dict("records"):
        scenario = row["Escenario"]
        reference = row["referencia_funcional_estiercol_fresco_kg"]
        for category, (column, unit) in CATEGORIES.items():
            characterized = 0.0
            for name, flow, compartment, emission in species:
                match = factors.get((flow, compartment, category))
                if match is None:
                    continue
                factor = float(match["factor"])
                contribution = row[emission] * factor
                characterized += contribution
                sign = -1 if scenario == "A" else 1
                records.append({"Categoría": category, "Etapa": f"{scenario}{row['Etapa']}", "Sustancia": name,
                                "Compartimento EF 3.1": compartment, "Emisión (kg/año)": row[emission],
                                "Factor EF 3.1": factor, "Unidad anual": unit, "Impacto": contribution,
                                "Aporte a B − A": sign * contribution, "Aporte a B − A por UF": sign * contribution / reference})
            acv._assert_fresh_close(characterized, row[column], f"descomposición {category}")
    return records


def _liquid_contrast(applications, masses, concentrations, chemistry) -> tuple[list[dict], dict]:
    records, scales = [], {}
    for index, case in enumerate(LIQUID):
        scales[case] = []
        for key, material, model in zip((("A", 4), ("B", 2)), ("aguas verdes", "purines"), applications, strict=True):
            pct = (concentrations[material, case] if index < 2 else 100 * wet_n_fraction(chemistry[key]))
            mass = float(masses[key]["masa_total_kg_eq"])
            n_experimental = mass * pct / 100
            scale = n_experimental / model.n_applic_kg
            assert 0 < scale <= 1
            scales[case].append(scale)
            records.append({"Referencia Kjeldahl": case, "Etapa": model.stage, "Masa teórica (kg/año)": mass,
                            "N experimental (% m/m)": pct, "N modelado (% m/m)": 100 * model.n_applic_kg / mass,
                            "N extrapolado (kg N/año)": n_experimental, "N modelado (kg N/año)": model.n_applic_kg,
                            "TAN modelado (kg N/año)": model.tan_applic_kg,
                            "TAN modelado ≤ N extrapolado": model.tan_applic_kg <= n_experimental,
                            "N modelado − extrapolado (kg N/año)": model.n_applic_kg - n_experimental,
                            "TAN condicionado (kg N/año)": model.tan_applic_kg * scale,
                            "Fracción de la carga modelada": scale})
    return records, scales


def _application_thresholds(central, evaluate, scales, reference, b2) -> tuple[list[dict], dict]:
    stage = central.set_index(["Escenario", "Etapa"])
    at_zero = acv._totals(evaluate(0, 0)).set_index("Escenario")
    records, boundaries = [], {}
    for category, (column, unit) in CATEGORIES.items():
        a = stage.loc[("A", 4), column]
        b = stage.loc[("B", 2), column]
        base_a, base_b = at_zero.loc[["A", "B"], column]
        delta_up = base_b - base_a
        boundaries[category] = (delta_up, a, b)
        for case, (scale_a, scale_b) in {"Central": (1, 1), **scales}.items():
            critical = (a * scale_a - delta_up) / b
            at_case = acv._totals(evaluate(scale_a, scale_b)).set_index("Escenario")[column]
            acv._assert_fresh_close(at_case["B"] - at_case["A"], delta_up + b * scale_b - a * scale_a, case)
            inside = 0 < critical < 1
            flanks = []
            if inside:
                epsilon = min(0.001, critical / 2, (1 - critical) / 2)
                for sample in (critical - epsilon, critical, critical + epsilon):
                    totals = acv._totals(evaluate(scale_a, sample)).set_index("Escenario")[column]
                    flanks.append(totals["B"] - totals["A"])
                assert flanks[0] < 0 < flanks[2] and abs(flanks[1]) <= 1e-9
            else:
                epsilon, flanks = None, [None, None, None]
            common = base_a + scale_a * a if inside else None
            records.append({"Categoría": category, "Unidad anual": unit, "Referencia de A4": case,
                            "Fracción de carga A4": scale_a, "Fracción de carga B2 en la referencia": scale_b,
                            "B − A fuera de aplicación": delta_up, "Impacto base de A4": a, "Impacto base de B2": b,
                            "Fracción crítica B2": critical, "Inversión dentro de 0–1": inside,
                            "N crítico B2 (kg N/año)": b2.n_applic_kg * critical if inside else None,
                            "TAN crítico B2 (kg N/año)": b2.tan_applic_kg * critical if inside else None,
                            "Impacto común en el umbral": common,
                            "Impacto común por UF": common / reference if inside else None,
                            "Distancia a cada flanco": epsilon, "B − A por debajo": flanks[0],
                            "B − A en el cruce": flanks[1], "B − A por encima": flanks[2]})
    return records, boundaries


def _figure(boundaries: dict, scales: dict, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(8.5, 4.8), sharex=True, sharey=True, layout="constrained")
    palette = {"A": "#2a6a60", "B": "#8b4b2d"}
    xs = [i / 100 for i in range(101)]
    for ax, (category, (base, a, b)) in zip(axes, boundaries.items(), strict=True):
        ys = [(a * x - base) / b for x in xs]
        ax.fill_between(xs, 0, [max(0, y) for y in ys], color=palette["B"], alpha=0.15)
        ax.fill_between(xs, [max(0, y) for y in ys], 1, color=palette["A"], alpha=0.12)
        ax.plot(xs, [y if y >= 0 else math.nan for y in ys], color="#333333", lw=1.4)
        m2_offset = (10, -10) if ax is axes[0] else (10, 8)
        labels = {"M2": m2_offset, "M3": (10, -7), "Media M2–M3": (10, 0)}
        for (case, (x, y)), marker in zip(scales.items(), ("^", "v", "D"), strict=True):
            ax.scatter(x, y, marker=marker, color="#172e49", zorder=3, s=32)
            ax.annotate(case, (x, y), xytext=labels[case], textcoords="offset points", va="center", fontsize=8)
        ax.scatter(1, 1, marker="o", facecolor="white", edgecolor="#172e49", zorder=3, s=36, clip_on=False)
        ax.annotate("Central", (1, 1), xytext=(-9, -10), textcoords="offset points", ha="right", va="top", fontsize=8)
        ax.text(0.08, 0.82, "Menor impacto en A", color=palette["A"], fontsize=9)
        ax.text(0.97, 0.04, "Menor impacto en B", color=palette["B"], fontsize=9, ha="right")
        ax.set(xlim=(0, 1), ylim=(0, 1), title=category, xlabel="Carga de A4 (% del modelo)")
        ax.set_xticks([0, .25, .5, .75, 1], labels=["0", "25", "50", "75", "100"])
        ax.set_yticks([0, .25, .5, .75, 1], labels=["0", "25", "50", "75", "100"])
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Carga de B2 (% del modelo)")
    fig.savefig(path, dpi=220)
    plt.close(fig)


def _provenance(output: Path) -> dict:
    def hashes(paths):
        return {path.relative_to(acv.ROOT).as_posix(): acv._artifact_hash(path) for path in paths}

    return {"schema_version": 1, "inputs": hashes(INPUTS), "code": hashes(CODE),
            "products": {name: acv._artifact_hash(output / name) for name in (*TABLES, FIGURE)}}


def validate_freshness(output: Path = acv.OUTPUT) -> None:
    try:
        declared = json.loads((output / PROVENANCE).read_text(encoding="utf-8"))
        current = _provenance(output)
    except (OSError, ValueError) as exc:
        raise RuntimeError("Faltan huellas o productos legibles de la sensibilidad de nitrógeno.") from exc
    if declared != current:
        raise RuntimeError("Las huellas de la sensibilidad de nitrógeno difieren. Regenerar con --nitrogeno.")


def generate(output: Path = acv.OUTPUT) -> None:
    from validate_acv_outputs import main as validate_current_acv

    before = {path: acv.sha256(path) for path in INPUTS}
    validate_current_acv()
    parameters, chemistry, canonical_masses = load_inputs()
    reference = acv.load_functional_reference(acv.MASSES)
    concentration = wet_n_fraction(chemistry[("A", 1)])
    campaigns = _campaign_n()
    fresh = campaigns.loc["estiércol fresco"].loc[list(FRESH)]
    acv._assert_fresh_close(fresh.mean() / 100, concentration, "N fresco integrado")
    for key, material in ((("A", 4), "aguas verdes"), (("B", 2), "purines")):
        acv._assert_fresh_close(campaigns.loc[material, list(LIQUID[:2])].mean() / 100,
                                wet_n_fraction(chemistry[key]), f"N líquido integrado en {key}")
    operating = mass_model.load_operational_parameters(OPERATION)
    rate = operating.fraccion_generacion_diaria
    rebuilt, rebuilt_reference = _generation_masses(operating, rate, canonical_masses.keys())
    assert abs(rebuilt_reference - reference) <= 5.1e-7  # almacenamiento de masas activas a seis decimales
    for key, row in rebuilt.items():
        for field in ("masa_total_kg_eq", "boniga_kg", "agua_l"):
            assert abs(float(row[field]) - float(canonical_masses[key][field])) <= 5.1e-7

    comparisons, stages = [], []

    def complete(case, family, source, n_fraction, generation, masses, flow, resources):
        masses_kg = {key: float(row["masa_total_kg_eq"]) for key, row in masses.items()}
        management, applications, _ = build_ledger(fresh_n_fraction=n_fraction, masses_kg=masses_kg)
        _validate_balance(management, applications, flow * n_fraction)
        emissions = emission_rows_from_ledger(management, applications, masses_kg=masses_kg)
        impacts = acv.characterize_emissions(emissions, flow, resources)
        meta = {"Caso": case, "Ejercicio": family, "Fuente": source, "N fresco (% m/m)": 100 * n_fraction,
                "Generación diaria (% peso vivo)": 100 * generation, "Fracción carga A4": 1, "Fracción carga B2": 1}
        comparisons.extend(_comparison(impacts, meta))
        stages.extend(_stages(impacts, management, applications, masses, meta))
        return impacts, management, applications

    resources = acv._operational_case()
    central, management, applications = complete("Central", "Referencia M3", "Parámetros activos M3", concentration,
                                                rate, canonical_masses, reference, resources)
    central_error = acv._validate_central(central)
    pd.testing.assert_frame_equal(central, acv._impact_case(), check_exact=True)
    for day in FRESH:
        complete(day, "Variabilidad experimental del N fresco", CAMPAIGNS.name,
                 float(fresh.loc[day]) / 100, rate, canonical_masses, reference, resources)
    central_delta = {row["Categoría"]: row["B − A"] for row in comparisons[:len(CATEGORIES)]}
    for generation in (0.085, 0.10):
        masses, flow = _generation_masses(operating, generation, canonical_masses.keys())
        updated_resources = add_operational_emissions(build_inventory(load_parameters(), flow), load_imn_factors())
        pd.testing.assert_series_equal(updated_resources["cantidad_anual"], resources["cantidad_anual"],
                                       check_exact=False, atol=1e-10, rtol=1e-12)
        complete(f"Generación {significant(100 * generation)} %", "Supuesto de generación y reparto", OPERATION.name,
                 concentration, generation, masses, flow, updated_resources)
        for row in comparisons[-len(CATEGORIES):]:
            acv._assert_fresh_close(row["B − A"], central_delta[row["Categoría"]], row["Caso"])

    contrasts, scales = _liquid_contrast(applications, canonical_masses, campaigns, chemistry)

    def diagnostic(scale_a, scale_b):
        if not (0 <= scale_a <= 1 and 0 <= scale_b <= 1):
            raise ValueError("Las cargas condicionadas deben estar entre cero y la carga propagada.")
        conditioned = [soil_application(row.chain, row.stage, s * row.n_applic_kg, s * row.tan_applic_kg, parameters)
                       for row, s in zip(applications, (scale_a, scale_b), strict=True)]
        emissions = emission_rows_from_ledger(management, conditioned)
        return acv.characterize_emissions(emissions, reference, resources), conditioned

    pd.testing.assert_frame_equal(diagnostic(1, 1)[0], central, check_exact=True)
    for case, (scale_a, scale_b) in scales.items():
        impacts, conditioned = diagnostic(scale_a, scale_b)
        meta = {"Caso": case, "Ejercicio": "Diagnóstico de aplicación sin cierre de escenario", "Fuente": CAMPAIGNS.name,
                "N fresco (% m/m)": 100 * concentration, "Generación diaria (% peso vivo)": 100 * rate,
                "Fracción carga A4": scale_a, "Fracción carga B2": scale_b}
        comparisons.extend(_comparison(impacts, meta))
        stages.extend(_stages(impacts, management, conditioned, canonical_masses, meta))
    thresholds, boundaries = _application_thresholds(central, lambda a, b: diagnostic(a, b)[0],
                                                     scales, reference, applications[1])

    output.mkdir(parents=True, exist_ok=True)
    tables = (comparisons, stages, _contributions(central), contrasts, thresholds)
    for name, rows in zip(TABLES, tables, strict=True):
        pd.DataFrame(rows).to_csv(output / name, index=False, encoding="utf-8-sig", lineterminator="\n")
    _figure(boundaries, scales, output / FIGURE)
    assert before == {path: acv.sha256(path) for path in INPUTS}, "Se modificaron entradas canónicas."
    (output / PROVENANCE).write_text(json.dumps(_provenance(output), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    validate_freshness(output)
    print(f"Sensibilidad de nitrógeno M3 PASS. Error absoluto central máximo: {central_error:.3g}.")
