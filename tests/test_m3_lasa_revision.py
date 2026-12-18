"""Pruebas de revisión LASA sin publicar el documento restringido."""
from types import SimpleNamespace
from unittest.mock import patch
import unittest

from test_m3_extraction import ROOT, m3_source
from extract_analysis_results import extract_lasa_normalized


class LasaRevisionTests(unittest.TestCase):
    def test_revision_id_and_resolved_flags_from_synthetic_report(self):
        text = "Informe de análisis N° 043-26 B v2\nCuadro I.\n"
        for key in "ABC":
            text += f"{key}\n1 1,00 ± 0,08\n2 1,10 ± 0,08\n3 1,20 ± 0,08\nMediana 1,10 ± 0,08\n"
        reader = SimpleNamespace(pages=[SimpleNamespace(extract_text=lambda: text)])
        with patch("pypdf.PdfReader", return_value=reader):
            rows = extract_lasa_normalized(m3_source(0), ROOT)
        self.assertEqual(len(rows), 9)
        self.assertEqual({r["id_reporte_laboratorio"] for r in rows}, {"043-26 B v2"})
        self.assertTrue(all(r["bandera_calidad"] == "" for r in rows))
        self.assertEqual([r["valor"] for r in rows], [1., 1.1, 1.2] * 3)

    def test_local_corrected_report_preserves_individual_results(self):
        folder = ROOT / "Academic_documents/evidencia_restringida/m3"
        candidates = list(folder.glob("*v2.pdf"))
        if not candidates:
            self.skipTest("Evidencia LASA v2 restringida no disponible en este checkout")
        original = extract_lasa_normalized(m3_source(0), ROOT)
        revised = extract_lasa_normalized({**m3_source(0), "absolute_path": candidates[0]}, ROOT)
        self.assertEqual(len(revised), 9)
        for old, new in zip(original, revised):
            for field in ("valor", "unidad", "identificador_muestra", "replica_analitica", "fecha_recepcion", "fecha_analisis", "fecha_emision"):
                self.assertEqual(old[field], new[field])
        self.assertEqual({r["id_reporte_laboratorio"] for r in revised}, {"043-26 B v2"})
        self.assertTrue(all(r["bandera_calidad"] == "" for r in revised))
        self.assertEqual({r["incertidumbre"] for r in revised[3:6]}, {.08})
        self.assertEqual({r["mediana_reportada"] for r in revised[6:]}, {1.27})


if __name__ == "__main__":
    unittest.main()
