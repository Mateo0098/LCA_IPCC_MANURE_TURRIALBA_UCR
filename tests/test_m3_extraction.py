from __future__ import annotations

import csv
import io
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_sampling_ingestion import ingest_all, summarize_intrajornada
from compute_sample_parameters import extract_gravimetric_normalized
from extract_analysis_results import extract_cia_normalized, extract_lasa_normalized
from sampling_ingestion_config import M3_SOURCE_CONTRACT, journey_source_status


def m3_source(index):
    folder = ROOT / "Academic_documents/resultados CIA y LASA muestreo 3"
    patterns = ["*.pdf", "AO-00432*", "AO-00429*", "AO-00441*", "muestreo3*"]
    return {
        **M3_SOURCE_CONTRACT[index], "jornada": "M3",
        "revision_documental": "",
        "absolute_path": next(folder.glob(patterns[index])),
        "fuente_metodo": "Contrato metodológico vigente; revisión M3 pendiente",
        "uso_modelo": "solo_trazabilidad", "motivo_uso": "M3 pendiente de revisión científica",
    }


class M3ExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lasa = extract_lasa_normalized(m3_source(0), ROOT)
        cls.cia = {i: extract_cia_normalized(m3_source(i), ROOT) for i in (1, 2, 3)}
        cls.bio = extract_gravimetric_normalized(m3_source(4), ROOT)
        cls.active = ingest_all()

    def test_lasa_nine_original_replicates(self):
        self.assertEqual(len(self.lasa), 9)
        self.assertEqual([r["valor"] for r in self.lasa], [.90, .84, 1., 1.01, .93, .93, 1.24, 1.38, 1.27])
        for sample in (1, 2, 3):
            rows = [r for r in self.lasa if r["identificador_muestra"] == f"M3-EF-{sample}"]
            self.assertEqual([r["replica_analitica"] for r in rows], [1, 2, 3])
        self.assertEqual({r["unidad"] for r in self.lasa}, {"% masa"})
        self.assertEqual({r["id_reporte_laboratorio"] for r in self.lasa}, {"043-26 B"})
        m2 = [r for r in self.active if r["jornada_muestreo"] == "M2" and r["laboratorio"] == "LASA"]
        self.assertEqual({r["id_reporte_laboratorio"] for r in m2}, {"043-26"})

    def test_lasa_uncertainty_and_medians_are_not_repaired(self):
        b = self.lasa[3:6]
        self.assertEqual({r["incertidumbre_original"] for r in b}, {"0 08"})
        self.assertTrue(all(r["incertidumbre"] == "" and "incertidumbre_incompleta" in r["bandera_calidad"] for r in b))
        self.assertEqual({r["incertidumbre"] for r in self.lasa[:3]}, {.06})
        for row in self.lasa[6:]:
            self.assertEqual(row["mediana_reportada"], 1.32)
            self.assertEqual(row["mediana_calculada"], 1.27)
            self.assertIn("mediana_reportada_discrepante", row["bandera_calidad"])
        summary = summarize_intrajornada(self.lasa)[0]
        self.assertEqual(summary["numero_datos_validos"], 9)
        self.assertIn("incertidumbre_incompleta", summary["bandera_calidad"])
        self.assertIn("mediana_reportada_discrepante", summary["bandera_calidad"])

    def test_lasa_dates(self):
        for row in self.lasa:
            self.assertEqual(row["fecha_recepcion"], "12/10/26")
            self.assertEqual(row["fecha_analisis"], "16 de noviembre de 2026")
            self.assertEqual(row["fecha_emision"], "24/11/2026")
            self.assertEqual(row["fecha_muestreo"], "")

    def test_cia_ids_dates_and_full_excel_values(self):
        for index, code, reception, emission in ((1, "EP", "08/10/2026", "16/10/2026"), (2, "AV", "08/10/2026", "16/10/2026"), (3, "PU", "12/10/2026", "22/10/2026")):
            rows = self.cia[index]
            self.assertEqual({r["identificador_muestra"] for r in rows}, {f"M3-{code}-{n}" for n in (1, 2, 3)})
            self.assertEqual(len(rows), 9 if index == 1 else 6)
            workbook = openpyxl.load_workbook(m3_source(index)["absolute_path"], read_only=True)
            for row in rows:
                self.assertEqual(row["fecha_analisis"], "")
                self.assertEqual(row["fecha_recepcion"], reception)
                self.assertEqual(row["fecha_emision"], emission)
                number = int(row["celda_o_fila_origen"].split()[-1])
                sheet = workbook[row["hoja_origen"]]
                header = {"N total": "N", "carbono": "C", "relación C/N": "C/N", "densidad": "Densidad"}[row["variable"]]
                column = next(cell.column for cell in sheet[17] if str(cell.value).upper() == header.upper())
                self.assertEqual(row["valor"], workbook[row["hoja_origen"]].cell(number, column).value)
                if row["variable"] == "densidad":
                    self.assertEqual(row["metodo_analitico"], "densidad reportada")
            workbook.close()
        self.assertEqual([r["identificador_muestra"] for r in self.cia[2] if r["variable"] == "N total"], ["M3-AV-3", "M3-AV-1", "M3-AV-2"])

    def test_active_m3_keeps_cia_sample_ids_and_distinct_date_roles(self):
        selected = [row for row in self.active if row["jornada_muestreo"] == "M3"]
        by_report = {
            "101875": ("", {"M3-EP-1": "00432", "M3-EP-2": "00433", "M3-EP-3": "00434"}),
            "101874": ("2026-10-05", {"M3-AV-3": "00429", "M3-AV-1": "00430", "M3-AV-2": "00431"}),
            "101912": ("2026-10-12", {"M3-PU-1": "00441", "M3-PU-2": "00442", "M3-PU-3": "00443"}),
        }
        for row in selected:
            if row["laboratorio"] == "CIA":
                sampling, lab_ids = by_report[row["id_reporte_laboratorio"]]
                self.assertEqual(row["fecha_muestreo"], sampling)
                self.assertEqual(row["fecha_analisis"], "")
                self.assertEqual(row["id_muestra_laboratorio"], "AO-26-" + lab_ids[row["identificador_muestra"]])
            elif row["laboratorio"] == "LASA":
                self.assertEqual(row["fecha_revision_documental"], "2026-12-04")
                self.assertEqual(row["fecha_emision"], "24/11/2026")
                self.assertEqual(row["fecha_muestreo"], "")
            else:
                self.assertEqual(row["inicio_secado"], "2026-10-05T16:35")
                self.assertEqual(row["fecha_muestreo"], "")

    def test_gravimetry_uses_primary_masses_and_retains_flagged_rows(self):
        self.assertEqual(len(self.bio), 72)
        flagged = {r["identificador_muestra_origen"] for r in self.bio if r["bandera_calidad"]}
        self.assertEqual(flagged, {"B31", "B32"})
        a32 = next(r for r in self.bio if r["identificador_muestra_origen"] == "A32" and r["variable"] == "cenizas")
        self.assertAlmostEqual(a32["valor"], (38.4851 - 38.2152) / (39.6720 - 38.2152) * 100, places=10)
        summaries = summarize_intrajornada(self.bio)
        self.assertTrue(all("porcion_incinerada_excede_masa_seca_disponible" in r["bandera_calidad"] for r in summaries if r["material"] == "estiércol precompostado"))

    def test_active_m1_m2_values_and_summaries_are_preserved(self):
        baseline = subprocess.check_output([
            "git", "-c", f"safe.directory={ROOT.as_posix()}", "show",
            "bd4804e34647d0fa4ff125c8c3d3f052959f1bd3:processed/muestreos_observaciones_normalizadas.csv",
        ], cwd=ROOT).decode("utf-8")
        previous = list(csv.DictReader(io.StringIO(baseline)))
        historical = [row for row in self.active if row["jornada_muestreo"] in {"M1", "M2"}]
        self.assertEqual(len(previous), len(historical))
        self.assertEqual(len(self.active) - len(historical), 102)
        for old, new in zip(previous, historical, strict=True):
            for field in set(old) - {"fecha_analisis"}:
                self.assertEqual(old[field], str(new.get(field, "")))
            if old["laboratorio"] == "CIA":
                self.assertEqual(old["fecha_analisis"], new["fecha_emision"])
            else:
                self.assertEqual(old["fecha_analisis"], new["fecha_analisis"])
        self.assertEqual(journey_source_status("M3")["estado"], "completa")
        self.assertTrue(all(r["fecha_analisis"] == "" and r["fecha_emision"] for r in self.active if r["laboratorio"] == "CIA"))

    def test_gravimetric_auxiliary_formulas_are_ignored(self):
        source = m3_source(4)
        workbook = openpyxl.load_workbook(source["absolute_path"])
        workbook["Data"]["E29"] = "=1/0"
        workbook["Data"]["J22"] = 999
        with patch("compute_sample_parameters.openpyxl.load_workbook", return_value=workbook):
            self.assertEqual(extract_gravimetric_normalized(source, ROOT), self.bio)
        workbook.close()

    def test_gravimetric_impossible_order_is_flagged_without_exclusion(self):
        source = m3_source(4)
        workbook = openpyxl.load_workbook(source["absolute_path"])
        workbook["Data"]["F29"] = workbook["Data"]["D29"].value + 1
        with patch("compute_sample_parameters.openpyxl.load_workbook", return_value=workbook):
            rows = extract_gravimetric_normalized(source, ROOT)
        self.assertEqual(len(rows), 72)
        self.assertTrue(all("masas_fuera_de_orden_fisico" in row["bandera_calidad"] for row in rows if row["identificador_muestra_origen"] == "A32"))
        workbook.close()

    def test_nonpositive_gravimetric_denominator_is_rejected(self):
        source = m3_source(4)
        workbook = openpyxl.load_workbook(source["absolute_path"])
        workbook["Data"]["D29"] = workbook["Data"]["C29"].value
        with patch("compute_sample_parameters.openpyxl.load_workbook", return_value=workbook):
            with self.assertRaisesRegex(ValueError, "denominadora no positiva"):
                extract_gravimetric_normalized(source, ROOT)
        workbook.close()


if __name__ == "__main__":
    unittest.main()
