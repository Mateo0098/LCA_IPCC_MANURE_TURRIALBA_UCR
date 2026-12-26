from pathlib import Path
import re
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
    ("09:00 y las 11:00", "09:00 y las 14:00", "Muestreo de gases en Uganda"),
    ("infirieron el caudal", "midieron el caudal", "Muestreo de gases en Uganda"),
    ("Finca Santa Lucía de la Universidad Nacional", "Finca Santa Lucía de la UCR", "Justificación"),
    ("Barrantes Calderón (2019)", "Barrantes (2019)", "Justificación"),
    ("Salazar Sperberg, 2012", "Salazar, 2012", "Cada referencia"),
    ("Fernández Mora (2014)", "Fernández (2014)", "Cada referencia"),
    ("MAG, 2018", "MAG, 2017", "Cada referencia"),
    ("Calderón Araya y Chaves Solera (2020)", "Calderón Araya y Chaves (2020)", "Cada referencia"),
    ("INEC, 2024", "INEC, 2023", "Cada referencia"),
    ("figura 3 del artículo", "Figura 4 del artículo", "Figura 3 externa"),
    ("La Figura 4 ilustra", "La Figura 3 ilustra", "Figura 3 externa"),
    ("(NRCS, por sus siglas en inglés", "(Servicio de Conservación de Recursos Naturales "
     "de los Estados Unidos (NRCS, por sus siglas en inglés), por sus siglas en inglés",
     "Desarrollo único de NRCS"),
    ("European Commission, 2010, apartado 9.3.3, p. 295", "European Commission", "Sustento de sensibilidad"),
    ("ISO 14044:2006 (International Organization for Standardization, 2006b)", "ISO", "Sustento de sensibilidad"),
    ("Scientific Applications International Corporation, 2006", "Curran, 2006", "Autoría del informe"),
    ("International Organization for Standardization, 2006a",
     "International Organization for Standardization, 2006b", "Sustento de sensibilidad"),
    ("implementar el compostaje", "implementar el lombricompostaje", "Tratamientos y diferencias"),
    ("lombricompostaje menos DA", "DA menos lombricompostaje", "Tratamientos y diferencias"),
    ("+28,6 kg CO₂-eq/t", "−28,6 kg CO₂-eq/t", "Tratamientos y diferencias"),
    ("1 kg de lombricompost", "1 kg de residuo", "Unidades de producto"),
    ("una tonelada de acondicionador", "una tonelada de residuo", "Unidades de producto"),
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


@pytest.mark.parametrize("index", [28, 30, 31])
def test_institution_and_year_share_one_parenthesis(index):
    doc = Document()
    original = integral.MASTER_PARAGRAPH_OVERRIDES[index]
    paragraph = doc.add_paragraph(original)
    integral.introduce_unexpanded_acronyms(doc)
    assert paragraph.text == original
    assert integral.first_mentions_are_valid([original])


def test_justification_preserves_scopes_and_national_estimates():
    doc = Document(integral.OUT_DOCX)
    paragraphs = [p.text for p in doc.paragraphs]
    text = integral.section_text(paragraphs, "1.1")
    for phrase in (
        "INEC, 2024) estimó que en 2023", "1\u00a0510\u00a0563 cabezas", "40,2 % del hato",
        "Cámara Nacional de Productores de Leche, difundida por Garza (2021)",
        "26\u00a0000", "Pacífico Central", "Monteverde", "Salazar Sperberg, 2012",
        "206,6 de los 2\u00a0962,8 Gg", "7,0 % de las emisiones de GEI del sector",
        "0,214 de los 1,841 Gg de CH₄", "11,6 % del metano de esa categoría",
        "Hou et al. (2015)", "en bandas que con la aplicación superficial",
        "únicamente fertilizante nitrogenado sintético (Zhou et al., 2017)",
        "Baek et al. (2020) señalan estos riesgos", "codigestión anaerobia",
        "la alimentación representaba el 52 %", "Finca Santa Lucía de la Universidad Nacional",
        "Centro Agronómico Tropical de Investigación y Enseñanza redujo en un 50 %",
        "factura de fertilizantes químicos en las áreas con fertirriego",
        "Sede del Atlántico de la Universidad de Costa Rica (UCR)",
    ):
        assert phrase in text
    for obsolete in ("20 vacas", "500 kg", "vertederos", "sin tratamiento previo", "(MAG), 2018"):
        assert obsolete not in text
    assert "2,5 a 4 L/m² de superficie lavada por ordeño" in integral.section_text(paragraphs, "2.1")
    assert "686,5 L/día" in integral.section_text(paragraphs, "4.8")


