from __future__ import annotations

import sys
import unittest
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_integral_tfg_docx as integral  # noqa: E402


class IntegralAcademicCorrectionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corrected_text = "\n".join(integral.MASTER_PARAGRAPH_OVERRIDES.values())

    def test_reported_regressions_are_absent_from_overrides(self) -> None:
        folded = self.corrected_text.casefold()
        for phrase in integral.ACADEMIC_REGRESSION_PHRASES:
            with self.subTest(phrase=phrase):
                self.assertNotIn(phrase.casefold(), folded)

    def test_corrected_narrative_citations_are_present(self) -> None:
        for citation in (
            "Vargas Sarmiento (2023)",
            "Rojas-Molina y Elizondo-Salazar (2020)",
            "Komakech et al. (2015)",
            "International Organization for Standardization, 2006",
        ):
            with self.subTest(citation=citation):
                self.assertIn(citation, self.corrected_text)

    def test_climate_values_are_preserved_with_defined_meaning(self) -> None:
        paragraph = integral.MASTER_PARAGRAPH_OVERRIDES[100]
        self.assertIn("Calderón Araya y Chaves Solera (2020)", paragraph)
        self.assertIn("precipitación total anual promedio de 2\u00a0375,6 mm en el período 2016–2019", paragraph)
        self.assertIn("medias mensuales de temperatura máxima en abril, mayo y junio", paragraph)
        self.assertIn("28,2 °C, 28,5 °C y 28,3 °C, respectivamente", paragraph)

    def test_jjagwe_warning_preserves_approved_benchmark(self) -> None:
        paragraph = integral.MASTER_PARAGRAPH_OVERRIDES[86]
        self.assertIn("3,943 × 10⁻⁵ g N₂O/kg", paragraph)
        self.assertIn("39,43 mg N₂O/kg", paragraph)
        self.assertIn("sin tratarla como una validación del modelo", paragraph)

    def test_page_numbering_is_continuous_and_hidden_on_cover(self) -> None:
        document = Document()
        document.add_section(WD_SECTION.NEW_PAGE)
        integral.configure_page_numbering(document)

        self.assertTrue(document.sections[0].different_first_page_header_footer)
        self.assertIn(
            integral.VERSION_LABEL,
            "\n".join(
                paragraph.text
                for paragraph in document.sections[0].first_page_header.paragraphs
            ),
        )
        first_page_instructions = [
            (node.text or "").strip()
            for paragraph in document.sections[0].first_page_footer.paragraphs
            for node in paragraph._p.iter(qn("w:instrText"))
        ]
        self.assertNotIn("PAGE", first_page_instructions)
        footer_instructions = [
            (node.text or "").strip()
            for paragraph in document.sections[0].footer.paragraphs
            for node in paragraph._p.iter(qn("w:instrText"))
        ]
        self.assertIn("PAGE", footer_instructions)
        self.assertTrue(document.sections[1].footer.is_linked_to_previous)

    def test_table_of_contents_is_native_navigable_and_automatically_updated(self) -> None:
        document = Document()
        marker = integral.add_preliminaries(document)

        instructions = [
            node.text or ""
            for paragraph in document.paragraphs
            for node in paragraph._p.iter(qn("w:instrText"))
            if "TOC" in (node.text or "")
        ]
        self.assertEqual(len(instructions), 1)
        self.assertIn('TOC \\o "1-3" \\h \\z \\u', instructions[0])
        update_fields = document.settings.element.find(qn("w:updateFields"))
        self.assertIsNotNone(update_fields)
        self.assertEqual(update_fields.get(qn("w:val")), "true")

        toc_titles = [
            paragraph
            for paragraph in document.paragraphs
            if paragraph.text.strip() == "Contenido"
        ]
        self.assertEqual(len(toc_titles), 1)
        self.assertEqual(toc_titles[0].style.name, integral.TOC_STYLE_NAME)
        outline_level = toc_titles[0].style.element.get_or_add_pPr().find(
            qn("w:outlineLvl")
        )
        self.assertIsNotNone(outline_level)
        self.assertEqual(outline_level.get(qn("w:val")), "9")
        preliminary_text = [paragraph.text for paragraph in document.paragraphs]
        self.assertFalse(
            any(heading in preliminary_text for heading in integral.EXPECTED_HEADINGS)
        )
        self.assertEqual(marker.text, "__LISTA_SIGLAS__")

    def test_renumbering_does_not_replace_new_labels_twice(self) -> None:
        self.assertEqual(
            integral.renumber("Tabla 1, Tabla 7 y Tabla 12", integral.RESULTS_LABELS),
            "Tabla 7, Tabla 13 y Tabla 18",
        )


if __name__ == "__main__":
    unittest.main()
