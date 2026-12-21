import sys
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from generate_conclusions_docx import (  # noqa: E402
    OUT_DOCX as CONCLUSIONS,
    validate_m3_document as validate_conclusions,
)
from generate_results_docx import (  # noqa: E402
    OUT_DOCX as RESULTS,
    validate_climate_attribution,
    validate_liquid_loads,
    validate_m3_document as validate_results,
)
from m3_document_validation import CHAPTERS  # noqa: E402


def test_current_m3_chapters_match_productive_inputs():
    for path, validate in ((RESULTS, validate_results), (CONCLUSIONS, validate_conclusions)):
        checks = validate(path)
        assert all(checks.values()), [name for name, passed in checks.items() if not passed]


def test_shared_manifest_includes_all_current_chapters():
    directory = RESULTS.parent
    manifest = (directory / "README_DOCUMENTOS_GENERADOS.md").read_text(encoding="utf-8")
    report = (directory / "reporte_validacion_documentos.md").read_text(encoding="utf-8")
    for title, (filename, _) in CHAPTERS.items():
        assert f"[{title}]({filename}) | Corrida definitiva M3." in manifest
        assert report.count(f"## {title}\n") == 1


def test_climate_attribution_rejects_a_changed_n2o_subtotal():
    paragraphs = [paragraph.text for paragraph in Document(RESULTS).paragraphs]
    assert validate_climate_attribution(paragraphs)
    index = next(i for i, paragraph in enumerate(paragraphs) if paragraph.startswith("El N₂O directo e indirecto"))
    paragraphs[index] = paragraphs[index].replace("625", "626", 1)
    assert not validate_climate_attribution(paragraphs)


def test_liquid_load_check_rejects_calculation_from_printed_concentration():
    document = Document(RESULTS)
    labels = [p.text for p in document.paragraphs if p.style.name == "Rótulo académico" and p.text.startswith("Tabla ")]
    tables = dict(zip(labels, document.tables, strict=True))
    paragraphs = [paragraph.text for paragraph in document.paragraphs]
    assert validate_liquid_loads(tables, paragraphs)
    row = next(row for row in tables["Tabla C1"].rows[1:]
               if row.cells[0].text == "M2" and row.cells[1].text.startswith("B2:"))
    assert row.cells[2].text == "0,01"
    row.cells[5].text = "18,0"  # Fracción si se usa el 0,01 % impreso para calcular la carga.
    assert not validate_liquid_loads(tables, paragraphs)
