import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from generate_conclusions_docx import (  # noqa: E402
    OUT_DOCX as CONCLUSIONS,
    validate_m3_document as validate_conclusions,
)
from generate_results_docx import (  # noqa: E402
    OUT_DOCX as RESULTS,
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
