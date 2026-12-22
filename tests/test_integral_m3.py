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


@pytest.mark.parametrize(("original", "replacement", "failure"), [
    ("Calderón Araya y Chaves Solera (2020)", "Calderón Araya y Chaves (2020)", "Cada referencia"),
    ("INEC, 2024", "INEC, 2023", "Cada referencia"),
    ("figura 3 del artículo", "Figura 4 del artículo", "Figura 3 externa"),
    ("La Figura 4 ilustra", "La Figura 3 ilustra", "Figura 3 externa"),
    ("(NRCS, por sus siglas en inglés", "(Servicio de Conservación de Recursos Naturales "
     "de los Estados Unidos (NRCS, por sus siglas en inglés), por sus siglas en inglés",
     "Desarrollo único de NRCS"),
    ("European Commission, 2010", "European Commission", "Sustento de sensibilidad"),
    ("International Organization for Standardization, 2006b", "ISO", "Sustento de sensibilidad"),
    ("medias sin redondear", "medias impresas", "Medias integradas"),
])
def test_integral_rejects_broken_prose_with_intact_references(
    tmp_path, chapters, original, replacement, failure,
):
    doc = Document(integral.OUT_DOCX)
    paragraph = next(p for p in doc.paragraphs
                     if original in p.text and p.style.name == "Normal")
    paragraph.text = paragraph.text.replace(original, replacement)
    path = tmp_path / manifest.INTEGRAL_FILENAME
    doc.save(path)
    with pytest.raises(RuntimeError, match=failure):
        integral.validate_document(path, chapters)


def test_english_acronym_with_year_is_idempotent_across_runs():
    doc = Document()
    paragraph = doc.add_paragraph("El Servicio de Conservación de Recursos Naturales de los Estados Unidos ")
    paragraph.add_run("(NRCS, por sus siglas en inglés; 2013, apartado 651.1101)")
    original = paragraph.text
    for _ in range(2):
        integral.introduce_unexpanded_acronyms(doc)
        assert paragraph.text == original


def test_reference_check_reads_appendix_cells_but_excludes_bibliography():
    doc = Document()
    reference = "Instituto Meteorológico Nacional. (2026). Factores de emisión."
    doc.add_paragraph("9. Referencias")
    doc.add_paragraph(reference)
    doc.add_paragraph("Apéndices")
    cell = doc.add_table(rows=1, cols=1).cell(0, 0)
    cell.text = "IMN (2021)"
    assert integral.uncited_references([reference], "\n".join(integral.acronym_scope(doc))) == [reference]
    cell.text = "IMN (2026)"
    assert not integral.uncited_references([reference], "\n".join(integral.acronym_scope(doc)))


@pytest.mark.parametrize(("key", "valid", "invalid"), [
    ("CalderonChaves2020", "Calderón Araya y Chaves Solera (2020)", "Calderón y Chaves (2020)"),
    ("RojasElizondo2020", "(Rojas-Molina y Elizondo-Salazar, 2020)", "(Rojas y Elizondo, 2020)"),
    ("RojasElizondo2020", "Rojas-Molina y Elizondo-Salazar (2020)", "Rojas-Molina (2020)"),
    ("Callejo2020", "(IMN, 2021; Callejo Ramos, 2020)", "(Callejo, 2020)"),
    ("INEC2023", "(INEC, 2024)", "(INEC, 2023)"),
    ("IMN2021", "IMN (2021)", "IMN (2026)"),
    ("Garro2016", "Garro Alfaro (2017)", "Garro Alfaro (2016)"),
    ("MARM2010", "Ministerio de Medio Ambiente y Medio Rural y Marino (2010)", "MARM (2010)"),
])
def test_registry_requires_matching_authors_and_year(key, valid, invalid):
    entry = next(e for e in integral.read_reference_registry() if e["key"] == key)
    references = [entry["reference"].replace("*", "")]
    assert not integral.uncited_references(references, valid)
    assert integral.uncited_references(references, invalid) == references
    doc = Document()
    doc.add_paragraph("9. Referencias")
    doc.add_paragraph(references[0])
    doc.add_paragraph(valid)
    assert integral.uncited_references(references, "\n".join(integral.acronym_scope(doc))) == references


@pytest.mark.parametrize("index", [28, 31])
def test_institution_and_year_share_one_parenthesis(index):
    doc = Document()
    original = integral.MASTER_PARAGRAPH_OVERRIDES[index]
    paragraph = doc.add_paragraph(original)
    integral.introduce_unexpanded_acronyms(doc)
    assert paragraph.text == original
    assert integral.first_mentions_are_valid([original])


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
