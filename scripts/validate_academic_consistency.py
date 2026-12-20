"""Comprobaciones reutilizables para conclusiones y gráficos de una misma corrida."""

from __future__ import annotations

import csv
import math
import re
import tempfile
from pathlib import Path

import pandas as pd
from PIL import Image

import generate_thesis_graphics as graphics_generator
from generate_acv_sensitivity import validate_sensitivity_freshness
from generate_nitrogen_sensitivity import validate_freshness as validate_nitrogen_freshness


ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tablas_tesis"
GRAPHICS = ROOT / "outputs" / "graficos_tesis"


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def close(left: float, right: float) -> bool:
    return math.isclose(left, right, rel_tol=1e-12, abs_tol=1e-12)


IMPACT_COLUMNS = {
    "Cambio climático": ("impacto_calentamiento_global_kg_co2eq", "kg CO2-eq/año"),
    "Eutrofización terrestre": ("impacto_eutrofizacion_terrestre_mol_neq", "mol N-eq/año"),
    "Eutrofización marina": ("impacto_eutrofizacion_marina_kg_neq", "kg N-eq/año"),
}

STAGE_LABELS = {
    ("A", "1"): "A1: Precomposteo",
    ("A", "2"): "A2: Lombricompostaje",
    ("A", "3"): "A3: Almacenamiento de aguas verdes",
    ("A", "4"): "A4: Aplicación de aguas verdes en campos de pastoreo",
    ("B", "1"): "B1: Almacenamiento de purines",
    ("B", "2"): "B2: Aplicación de purines en campo de pastoreo",
}


def canonical_stage_dominants(
    table_path: Path = TABLES / "tabla_07_impactos_por_etapa.csv",
) -> dict[tuple[str, str], tuple[str, float]]:
    grouped: dict[tuple[str, str, str], float] = {}
    for row in read_rows(table_path):
        key = (row["escenario"], row["categoria_impacto"], row["etapa"])
        grouped[key] = grouped.get(key, 0.0) + float(row["resultado_equivalente"])
    result: dict[tuple[str, str], tuple[str, float]] = {}
    for scenario in ("A", "B"):
        for category in IMPACT_COLUMNS:
            values = {
                stage: value for (current_scenario, current_category, stage), value in grouped.items()
                if current_scenario == scenario and current_category == category
            }
            assert values and sum(values.values()) > 0.0
            maximum = max(values.values())
            winners = [stage for stage, value in values.items() if close(value, maximum)]
            assert len(winners) == 1, f"Dominancia ambigua para {scenario}, {category}: {winners}"
            stage = winners[0]
            result[(scenario, category)] = (
                STAGE_LABELS[(scenario, stage)],
                100.0 * maximum / sum(values.values()),
            )
    return result


def validate_c2_semantics(
    c2_text: str,
    table_path: Path = TABLES / "tabla_07_impactos_por_etapa.csv",
) -> None:
    lower = c2_text.lower()
    assert "eutrofización terrestre" in lower, "C2 omite eutrofización terrestre."
    assert "eutrofización marina" in lower, "C2 omite eutrofización marina."
    assert "nitrógeno potencialmente eutrofizante" not in lower, "C2 conserva la frase histórica."
    assert "para eutrofización," not in lower, "C2 presenta genéricamente una categoría específica."
    markers = {
        "Cambio climático": "En calentamiento global,",
        "Eutrofización terrestre": "En eutrofización terrestre,",
        "Eutrofización marina": "En eutrofización marina,",
    }
    positions = {category: c2_text.find(marker) for category, marker in markers.items()}
    assert all(position >= 0 for position in positions.values()), "C2 no separa las tres categorías."
    ordered = sorted(positions.items(), key=lambda item: item[1])
    segments: dict[str, str] = {}
    for index, (category, start) in enumerate(ordered):
        end = ordered[index + 1][1] if index + 1 < len(ordered) else len(c2_text)
        segments[category] = c2_text[start:end]
    dominants = canonical_stage_dominants(table_path)
    for category, segment in segments.items():
        for scenario in ("A", "B"):
            stage, percentage = dominants[(scenario, category)]
            visible_percentage = f"{percentage:.1f}".replace(".", ",").rstrip("0").rstrip(",")
            expected = f"{stage} aportó {visible_percentage} % del total del Escenario {scenario}"
            assert expected in segment, f"Dominancia incorrecta en C2 para {scenario}, {category}: {expected}"


HISTORICAL_GRAPH_STEMS = {
    "fig_11_impactos_calentamiento_global_etapa",
    "fig_12_impactos_eutrofizacion_etapa",
    "fig_13_comparacion_total_calentamiento_global",
    "fig_14_comparacion_total_eutrofizacion",
    "fig_15_comparacion_diferencia_porcentual",
}


def graph_files(directory: Path) -> set[str]:
    return {
        path.name for pattern in ("fig_*.png", "fig_*.svg")
        for path in directory.glob(pattern)
    }


