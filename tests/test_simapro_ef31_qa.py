from __future__ import annotations

import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd
from numpy.testing import assert_allclose


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_simapro_ef31_qa as qa  # noqa: E402
from generate_simapro_ef31_qa import (  # noqa: E402
    build_observation_template,
    build_current_inventory,
    build_summary,
    build_unit_cases,
    validate_against_canonical_impacts,
)


class SimaProEF31QATests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.unit_cases = build_unit_cases()
        cls.inventory = build_current_inventory()

    def test_all_active_factor_combinations_have_unit_case(self) -> None:
        factors = pd.read_csv(ROOT / "processed" / "acv_factores_equivalencia.csv")
        self.assertEqual(len(self.unit_cases), len(factors))
        self.assertEqual(len(self.unit_cases), 9)
        keys = ["flujo_python", "compartimento_python", "categoria_ef31"]
        self.assertFalse(self.unit_cases.duplicated(keys).any())
        self.assertTrue((self.unit_cases["cantidad_entrada"] == 1.0).all())
        self.assertTrue(
            (self.unit_cases["factor_python"] == self.unit_cases["resultado_python_esperado"]).all()
        )

    def test_current_inventory_reproduces_active_ef_subtotals(self) -> None:
        validate_against_canonical_impacts(self.inventory)
        self.assertTrue(self.inventory["corrida_python"].eq("definitiva con M3").all())
        self.assertFalse(self.inventory["flujo_python"].str.contains("Electricidad", case=False).any())
        self.assertFalse(self.inventory["unidad"].str.contains("kWh", case=False).any())
        self.assertEqual(
            set(self.inventory["origen_emision"]),
            {"manejo del estiércol", "combustión operacional de diésel"},
        )

    def test_m3_subtotals_with_observed_m1_m2_factors(self) -> None:
        keys = ["flujo_python", "compartimento_python", "categoria_ef31", "unidad_factor_python"]
        registry = pd.read_csv(qa.OUTPUT_DIR / "registro_presencial_simapro_2026-10-07.csv",
                               keep_default_na=False)
        for frame in (self.unit_cases, registry):
            self.assertFalse(frame.duplicated(keys[:3]).any(), frame[keys].to_string(index=False))

        observed = "factor_simapro_observado"
        matched = self.unit_cases[keys + ["factor_python"]].merge(
            registry[keys + [observed, "unidad_simapro", "unidad_resultado", "subcompartimento_simapro"]],
            on=keys, how="outer", validate="one_to_one", indicator=True,
        )
        incomplete = matched.loc[matched["_merge"].ne("both"), keys + ["_merge"]]
        self.assertTrue(incomplete.empty, incomplete.to_string(index=False))
        self.assertEqual(len(matched), 9)
        self.assertTrue(matched["unidad_simapro"].eq("kg").all())
        self.assertTrue(matched["unidad_resultado"].eq(matched["categoria_ef31"].map(qa.RESULT_UNITS)).all())
        matched[observed] = pd.to_numeric(matched[observed], errors="raise")
        different = matched.loc[matched[observed].ne(matched["factor_python"])]
        self.assertTrue(different.empty, different.to_string(index=False))
        terrestrial_ammonia = matched["flujo_python"].eq("Ammonia") & matched["categoria_ef31"].eq(
            "Eutrofización terrestre"
        )
        self.assertEqual(matched.loc[terrestrial_ammonia, observed].item(), 13.47)
        nitrate = matched["flujo_python"].eq("Nitrate")
        self.assertEqual(matched.loc[nitrate, "compartimento_python"].item(), "fresh water")
        self.assertEqual(matched.loc[nitrate, "subcompartimento_simapro"].item(), "river")

        recalculated = self.inventory.merge(matched[keys + [observed]], on=keys, how="left",
                                            validate="many_to_one")
        self.assertFalse(recalculated[observed].isna().any())
        self.assertEqual(set(recalculated["flujo_python"]), set(matched["flujo_python"]))
        self.assertTrue(recalculated["unidad"].eq("kg/año").all())
        diesel = recalculated["origen_emision"].eq("combustión operacional de diésel")
        self.assertEqual(set(recalculated.loc[diesel, "flujo_python"]),
                         {"Carbon dioxide (fossil)", "Methane (fossil)", "Nitrous oxide"})
        self.assertNotIn("Methane biogenic", recalculated.loc[diesel, "flujo_python"].values)
        recalculated["resultado_python_esperado"] = recalculated["cantidad_elemental"] * recalculated[observed]
        validate_against_canonical_impacts(recalculated)

        impacts = pd.read_csv(qa.IMPACT_PATH)
        canonical = impacts.assign(**{
            "Cambio climático": impacts["clima_manejo_ef31_kg_co2eq"] + impacts["clima_diesel_ef31_kg_co2eq"],
            "Eutrofización terrestre": impacts["impacto_eutrofizacion_terrestre_mol_neq"],
            "Eutrofización marina": impacts["impacto_eutrofizacion_marina_kg_neq"],
        }).groupby("Escenario")[list(qa.RESULT_UNITS)].sum()
        summary = build_summary(recalculated)
        self.assertEqual(len(summary), 6)
        self.assertEqual(set(summary["escenario"]), {"A", "B"})
        self.assertEqual(set(summary["categoria_ef31"]), set(qa.RESULT_UNITS))
        for row in summary.itertuples(index=False):
            with self.subTest(scenario=row.escenario, category=row.categoria_ef31):
                self.assertEqual(row.unidad_resultado, qa.RESULT_UNITS[row.categoria_ef31])
                assert_allclose(row.resultado_python_esperado, canonical.loc[row.escenario, row.categoria_ef31],
                                rtol=1e-12, atol=1e-12)

    def test_summary_has_only_verifiable_ef_categories(self) -> None:
        summary = build_summary(self.inventory)
        self.assertEqual(len(summary), 6)
        self.assertEqual(set(summary["escenario"]), {"A", "B"})
        self.assertEqual(
            set(summary["categoria_ef31"]),
            {"Cambio climático", "Eutrofización terrestre", "Eutrofización marina"},
        )
        self.assertTrue(summary["resultado_simapro_observado"].eq("").all())

    def test_observation_template_is_blank_for_simapro_fields(self) -> None:
        template = build_observation_template(self.unit_cases)
        for column in [
            "version_simapro",
            "nombre_metodo_simapro",
            "factor_simapro_observado",
            "resultado_simapro_observado",
            "clasificacion_A_H",
            "evidencia_conservada",
        ]:
            self.assertTrue(template[column].eq("").all(), column)

    def test_generator_does_not_depend_on_session_evidence(self) -> None:
        with TemporaryDirectory(dir=ROOT) as temporary:
            output_dir = Path(temporary) / "qa_output_without_session_evidence"
            with patch.object(qa, "OUTPUT_DIR", output_dir), redirect_stdout(StringIO()):
                qa.main()

            expected = {
                "casos_unitarios_python_ef31.csv",
                "inventario_m3_para_simapro.csv",
                "resumen_python_m3_ef31.csv",
                "plantilla_registro_presencial_simapro.csv",
                "MANIFIESTO_QA_QC.md",
            }
            self.assertEqual({path.name for path in output_dir.iterdir()}, expected)
            manifest = (output_dir / "MANIFIESTO_QA_QC.md").read_text(encoding="utf-8")
            self.assertIn("manifiesto de insumos", manifest)
            self.assertNotIn("2026-10-07", manifest)


if __name__ == "__main__":
    unittest.main()
