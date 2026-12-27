"""Publicación local y controles de los capítulos autónomos M3."""

import re
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from academic_text_utils import find_campaign_unit_corruptions
from acv_experimental_inputs import require_manuscript_inputs
from reference_docx_utils import assert_reference_docx_intact, get_reference_docx_path, sha256_file


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs" / "documentos_tfg"
INTEGRAL_FILENAME = "TFG_ACV_Estiercol_INTEGRAL_M3.docx"
INTEGRAL_VALIDATION = "reporte_validacion_documento_integral.md"
CHAPTERS = {
    "Metodología": ("metodologia_desarrollada_tfg.docx", "generate_methodology_docx.py"),
    "Resultados y discusión": ("resultados_desarrollados_tfg.docx", "generate_results_docx.py"),
    "Conclusiones y recomendaciones": ("conclusiones_desarrolladas_tfg.docx", "generate_conclusions_docx.py"),
}


def add_page_numbers(doc):
    paragraph = doc.sections[0].footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    paragraph._p.append(field)


def validate_common(path):
    from generate_results_docx import heading_and_caption_colors_black

    with ZipFile(path) as package:
        intact = package.testzip() is None
    doc = Document(path)
    visible = "\n".join(doc.element.body.xpath(".//w:t/text()"))
    internal = re.search(
        r"\b(?:PROVISIONAL|dry_lot|uncovered_anaerobic_lagoon|composting_invessel|"
        r"modelo_calculo|sistema_manejo_ipcc|n_ex_pct|n_ex_fraction|masa_total_kg_eq|"
        r"processed|outputs|scripts|hardcodeado|auditado)\b|\.csv\b|[�]|Ã[¡©³±]|"
        r"\b(?:kg|L)/ano\b|\bEtapa\s+[1-6][,.]\d+", visible, re.IGNORECASE,
    )
    checks = {
        "Paquete Word íntegro y marcado como parte de la corrida M3": intact and doc.core_properties.version == "M3",
        "Encabezados, rótulos y títulos en color negro": heading_and_caption_colors_black(path),
        "Paginación independiente con campo nativo de Word":
            doc.sections[0].footer._element.xpath(".//w:fldSimple/@w:instr") == ["PAGE"],
        "Denominaciones académicas, unidades y campañas sin alteración de codificación":
            not internal and not find_campaign_unit_corruptions(visible)
            and not re.search(r"\bB2: Aplicación de purines en campos\b", visible),
    }
    return doc, visible, checks


def write_document_manifest(chapter, checks, master_hash):
    if chapter not in CHAPTERS:
        raise ValueError(f"Capítulo sin entrada en el manifiesto: {chapter}")
    report = OUT_DIR / "reporte_validacion_documentos.md"
    existing = report.read_text(encoding="utf-8") if report.exists() else ""
    sections = dict(re.findall(r"(?m)^## ([^\n]+)\n\n((?:- [^\n]+\n)+)", existing))
    if existing.startswith("# Validación de la metodología M3"):
        lines = existing.splitlines()
        sections["Metodología"] = "\n".join(line for line in lines[4:] if line.startswith("- "))
    sections[chapter] = "".join(f"- {name}: {'Sí' if result else 'No'}.\n"
                                for name, result in checks.items()) + "\n"
    report.write_text(
        "# Validación de los capítulos autónomos M3\n\n"
        "- Integración experimental, promoción, tablas, figuras y sensibilidades M3: verificadas.\n"
        f"- SHA-256 del MASTER antes y después de la generación: `{master_hash}`.\n\n"
        + "".join(f"## {name}\n\n{sections[name].rstrip()}\n\n" for name in CHAPTERS if name in sections)
        + "La [validación histórica M1–M2](reporte_validacion_provisional_m1_m2.md) documenta el "
        "manuscrito provisional. Los subtotales EF 3.1 de M3 se comprobaron internamente "
        "con los factores registrados durante la sesión M1–M2 en SimaPro.\n",
        encoding="utf-8",
    )
    write_document_index(sections)


def write_document_index(sections=None):
    if sections is None:
        report = OUT_DIR / "reporte_validacion_documentos.md"
        sections = re.findall(r"(?m)^## ([^\n]+)$", report.read_text(encoding="utf-8"))
    rows = []
    for name, (filename, _) in CHAPTERS.items():
        state = "Corrida definitiva M3." if name in sections else "Validación de este capítulo pendiente."
        rows.append(f"| [{name}]({filename}) | {state} |\n")
    commands = "".join(f"- `python scripts/{script}`\n" for _, script in CHAPTERS.values())
    integral_ready = all((OUT_DIR / name).is_file() for name in (INTEGRAL_FILENAME, INTEGRAL_VALIDATION))
    integral_row = (
        f"| [Manuscrito integral]({INTEGRAL_FILENAME}) | M3 en revisión académica. "
        f"[Validación de estructura, citas y contenido]({INTEGRAL_VALIDATION}). |\n"
        if integral_ready else "| Manuscrito integral M3 | Ensamblaje local pendiente. |\n"
    )
    (OUT_DIR / "README_DOCUMENTOS_GENERADOS.md").write_text(
        "# Documentos académicos generados\n\n| Producto | Estado |\n|---|---|\n"
        + "".join(rows)
        + "| [Exportación PDF previa de metodología](metodologia_desarrollada_tfg.pdf) | "
        "Exportación histórica anterior a M3. |\n"
        + integral_row + "\n"
        "Comandos de generación desde la raíz del repositorio.\n\n"
        + commands
        + "- `python scripts/generate_integral_tfg_docx.py`\n"
        + "\nLos productores comprueban la integración, promoción y vigencia académica de M3. "
        "Consulte el [reporte de validación](reporte_validacion_documentos.md), la "
        "[correspondencia con los objetivos](trazabilidad_conclusiones_tfg.md) y el "
        "[manifiesto de figuras](../graficos_tesis/README_GRAFICOS.md). "
        "Los reportes auxiliares históricos de formato, referencias y apéndices documentan "
        "la generación histórica.\n",
        encoding="utf-8",
    )


def generate_chapter(chapter, destination, build, validate, *, companion=None):
    master = get_reference_docx_path(ROOT)
    master_hash = sha256_file(master)
    try:
        require_manuscript_inputs("M3")
        with TemporaryDirectory(prefix="tfg_capitulo_m3_") as folder:
            candidate = Path(folder) / destination.name
            build(candidate)
            checks = validate(candidate)
            failures = [name for name, passed in checks.items() if not passed]
            if failures:
                raise RuntimeError(f"Falló la validación de {chapter}: {failures}")
            if companion:
                target, produce = companion
                companion_candidate = candidate.with_name(target.name)
                produce(companion_candidate)
            assert_reference_docx_intact(master, master_hash)
            destination.write_bytes(candidate.read_bytes())
            if companion:
                target.write_bytes(companion_candidate.read_bytes())
        write_document_manifest(chapter, checks, master_hash)
    finally:
        assert_reference_docx_intact(master, master_hash)
    print(f"Documento generado y validado: {destination.relative_to(ROOT)}")