def compare_graphics_snapshot(actual_dir: Path, expected_dir: Path) -> None:
    actual = graph_files(actual_dir)
    expected = graph_files(expected_dir)
    historical = {
        name for name in actual
        if Path(name).stem in HISTORICAL_GRAPH_STEMS
    }
    assert not historical, f"Persisten gráficos históricos prohibidos: {sorted(historical)}"
    assert actual == expected, (
        f"Conjunto gráfico distinto del generado; faltan={sorted(expected - actual)}, "
        f"sobran={sorted(actual - expected)}"
    )
    for name in sorted(expected):
        actual_path = actual_dir / name
        expected_path = expected_dir / name
        if actual_path.suffix.lower() == ".png":
            with Image.open(actual_path) as actual_image, Image.open(expected_path) as expected_image:
                assert actual_image.size == expected_image.size, f"Dimensiones PNG distintas: {name}"
                assert actual_image.mode == expected_image.mode, f"Modo de color PNG distinto: {name}"
                assert actual_image.tobytes() == expected_image.tobytes(), f"Píxeles PNG distintos: {name}"
        else:
            assert actual_path.read_bytes() == expected_path.read_bytes(), f"SVG distinto: {name}"
    assert (actual_dir / "README_GRAFICOS.md").read_bytes() == (
        expected_dir / "README_GRAFICOS.md"
    ).read_bytes(), "El manifiesto gráfico no corresponde a la regeneración canónica."


def validate_graph_sources_and_freshness(graphics_dir: Path = GRAPHICS) -> None:
    source = (ROOT / "scripts" / "generate_thesis_graphics.py").read_text(encoding="utf-8")
    assert 'TABLE_DIR = BASE_DIR / "outputs" / "tablas_tesis"' in source
    assert "processed/" not in source and "CIA_samples" not in source
    with tempfile.TemporaryDirectory(prefix="tfg_graphics_validation_") as folder:
        regenerated = Path(folder)
        graphics_generator.main(output_dir=regenerated, table_dir=TABLES)
        compare_graphics_snapshot(graphics_dir, regenerated)
    graphics = sorted(graphics_dir.glob("fig_*.png")) + sorted(graphics_dir.glob("fig_*.svg"))
    manifest = (graphics_dir / "README_GRAFICOS.md").read_text(encoding="utf-8")
    assert all(path.name in manifest for path in graphics)
    for table in ("tabla_07_impactos_por_etapa.csv", "tabla_08_impactos_totales_por_escenario.csv", "tabla_09_comparacion_escenarios.csv"):
        assert table in manifest

    samples = graphics_generator.read_table("muestras")
    for variables in (["Humedad", "Materia seca"], ["Sólidos volátiles", "Cenizas"]):
        series = graphics_generator.characterization_series(samples, variables)
        assert set(series["variable"]) == set(variables)
        assert series["valor"].notna().all() and not series.empty


