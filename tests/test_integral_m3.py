from pathlib import Path
import sys

import pytest
from docx import Document


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_integral_tfg_docx as integral
import m3_document_validation as manifest


@pytest.fixture(scope="module")
def chapters():
    return {
        chapter: Document(integral.OUT_DIR / filename)
        for chapter, (filename, _) in manifest.CHAPTERS.items()
    }


def test_published_integral_matches_producers_and_canonical_inputs(chapters):
    checks, _ = integral.validate_document(integral.OUT_DOCX, chapters)
    assert all(checks.values())


@pytest.mark.parametrize("label", ["Tabla 25", "Figura 4", "Ecuación (27)"])
def test_coverage_rejects_missing_chapter_objects(label, chapters):
    assets = integral.assets_by_label(Document(integral.OUT_DOCX))
    del assets[label]
    with pytest.raises(RuntimeError, match="no coincide"):
        integral.validate_chapter_assets(assets, chapters)


def test_coverage_rejects_replacing_reduction_with_a_previous_value(chapters):
    assets = integral.assets_by_label(Document(integral.OUT_DOCX))
    table = assets["Tabla 12"][1]
    cell = next(cell for row in table.rows for cell in row.cells if cell.text == "47,5")
    cell.text = "53,9"
    with pytest.raises(RuntimeError, match="Tabla 6 no coincide"):
        integral.validate_chapter_assets(assets, chapters)


def test_validation_rejects_a_false_attribution_to_simapro(tmp_path, chapters):
    doc = Document(integral.OUT_DOCX)
    paragraph = next(p for p in doc.paragraphs if p.text == integral.SIMAPRO_SCOPE)
    paragraph.text = "SimaPro verificó la caracterización EF 3.1 de M3 el 7 de octubre de 2026."
    path = tmp_path / manifest.INTEGRAL_FILENAME
    doc.save(path)
    with pytest.raises(RuntimeError, match="SimaPro identificado como antecedente"):
        integral.validate_document(path, chapters)


def test_chapter_manifest_update_preserves_integral_and_other_chapters(tmp_path, monkeypatch):
    monkeypatch.setattr(manifest, "OUT_DIR", tmp_path)
    files = (
        manifest.INTEGRAL_FILENAME, manifest.INTEGRAL_VALIDATION, "reporte_validacion_documentos.md",
    )
    for filename in files:
        (tmp_path / filename).write_bytes((integral.OUT_DIR / filename).read_bytes())
    before = (tmp_path / manifest.INTEGRAL_VALIDATION).read_bytes()
    report = tmp_path / "reporte_validacion_documentos.md"
    retained = report.read_text(encoding="utf-8").split("## Resultados y discusión")[1]
    manifest.write_document_manifest("Metodología", {"Validación de metodología": True}, "hash")
    assert retained == report.read_text(encoding="utf-8").split("## Resultados y discusión")[1]
    assert before == (tmp_path / manifest.INTEGRAL_VALIDATION).read_bytes()
    index = (tmp_path / "README_DOCUMENTOS_GENERADOS.md").read_text(encoding="utf-8")
    assert manifest.INTEGRAL_FILENAME in index
    assert "INTEGRAL_PROVISIONAL" not in index
