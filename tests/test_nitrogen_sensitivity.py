from __future__ import annotations

import math
import sys
from pathlib import Path

import pandas as pd
import pytest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate_nitrogen_sensitivity as nitrogen  # noqa: E402


@pytest.fixture(scope="module")
def products():
    return [pd.read_csv(nitrogen.acv.OUTPUT / name, float_precision="round_trip") for name in nitrogen.TABLES]


def test_central_decomposition_and_functional_unit(products):
    comparison, _, contributions, _, _ = products
    for category, rows in comparison.groupby("Categoría"):
        central = rows[rows["Caso"].eq("Central")].iloc[0]
        annual = contributions[contributions["Categoría"].eq(category)].groupby(
            contributions["Etapa"].str[0]
        )["Impacto"].sum()
        assert list(annual) == pytest.approx([central["Impacto A"], central["Impacto B"]])
        reference = rows["Estiércol de referencia (kg/año)"]
        for annual_col, functional_col in (("Impacto A", "Impacto A por UF"), ("Impacto B", "Impacto B por UF"),
                                           ("B − A", "B − A por UF")):
            assert list(rows[annual_col] / reference) == pytest.approx(list(rows[functional_col]), abs=1e-14)
    assert "NO₃⁻" not in set(contributions.loc[contributions["Categoría"].str.endswith("terrestre"), "Sustancia"])


def test_fresh_n_keeps_a2_mass_based_nh3_and_propagates_tan(products):
    comparison, stages, _, _, _ = products
    levels = stages[stages["Ejercicio"].str.startswith("Variabilidad")]
    assert set(levels["Caso"]) == {"M1", "M2", "M3"}
    assert levels.loc[levels["stage"].str.startswith("A2"), "nh3_n_kg"].nunique() == 1
    for _, rows in levels.groupby("Caso"):
        rows = rows.set_index(rows["stage"].str[:2])
        for source, destination in (("A1", "A2"), ("A3", "A4"), ("B1", "B2")):
            assert rows.loc[source, "n_total_out_kg"] == rows.loc[destination, "n_total_in_kg"]
            assert rows.loc[source, "tan_out_kg"] == rows.loc[destination, "tan_in_kg"]
        assert (rows["tan_in_kg"] <= rows["n_total_in_kg"]).all()
    assert set(comparison.loc[comparison["Ejercicio"].str.startswith("Variabilidad"), "Menor impacto"]) == {"A"}


def test_generation_changes_mass_vs_and_emissions_but_cancels_annual_difference(products):
    comparison, stages, _, _, _ = products
    bulk = stages[stages["Caso"].eq("Central") | stages["Ejercicio"].str.startswith("Supuesto")]
    for code in ("A1", "A2", "A3", "B1"):
        stage = bulk.loc[bulk["stage"].str.startswith(code)].sort_values("Generación diaria (% peso vivo)")
        for column in ("manure_kg_per_year", "vs_for_ch4_kg_per_year", "ch4_total_kg", "n_total_in_kg"):
            series = stage[column]
            if code in ("A1", "A2"):
                assert max(series) - min(series) <= 1e-6
            else:
                assert series.diff().dropna().gt(0).all()
    for _, rows in comparison[comparison["Caso"].isin(bulk["Caso"])].groupby("Categoría"):
        assert list(rows["B − A"]) == pytest.approx([rows["B − A"].iat[0]] * 3)
        assert rows["B − A por UF"].is_monotonic_decreasing


def test_liquid_diagnostic_excludes_m1_and_resolves_threshold_flanks(products):
    comparison, stages, _, liquid, thresholds = products
    assert set(liquid["Referencia Kjeldahl"]) == set(nitrogen.LIQUID)
    assert (liquid["TAN modelado (kg N/año)"] > liquid["N extrapolado (kg N/año)"]).all()
    assert (liquid["TAN condicionado (kg N/año)"] < liquid["N extrapolado (kg N/año)"]).all()
    assert thresholds["Inversión dentro de 0–1"].all()
    assert (thresholds["B − A por debajo"] < 0).all() and (thresholds["B − A por encima"] > 0).all()
    assert all(math.isclose(x, 0, abs_tol=1e-9) for x in thresholds["B − A en el cruce"])
    records = comparison[comparison["Ejercicio"].str.startswith("Diagnóstico")].set_index(["Categoría", "Caso"])
    for _, row in thresholds[~thresholds["Referencia de A4"].eq("Central")].iterrows():
        expected = "A" if row["Fracción de carga B2 en la referencia"] > row["Fracción crítica B2"] else "B"
        assert records.loc[(row["Categoría"], row["Referencia de A4"]), "Menor impacto"] == expected
    conditioned = stages[stages["Ejercicio"].str.startswith("Diagnóstico")]["unresolved_transfer_n_kg"].dropna()
    assert len(conditioned) == 6 and conditioned.gt(0).all()


def test_freshness_rejects_a_modified_product(tmp_path):
    for name in (*nitrogen.TABLES, nitrogen.FIGURE, nitrogen.PROVENANCE):
        (tmp_path / name).write_bytes((nitrogen.acv.OUTPUT / name).read_bytes())
    nitrogen.validate_freshness(tmp_path)
    table = tmp_path / nitrogen.TABLES[0]
    table.write_bytes(table.read_bytes() + b"\n")
    with pytest.raises(RuntimeError, match="huellas.*difieren"):
        nitrogen.validate_freshness(tmp_path)
