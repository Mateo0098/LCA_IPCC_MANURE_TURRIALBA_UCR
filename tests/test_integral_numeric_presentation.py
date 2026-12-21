from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from generate_integral_tfg_docx import OUT_DOCX as DOCX  # noqa: E402


PARTIAL_DOCX = [
    ROOT / "outputs" / "documentos_tfg" / "metodologia_desarrollada_tfg.docx",
    ROOT / "outputs" / "documentos_tfg" / "resultados_desarrollados_tfg.docx",
    ROOT / "outputs" / "documentos_tfg" / "conclusiones_desarrolladas_tfg.docx",
]


def visible_text(path: Path) -> str:
    document = Document(path)
    return "\n".join(
        [paragraph.text for paragraph in document.paragraphs]
        + [
            cell.text
            for table in document.tables
            for row in table.rows
            for cell in row.cells
        ]
    )


class IntegralNumericPresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.document = Document(DOCX)
        cls.text = visible_text(DOCX)
        cls.partial_text = "\n".join(visible_text(path) for path in PARTIAL_DOCX)

    def test_small_nonzero_results_remain_visible(self) -> None:
        self.assertIn("8,014 × 10⁻⁴", self.text)

    def test_experimental_dispersion_is_explicit(self) -> None:
        self.assertIn("La dispersión corresponde a la desviación estándar entre promedios de campaña", self.text)
        self.assertIn("dos decimales de reporte del CIA", self.text)

    def test_published_factors_retain_values(self) -> None:
        from generate_integral_tfg_docx import assets_by_label
        table = assets_by_label(self.document)["Tabla 21"][1]
        values = [row.cells[3].text for row in table.rows[1:]]
        for expected in ("27", "273", "13,47"):
            self.assertIn(expected, values)

    def test_no_negative_zero_or_decimal_stage_codes(self) -> None:
        self.assertNotRegex(self.text, r"(?<!\d)[−-]0(?:,0+)?(?:\s|$)")
        self.assertNotRegex(self.text, r"\b[AB][1-4][,.]0+\b")

    def test_exact_dates_and_codes_are_preserved(self) -> None:
        for value in ("2025", "2026", "A1", "B2", "M1", "M2"):
            self.assertIn(value, self.text)

    def test_derived_percentages_are_consistent_across_narrative_sections(self) -> None:
        for obsolete in ("53,93 %", "81,99 %", "70,63 %", "93,14 %", "62,92 %", "47,44 %"):
            self.assertNotIn(obsolete, self.text)
        for expected in ("47,5 %", "35,8 %", "56,1 %", "95,8 %", "2,638 %"):
            self.assertIn(expected, self.text)

    def test_partial_documents_do_not_restore_known_excess_precision(self) -> None:
        for obsolete in (
            "0,333106919016",
            "3\u00a0170,113530",
            "0,120634221",
            "182,50 L/año",
            "26\u00a0278,73 kg/año",
        ):
            self.assertNotIn(obsolete, self.partial_text)
        self.assertIn("182,5 L/año", self.partial_text)


if __name__ == "__main__":
    unittest.main()
