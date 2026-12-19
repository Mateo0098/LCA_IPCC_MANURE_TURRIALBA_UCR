from __future__ import annotations

import sys
import unittest
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_acv_sensitivity as sensitivity  # noqa: E402
from reactive_n_ledger import productive_emission_rows  # noqa: E402


class AcvSensitivityTests(unittest.TestCase):
    def test_central_case_reproduces_official_stage_impacts(self) -> None:
        central = sensitivity._impact_case(
            b0=sensitivity.REFERENCE_B0,
            liquid_mcf=sensitivity.REFERENCE_MCF,
        )
        self.assertLessEqual(sensitivity._validate_central(central), 1e-10)
        self.assertAlmostEqual(central["referencia_funcional_estiercol_fresco_kg"].iloc[0], 26278.725181)
        totals = sensitivity._totals(central).set_index("Escenario")
        for scenario, expected in (
            ("A", (3430.802610581455, 830.2823926282541, 21.059059530419624)),
            ("B", (6534.043901596634, 1293.719015325815, 47.94209715409578)),
        ):
            for actual, value in zip(totals.loc[scenario], expected):
                self.assertAlmostEqual(actual, value, places=9)

    def test_b0_changes_all_and_only_methane_management_stages(self) -> None:
        central = productive_emission_rows(b0_m3_ch4_per_kg_vs=0.24)
        high = productive_emission_rows(b0_m3_ch4_per_kg_vs=0.276)
        methane_stages = {("A", 1), ("A", 2), ("A", 3), ("B", 1)}
        for key in central:
            with self.subTest(key=key):
                if key in methane_stages:
                    self.assertAlmostEqual(high[key]["CH4_ec1"] / central[key]["CH4_ec1"], 1.15)
                else:
                    self.assertTrue(pd.isna(high[key]["CH4_ec1"]))

    def test_common_liquid_mcf_changes_only_a3_and_b1_methane(self) -> None:
        central = productive_emission_rows()
        low = productive_emission_rows(mcf_overrides_pct={("A", 3): 19.0, ("B", 1): 19.0})
        for key in central:
            with self.subTest(key=key):
                if key in {("A", 3), ("B", 1)}:
                    self.assertAlmostEqual(low[key]["CH4_ec1"] / central[key]["CH4_ec1"], 0.5)
                elif not pd.isna(central[key]["CH4_ec1"]):
                    self.assertEqual(low[key]["CH4_ec1"], central[key]["CH4_ec1"])
        central_frame = pd.DataFrame(central.values()).drop(columns="CH4_ec1")
        low_frame = pd.DataFrame(low.values()).drop(columns="CH4_ec1")
        pd.testing.assert_frame_equal(low_frame, central_frame, check_exact=True)

    def test_eutrophication_is_invariant_to_methane_parameters(self) -> None:
        central = sensitivity._totals(sensitivity._impact_case(b0=0.24, liquid_mcf=38.0))
        altered = sensitivity._totals(sensitivity._impact_case(b0=0.276, liquid_mcf=19.0))
        for column in (
            "impacto_eutrofizacion_terrestre_mol_neq",
            "impacto_eutrofizacion_marina_kg_neq",
        ):
            self.assertTrue((central[column] == altered[column]).all())

    def test_critical_mcf_is_inside_domain_and_closes_climate_difference(self) -> None:
        thresholds = []
        for b0 in sensitivity.B0_VALUES:
            with self.subTest(b0=b0):
                result = sensitivity._critical_mcf(b0)
                self.assertEqual(result["Existe inversión"], "Sí")
                critical = result["MCF crítico (%)"]
                thresholds.append(critical)
                self.assertGreater(critical, 0)
                self.assertLess(critical, sensitivity.REFERENCE_MCF)
                self.assertAlmostEqual(critical, result["Raíz analítica (%)"], places=11)
                self.assertAlmostEqual(result["Diferencia B − A en el umbral (kg CO₂-eq/año)"], 0)
                self.assertLess(result["Diferencia B − A inferior (kg CO₂-eq/año)"], 0)
                self.assertGreater(result["Diferencia B − A superior (kg CO₂-eq/año)"], 0)
        self.assertAlmostEqual(thresholds[1], 2.6380205, places=7)
        self.assertLess(thresholds[0], thresholds[1])
        self.assertLess(thresholds[1], thresholds[2])
        self.assertIsNone(sensitivity._domain_root(1.0, 2.0))
        self.assertIsNone(sensitivity._domain_root(0.0, 0.0))
        self.assertEqual(sensitivity._domain_root(0.0, 1.0), 0.0)
        self.assertEqual(sensitivity._domain_root(-1.0, 0.0), 100.0)

    def test_field_pump_changes_only_electricity(self) -> None:
        reference = sensitivity._operational_case()
        alternative = sensitivity._operational_case(field_pump=True)
        for inventory, expected in ((reference, 184.78125), (alternative, 53.2291666667)):
            electric = inventory[inventory["flujo"].eq("Electricidad")]
            for quantity in electric["cantidad_anual"]:
                self.assertAlmostEqual(quantity, expected, places=9)
        diesel_reference, diesel_alternative = (
            inventory[inventory["flujo"].eq("Diésel")]["cantidad_anual"].tolist()
            for inventory in (reference, alternative)
        )
        self.assertEqual(diesel_reference, diesel_alternative)
        self.assertEqual(diesel_alternative, [182.5, 182.5])
        central = sensitivity._impact_case(resources=reference)
        case = sensitivity._impact_case(resources=alternative)
        sensitivity._validate_perturbation(case, central, field_pump=True)
        deltas = sensitivity._totals(case)[sensitivity.CLIMATE] - sensitivity._totals(central)[sensitivity.CLIMATE]
        self.assertAlmostEqual(deltas.iloc[0], deltas.iloc[1], places=11)
        self.assertAlmostEqual(deltas.iloc[0], -5.459411458333, places=10)

    def test_b0_changes_the_ranking_at_the_same_near_threshold_mcf(self) -> None:
        lower = []
        for b0 in sensitivity.B0_VALUES:
            case = sensitivity._totals(sensitivity._impact_case(b0=b0, liquid_mcf=2.6))
            lower.append(sensitivity._lower_scenario(*case[sensitivity.CLIMATE]))
        self.assertEqual(lower, ["A", "B", "B"])

    def test_perturbations_preserve_canonical_files_and_later_default_runs(self) -> None:
        before = {path: sensitivity.sha256(path) for path in sensitivity.CANONICAL_GUARDS}
        reference = sensitivity._impact_case()
        sensitivity._impact_case(b0=0.204, liquid_mcf=2.5, resources=sensitivity._operational_case(field_pump=True))
        pd.testing.assert_frame_equal(sensitivity._impact_case(), reference, check_exact=True)
        self.assertEqual(before, {path: sensitivity.sha256(path) for path in before})

    def test_invalid_overrides_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            productive_emission_rows(mcf_overrides_pct={("A", 4): 10.0})
        with self.assertRaises(ValueError):
            productive_emission_rows(mcf_overrides_pct={("A", 3): 101.0})
        with self.assertRaises(ValueError):
            productive_emission_rows(b0_m3_ch4_per_kg_vs=-0.1)


if __name__ == "__main__":
    unittest.main()