def test_vermicomposting_sources_and_measurement_scope():
    doc = Document(integral.OUT_DOCX)
    paragraphs = [p.text for p in doc.paragraphs]
    visible = "\n".join(integral.acronym_scope(doc))
    entries = integral.read_reference_registry()
    active = integral.visible_reference_entries(entries)
    assert {e["key"] for e in entries} - {e["key"] for e in active} == integral.INTERNAL_CANDIDATE_REFERENCE_KEYS
    assert "Komakech2014" in integral.INTERNAL_CANDIDATE_REFERENCE_KEYS
    assert "Characterization of municipal waste in Kampala" not in "\n".join(paragraphs)
    assert "Komakech et al., 2014" not in visible
    products = integral.section_text(paragraphs, "2.2.1")
    assert "alimentación animal (Komakech et al., 2016)" in products
    assert "acuicultura (Jjagwe et al., 2019)" in products
    study = integral.section_text(paragraphs, "2.6")
    assert "midieron una sola vez" not in study
    assert "09:00 y las 11:00, antes de la alimentación del mediodía" in study
    assert "14:00 y las 17:00, después" in study
    assert "concentraciones medidas y del caudal estimado" in study
    assert "cuatro muestreos de un solo día" in study and "semanas 4, 8 y 12" in study
    assert "12,8 g NH₃/Mg húmedo de entrada (Komakech et al., 2016)" in visible
    assert "39,43 mg N₂O/kg" in study


def test_lca_sources_and_comparisons_in_published_word():
    doc = Document(integral.OUT_DOCX)
    texts = [p.text for p in doc.paragraphs]
    framework = integral.section_text(texts, "2.3")
    assert framework.count("Scientific Applications International Corporation, 2006") == 2
    assert "Curran, 2013" in framework and "Curran, 2006" not in framework
    assert "Macktoobian" not in framework and "Monte Carlo" not in framework
    assert "ISO 14040 (International Organization for Standardization, 2006a)" in framework
    assert "International Organization for Standardization, 2006b" in framework
    assert "International Organization for Standardization, 2006b" in integral.section_text(texts, "4.21")
    study = integral.section_text(texts, "2.6")
    assert "una tonelada de residuo biodegradable libre de impurezas" in study
    assert "lombricompostaje menos DA" in study
    for amount in ("+104,0 kWh/t", "+28,6 kg CO₂-eq/t", "+126,4 g PO₄³⁻-eq/t"):
        assert amount in study
    assert "implementar el compostaje y su menor impacto climático" in study
    assert "1 kg de lombricompost" in study and "el cálculo omitió los transportes" in study
    assert "una tonelada de acondicionador de suelo producido y envasado" in study
    assert "397 kg CO₂-eq menor que el de la alternativa con turba" in study
    assert "165 kg CO₂-eq menor que el de la alternativa que destinó el biogás a producir biometano" in study
    assert "1 kg de estiércol fresco manejado" in framework
    assert [run.italic for p in doc.paragraphs for run in p.runs if run.text == "Eudrilus eugeniae"] == [True]


def test_lca_registry_and_citations_in_published_word():
    doc = Document(integral.OUT_DOCX)
    entries = integral.read_reference_registry()
    active = integral.visible_reference_entries(entries)
    assert (len(entries), len(active)) == (47, 43)
    assert {e["key"] for e in entries if e not in active} == {
        "Anton2004", "Cordero2013", "Ecobilan1999", "Komakech2014",
    }
    refs = [p.text for p in doc.paragraphs if p.style.name == "Referencia bibliográfica"]
    assert refs == [e["reference"].replace("*", "") for e in sorted(active, key=integral.reference_sort_key)]
    assert [r.split(",")[0].split(". (")[0] for r in refs if r.startswith("S")] == [
        "Salazar Sperberg", "Sánchez-Romero", "Scientific Applications International Corporation",
    ]
    assert any(r.startswith("Scientific Applications International Corporation. (2006).") for r in refs)
    assert any(r.startswith("Asman, W. A. H.,") for r in refs)
    assert any("2006a). ISO 14040" in r for r in refs)
    assert any("2006b). ISO 14044" in r for r in refs)
    visible = "\n".join(integral.acronym_scope(doc))
    assert not integral.uncited_references(refs, visible)

    # Comprueba también cada aparición, aunque el mismo autor esté bien citado en otra sección.
    texts = [p.text for p in doc.paragraphs]
    for section in ("2.3", "2.4.2", "2.6", "4.21"):
        content = integral.section_text(texts, section)
        citations = re.findall(r"[^\n]*?(?:, | \()(?:19|20)\d{2}[ab]?\b", content)
        assert citations
        for citation in citations:
            matches = [ref for ref in refs if not integral.uncited_references([ref], citation)]
            assert len(matches) == 1, citation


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
