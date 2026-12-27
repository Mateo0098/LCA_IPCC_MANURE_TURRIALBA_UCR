from __future__ import annotations

import sys
import unittest
from csv import DictReader
from decimal import Decimal
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_integral_tfg_docx as integral  # noqa: E402


class IntegralSimaProAcademicTests(unittest.TestCase):
    @staticmethod
    def read(filename):
        with (ROOT / "outputs" / "qa_qc_simapro_ef31" / filename).open(encoding="utf-8-sig") as source:
            return list(DictReader(source))

    def test_aggregate_registry_matches_python_summary(self) -> None:
        comparison = self.read("registro_comparacion_agregada_simapro_2026-10-07.csv")
        python = self.read("resumen_python_provisional_m1_m2_ef31.csv")
        def key(row):
            return row["escenario"], row["categoria_ef31"], row["unidad_resultado"]
        self.assertEqual(len(comparison), 6)
        self.assertEqual({key(row) for row in comparison}, {key(row) for row in python})
        self.assertEqual({row["clasificacion_A_H"] for row in comparison}, {"A"})
        self.assertTrue(all("electricidad IMN excluida" in row["alcance"] for row in python))

    def test_aggregate_differences_are_simapro_minus_python(self) -> None:
        comparison = self.read("registro_comparacion_agregada_simapro_2026-10-07.csv")
        expected = self.read("resumen_python_provisional_m1_m2_ef31.csv")
        self.assertEqual(Decimal(comparison[0]["resultado_simapro_observado"])
                         - Decimal(expected[0]["resultado_python_esperado"]),
                         Decimal("-0.000019914095"))

    def test_unit_registry_preserves_nine_factors_and_seven_results(self) -> None:
        table = self.read("registro_presencial_simapro_2026-10-07.csv")
        self.assertEqual(len(table), 9)
        self.assertEqual(sum(row["clasificacion_A_H"] == "B" for row in table), 1)
        self.assertEqual(sum(bool(row["resultado_simapro_observado"]) for row in table), 7)

    def test_integral_limits_simapro_to_historical_scope(self) -> None:
        doc = Document(integral.OUT_DOCX)
        visible = "\n".join(doc.element.body.xpath(".//w:t/text()"))
        self.assertIn(integral.SIMAPRO_SCOPE, visible)
        self.assertIn("Los seis subtotales de M3 se comprobaron internamente", visible)
        self.assertIn("El inventario integrado con M3 no se ejecutó en SimaPro.", visible)
        self.assertNotIn("SimaPro − Python", visible)
        self.assertNotIn("3\u00a0167,9045", visible)
        self.assertNotIn("El inventario M3 se verificó en SimaPro", visible)


if __name__ == "__main__":
    unittest.main()
