import copy
import csv
import statistics
import unittest
from unittest.mock import patch

from test_m3_extraction import ROOT, m3_source
from build_sampling_ingestion import summarize_intrajornada
from build_sampling_integration import MASS_TRANSFORMATION_OUTPUT, OUTPUT, SOURCE, _build_row, build_mass_transformation_rows
from compute_sample_parameters import extract_gravimetric_normalized
from extract_analysis_results import extract_lasa_normalized
from sampling_integration_rules import RULES_BY_KEY
from validate_sampling_ingestion import _validate_source_cardinality, _validate_m3_summary_eligibility
from validate_sampling_integration import _rows, validate_estimates
import build_sampling_ingestion


class ApprovedEligibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = extract_gravimetric_normalized({**m3_source(4), "uso_modelo": "elegible"}, ROOT)
        cls.summary = summarize_intrajornada(cls.raw)

    def test_exclusion_scope_preserves_all_original_observations(self):
        self.assertEqual(len(self.raw), 72)
        excluded = [r for r in self.raw if r["elegibilidad_observacion"] == "excluida"]
        self.assertEqual({(r["identificador_muestra_origen"], r["variable"]) for r in excluded}, {
            (origin, variable) for origin in ("B31", "B32") for variable in ("cenizas", "sólidos volátiles")
        })
        self.assertEqual(len(excluded), 4)
        self.assertTrue(all(r["decision_elegibilidad"] == "M3-04B" and r["motivo_elegibilidad"] for r in excluded))
        self.assertTrue(all(r["elegibilidad_observacion"] == "elegible" for r in self.raw if r["identificador_muestra_origen"] == "B33"))

    def test_equal_composite_weight_and_seven_eligible_replicates(self):
        rows = [r for r in self.raw if r["tipo_material"] == "estiércol precompostado" and r["variable"] == "cenizas" and r["elegibilidad_observacion"] == "elegible"]
        means = [statistics.mean(r["valor"] for r in rows if r["identificador_muestra"] == f"M3-EP-{number}") for number in (1, 2, 3)]
        summary = next(r for r in self.summary if r["material"] == "estiércol precompostado" and r["variable"] == "cenizas")
        self.assertEqual(summary["promedio_jornada"], statistics.mean(means))
        self.assertNotAlmostEqual(summary["promedio_jornada"], statistics.mean(r["valor"] for r in rows), places=6)
        self.assertEqual((summary["numero_muestras_compuestas"], summary["numero_replicas_analiticas"], summary["numero_datos_validos"], summary["numero_observaciones_originales"], summary["numero_observaciones_excluidas"]), (3, 7, 7, 9, 2))

    def test_drying_values_unchanged_and_approved_diagnostic(self):
        unfiltered = [{**row, "elegibilidad_observacion": "elegible"} for row in self.raw]
        previous = summarize_intrajornada(unfiltered)
        for row in self.summary:
            if row["variable"] in {"humedad", "materia seca"}:
                self.assertEqual(row, next(r for r in previous if (r["material"], r["variable"]) == (row["material"], row["variable"])))
        with SOURCE.open(encoding="utf-8", newline="") as handle:
            baseline = list(csv.DictReader(handle))
        # Sustituir el subconjunto gravimétrico M3 por la extracción que se prueba.
        combined = [r for r in baseline if not (r["jornada"] == "M3" and r["metodo"] == "gravimetría")] + self.summary
        for variable, expected_m3, expected_integrated in (
            ("cenizas", 21.989846906804697, 23.98028315650105),
            ("sólidos volátiles", 78.0101530931953, 76.01971684349894),
        ):
            row = next(r for r in self.summary if r["material"] == "estiércol precompostado" and r["variable"] == variable)
            self.assertAlmostEqual(row["promedio_jornada"], expected_m3, delta=1e-12)
            rule = RULES_BY_KEY[("estiércol precompostado", variable)]
            self.assertAlmostEqual(float(_build_row(rule, combined)["valor_integrado"]), expected_integrated, delta=1e-12)
        mass = build_mass_transformation_rows(combined)
        m3 = next(r for r in mass if r["jornada"] == "M3")
        self.assertAlmostEqual(float(m3["mass_ratio_precomp_over_fresh"]), .6918115420079238, delta=1e-14)
        self.assertAlmostEqual(float(mass[-1]["mass_ratio_integrado"]), .5132448839913514, delta=1e-14)
        self.assertAlmostEqual(float(mass[-1]["mass_loss_pct_integrado"]), 48.675511600864866, delta=1e-12)

    def test_validator_requires_original_and_eligible_cardinality(self):
        source = {**m3_source(4), "path": "fuente_M3"}
        rows = [{key: str(value) for key, value in row.items()} for row in self.raw]
        errors = []
        _validate_source_cardinality(errors, source, rows)
        self.assertEqual(errors, [])
        for origin, variable in (("B31", "humedad"), ("B33", "cenizas"), ("A11", "cenizas")):
            altered = copy.deepcopy(rows)
            target = next(r for r in altered if r["identificador_muestra_origen"] == origin and r["variable"] == variable)
            target["elegibilidad_observacion"] = "excluida"
            errors = []
            _validate_source_cardinality(errors, source, altered)
            self.assertTrue(errors, (origin, variable))
        errors = []
        _validate_m3_summary_eligibility(errors, self.raw, self.summary)
        self.assertEqual(errors, [])
        wrong_summary = copy.deepcopy(self.summary)
        next(r for r in wrong_summary if r["material"] == "estiércol precompostado" and r["variable"] == "cenizas")["numero_datos_validos"] = 9
        errors = []
        _validate_m3_summary_eligibility(errors, self.raw, wrong_summary)
        self.assertTrue(errors)

    def test_portable_lasa_revision_never_reads_private_evidence(self):
        from pathlib import Path
        original_read = Path.read_bytes
        def public_read(path):
            if "evidencia_restringida" in path.parts or "dudas_m3_labs" in path.parts:
                raise AssertionError("La lectura científica debe ser reproducible sin evidencia restringida")
            return original_read(path)
        with patch.object(Path, "read_bytes", public_read):
            rows = extract_lasa_normalized({**m3_source(0), "revision_documental": "LASA_M3_v2"}, ROOT)
        self.assertEqual(len(rows), 9)
        self.assertEqual({r["id_reporte_laboratorio"] for r in rows}, {"043-26 B v2"})
        self.assertEqual({r["incertidumbre"] for r in rows[3:6]}, {.08})
        self.assertEqual({r["mediana_reportada"] for r in rows[6:]}, {1.27})
        self.assertTrue(all(r["bandera_calidad"] == "" for r in rows))
        self.assertEqual({r["incertidumbre_original"] for r in rows[3:6]}, {"0 08"})
        self.assertEqual({r["mediana_original"] for r in rows[6:]}, {1.32})

    def test_public_correction_matches_local_v2(self):
        folder = ROOT / "Academic_documents/evidencia_restringida/m3"
        candidates = list(folder.glob("*v2.pdf"))
        if not candidates:
            self.skipTest("Cotejo privado opcional; la reproducción pública se prueba por separado")
        public = extract_lasa_normalized({**m3_source(0), "revision_documental": "LASA_M3_v2"}, ROOT)
        local = extract_lasa_normalized({**m3_source(0), "absolute_path": candidates[0], "revision_documental": "LASA_M3_v2"}, ROOT)
        for a, b in zip(public, local):
            for field in ("valor", "unidad", "identificador_muestra", "replica_analitica", "incertidumbre", "mediana_reportada", "id_reporte_laboratorio", "bandera_calidad"):
                self.assertEqual(a[field], b[field])

    def test_ingestion_entry_point_applies_revision_and_eligibility_in_memory(self):
        observations = [row for row in build_sampling_ingestion.ingest_all() if row["jornada_muestreo"] == "M3"]
        self.assertEqual(len(observations), 102)
        self.assertEqual({r["id_reporte_laboratorio"] for r in observations if r["laboratorio"] == "LASA"}, {"043-26 B v2"})
        self.assertEqual(sum(r.get("elegibilidad_observacion") == "excluida" for r in observations), 4)
        summaries = summarize_intrajornada(observations)
        row = next(r for r in summaries if r["material"] == "estiércol precompostado" and r["variable"] == "cenizas")
        self.assertEqual(row["numero_datos_validos"], 7)

    def test_duplicate_measurement_is_rejected_even_from_another_file(self):
        with self.assertRaisesRegex(ValueError, "observación duplicado"):
            summarize_intrajornada([*self.raw, {**self.raw[0], "archivo_origen": "otro.xlsx"}])

    def test_mixed_state_consumers_stop_before_writing(self):
        import compute_masa_etapas_escenarios as masses
        import generate_acv_parametros_escenario_etapa as parameters
        import generate_integral_tfg_docx as integral
        import generate_thesis_tables as tables
        import inventory_data_provenance as provenance
        import validate_provisional_m1_m2_outputs as provisional

        for entry in (masses.main, parameters.main, integral.experimental_parameter_table,
                      tables.main, provenance.build_provenance_rows, provisional.main):
            with self.subTest(entry=entry.__module__), self.assertRaisesRegex(RuntimeError, "M3-06"):
                entry()

    def test_final_integration_requires_each_journey_and_compatible_method(self):
        source = _rows(SOURCE)
        key = ("estiércol precompostado", "cenizas")
        target = next(row for row in source if (row["jornada"], row["material"], row["variable"]) == ("M3", *key))
        without_m3 = [row for row in source if row is not target]
        for build in (lambda rows: _build_row(RULES_BY_KEY[key], rows), build_mass_transformation_rows):
            with self.assertRaisesRegex(ValueError, "falta la jornada obligatoria M3"):
                build(without_m3)
            with self.assertRaisesRegex(ValueError, "método o uso incompatible"):
                build([*without_m3, {**target, "metodo": "Dumas"}])
            with self.assertRaisesRegex(ValueError, "Jornada duplicada"):
                build([*source, target])

    def test_n_liquid_rejects_reconstructed_m1(self):
        source = _rows(SOURCE)
        key = ("purines", "N total")
        m2 = next(row for row in source if (row["jornada"], row["material"], row["variable"]) == ("M2", *key))
        with self.assertRaisesRegex(ValueError, "especiación"):
            _build_row(RULES_BY_KEY[key], [*source, {**m2, "jornada": "M1", "metodo": "especiación"}])

    def test_independent_validation_rejects_replicate_weight_and_ratio_of_means(self):
        source, estimates, mass = _rows(SOURCE), _rows(OUTPUT), _rows(MASS_TRANSFORMATION_OUTPUT)
        validate_estimates(source, estimates, mass)
        key = ("estiércol precompostado", "cenizas")
        rows = [r for r in source if (r["material"], r["variable"]) == key]
        wrong_mean = statistics.fmean(
            [float(r["promedio_jornada"]) for r in rows],
            weights=[int(r["numero_replicas_analiticas"]) for r in rows],
        )
        bad_estimates = [{**r, "valor_integrado": str(wrong_mean)} if (r["material"], r["variable"]) == key else r for r in estimates]
        with self.assertRaisesRegex(ValueError, "cenizas"):
            validate_estimates(source, bad_estimates, mass)
        means = [statistics.fmean(float(r[var]) for r in mass[:-1]) for var in (
            "materia_seca_fresco", "cenizas_fresco", "materia_seca_precompostado", "cenizas_precompostado",
        )]
        wrong_factor = (means[0] * means[1]) / (means[2] * means[3])
        bad_mass = [*mass[:-1], {**mass[-1], "mass_ratio_integrado": str(wrong_factor)}]
        with self.assertRaisesRegex(ValueError, "factor integrado"):
            validate_estimates(source, estimates, bad_mass)