def validate_m3_tables() -> None:
    def read(folder: Path, name: str) -> pd.DataFrame:
        return pd.read_csv(folder / name, float_precision="round_trip")

    def check(actual, expected) -> None:
        assert len(actual) == len(expected)
        assert all(close(a, b) for a, b in zip(actual, expected, strict=True))

    processed = ROOT / "processed"
    integrated = read(processed, "muestreos_integracion_interjornada.csv").dropna(subset=["valor_integrado"])
    samples = read(TABLES, "tabla_02_caracterizacion_muestras.csv")
    check(samples["valor"], integrated["valor_integrado"])
    assert samples["jornada_muestreo"].tolist() == integrated["jornadas_elegibles"].tolist()
    campaigns = read(TABLES, "tabla_12_caracterizacion_por_campana.csv")
    liquid_n = campaigns[campaigns["Material"].isin(["Aguas verdes", "Purines"]) &
                         campaigns["Determinación"].eq("Nitrógeno total")]
    assert set(zip(liquid_n["Material"], liquid_n["Campaña"], strict=True)) == {
        (material, campaign) for material in ("Aguas verdes", "Purines") for campaign in ("M2", "M3")
    }
    raw_mass = read(processed, "muestreos_transformacion_masa_interjornada.csv")
    mass = read(TABLES, "tabla_13_transformacion_masa.csv")
    check(mass["Factor de retención de masa húmeda (kg/kg)"],
          raw_mass["mass_ratio_precomp_over_fresh"].fillna(raw_mass["mass_ratio_integrado"]))

    stage = read(processed, "acv_impacto_por_etapa_escenario.csv").set_index(["Escenario", "Etapa"])
    canonical = read(processed, "acv_impacto_total_por_escenario.csv").set_index("Escenario")
    reference = float(canonical["referencia_funcional_estiercol_fresco_kg"].iloc[0])
    assert canonical["referencia_funcional_estiercol_fresco_kg"].eq(reference).all()
    totals = read(TABLES, "tabla_08_impactos_totales_por_escenario.csv")
    contributions = read(TABLES, "tabla_07_impactos_por_etapa.csv")
    comparisons = read(TABLES, "tabla_09_comparacion_escenarios.csv").set_index("categoria_impacto")
    check(contributions["resultado_por_kg_estiercol_fresco"], contributions["resultado_equivalente"] / reference)
    for category, (column, _) in IMPACT_COLUMNS.items():
        stage_rows = contributions[contributions["categoria_impacto"].eq(category)]
        by_stage = stage_rows.groupby(["escenario", "etapa"])["resultado_equivalente"].sum().sort_index()
        assert by_stage.index.tolist() == stage.index.sort_values().tolist()
        check(by_stage, stage[column].sort_index())
        annual = totals[totals["categoria_impacto"].eq(category)].set_index("escenario").sort_index()
        check(annual["resultado_total"], canonical[column].sort_index())
        check(annual["resultado_por_kg_estiercol_fresco"], annual["resultado_total"] / reference)
        a, b = annual["resultado_total"]
        row = comparisons.loc[category]
        check([row["escenario_A"], row["escenario_B"], row["diferencia_absoluta_B_menos_A"]], [a, b, b - a])
        check([row["diferencia_porcentual_B_vs_A"], row["reduccion_porcentual_A_vs_B"]],
              [100 * (b - a) / a, 100 * (b - a) / b])

    emissions = read(TABLES, "tabla_06_emisiones_por_etapa.csv")
    check(emissions["valor_por_kg_estiercol_fresco"], emissions["valor"] / reference)
    model_emissions = read(processed, "ACV_resumen_emisiones.csv").set_index(["Escenario", "Etapa"])
    total_indirect = model_emissions[["N2O_ec5", "N2O_ec6", "N2O_ec16", "N2O_ec18"]].sum(axis=1)
    tabulated_indirect = emissions[emissions["tipo_emision"].eq("Indirecta")]
    tabulated_indirect = tabulated_indirect.groupby(["escenario", "etapa"])["valor"].sum()
    check(tabulated_indirect.reindex(total_indirect.index, fill_value=0), total_indirect)

    resources = read(TABLES, "tabla_15_recursos_operativos.csv")
    check(resources["Cantidad por unidad funcional"], resources["Cantidad anual"] / reference)
    ledger = read(TABLES, "tabla_14_balance_n_tan.csv")
    canonical_ledger = read(processed, "reactive_n_ledger.csv")
    assert ledger["Etapa del sistema"].tolist() == canonical_ledger["stage"].tolist()
    for title, key in (("N total de entrada", "n_total_in_kg"), ("TAN de entrada", "tan_in_kg"),
                       ("TAN remanente", "tan_out_kg"), ("Residuo del cierre", "mass_balance_residual_kg")):
        check(ledger[f"{title} (kg N/año)"], canonical_ledger[key])

    for artifact in (TABLES / "resumen_resultados_para_redaccion.md", GRAPHICS / "README_GRAFICOS.md"):
        content = artifact.read_text(encoding="utf-8")
        assert "corrida definitiva M3" in content and "PROVISIONAL M1–M2" not in content
        for target in re.findall(r"\]\((\.\./[^)]+)\)", content):
            assert (artifact.parent / target).is_file(), f"Referencia sin destino: {target}"


def validate_methodology_tables() -> None:
    """Verify the methodology's other table inputs against their producers."""
    from generate_thesis_tables import (
        diccionario_variables,
        tabla_03_flujos_icv,
        tabla_04_parametros_modelo_acv,
        tabla_05_factores_emision_y_caracterizacion,
        tabla_10_procedencia_datos_icv,
        tabla_11_trazabilidad_metodologica_a1_b2,
    )

    producers = (
        tabla_03_flujos_icv, tabla_04_parametros_modelo_acv,
        tabla_05_factores_emision_y_caracterizacion, tabla_10_procedencia_datos_icv,
        tabla_11_trazabilidad_metodologica_a1_b2, diccionario_variables,
    )
    with tempfile.TemporaryDirectory(prefix="tfg_methodology_tables_") as folder:
        for produce in producers:
            expected = produce(output_dir=Path(folder))
            actual = TABLES / expected.name
            if actual.read_text(encoding="utf-8-sig") != expected.read_text(encoding="utf-8-sig"):
                raise ValueError(f"La tabla {actual.name} no corresponde a los insumos M3 vigentes.")


def validate_m3_academic_inputs() -> None:
    """Check the published tables, figures and sensitivity inputs without writing to them."""
    validate_sensitivity_freshness()
    validate_nitrogen_freshness()
    validate_m3_tables()
    validate_graph_sources_and_freshness()


if __name__ == "__main__":
    validate_m3_academic_inputs()
    print("VALIDACIÓN ACADÉMICA M3: PASS (tablas, figuras y vigencia de sensibilidades)")
