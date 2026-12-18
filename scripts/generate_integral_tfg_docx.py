from __future__ import annotations

import re
import sys
import zipfile
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
# Mantiene estables los identificadores internos de recorte del SVG sin
# modificar su geometría ni su apariencia.
SVG_HASHSALT = "lca-ipcc-manure-turrialba-ucr"
matplotlib.rcParams["svg.hashsalt"] = SVG_HASHSALT
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import generate_conclusions_docx as conclusions_source  # noqa: E402
import generate_acv_sensitivity as acv_sensitivity_source  # noqa: E402
import generate_integral_photographic_figures as photographic_source  # noqa: E402
import generate_methodology_docx as methodology_source  # noqa: E402
import generate_results_docx as results_source  # noqa: E402
from academic_text_utils import (  # noqa: E402
    clean_academic_label,
    find_campaign_unit_corruptions,
)
from academic_acronyms import (  # noqa: E402
    ACRONYMS,
    IGNORED_ACRONYM_CANDIDATES,
    acronym_by_code,
    acronym_is_used,
    unregistered_acronym_candidates,
    used_acronyms,
)
from academic_word_math import add_symbol_definitions, add_word_equation  # noqa: E402
from master_word_format import (  # noqa: E402
    add_master_caption,
    apply_master_format,
    finalize_document_format,
    format_table_like_master,
)
from reference_docx_utils import (  # noqa: E402
    REGISTERED_REFERENCE_SHA256,
    assert_reference_docx_intact,
    get_reference_docx_path,
    sha256_file,
)
from quantitative_comparison import format_spanish_number, rounded_direction  # noqa: E402
from acv_experimental_inputs import require_acv_promotion_ready, require_manuscript_inputs
from sampling_integration_rules import INTEGRATION_FILENAME
from scientific_numeric_presentation import (  # noqa: E402
    NumberFormat,
    estimate_with_uncertainty,
    fixed,
    format_number,
    significant,
)


PROVISIONAL_LABEL = "PROVISIONAL M1–M2"
COVER_VERSION_DATE = "octubre de 2026"
MASTER = ROOT / "MASTER_escrito" / "TFG_ACV_Estiercol_MASTER.docx"
REFERENCES = ROOT / "docs" / "REFERENCIAS_TFG.md"
SENSITIVITY = ROOT / "outputs" / "auditoria_n_reactivo" / "sensibilidad_n2_a2.csv"
ACV_SENSITIVITY_DIR = ROOT / "outputs" / "sensibilidad_acv"
ACV_SENSITIVITY_COMPARISON = ACV_SENSITIVITY_DIR / "sensibilidad_comparacion_escenarios.csv"
ACV_SENSITIVITY_THRESHOLD = ACV_SENSITIVITY_DIR / "sensibilidad_umbral_mcf.csv"
ACV_SENSITIVITY_FIGURE = ACV_SENSITIVITY_DIR / "figura_sensibilidad_climatica.png"
NITROGEN_AUDIT_LEDGER = (
    ROOT / "outputs" / "auditoria_n_reactivo" / "ledger_secuencial_n_tan.csv"
)
NITROGEN_CONCENTRATION_COMPARISON = (
    ROOT
    / "outputs"
    / "auditoria_n_reactivo"
    / "comparacion_concentracion_diluida.csv"
)
SIMAPRO_DIR = ROOT / "outputs" / "qa_qc_simapro_ef31"
SIMAPRO_UNIT_REGISTRY = SIMAPRO_DIR / "registro_presencial_simapro_2026-10-07.csv"
SIMAPRO_PYTHON_SUMMARY = SIMAPRO_DIR / "resumen_python_provisional_m1_m2_ef31.csv"
SIMAPRO_AGGREGATE_REGISTRY = (
    SIMAPRO_DIR / "registro_comparacion_agregada_simapro_2026-10-07.csv"
)
OUT_DIR = ROOT / "outputs" / "documentos_tfg"
OUT_DOCX = OUT_DIR / "TFG_ACV_Estiercol_INTEGRAL_PROVISIONAL_M1_M2.docx"
OUT_VALIDATION = OUT_DIR / "reporte_validacion_documento_integral.md"
FIG_DIR = ROOT / "outputs" / "graficos_tesis"
INTEGRAL_FIG_DIR = OUT_DIR / "recursos_integral"
SYSTEM_BOUNDARY_PNG = INTEGRAL_FIG_DIR / "fronteras_sistema_integral.png"
SYSTEM_BOUNDARY_SVG = INTEGRAL_FIG_DIR / "fronteras_sistema_integral.svg"

OBJECTIVE_GENERAL = (
    "Desarrollar un Análisis de Ciclo de Vida del manejo del estiércol del ganado "
    "de una lechería especializada, para estimación del impacto ambiental."
)
OBJECTIVE_SPECIFIC_1 = (
    "Realizar el inventario para el Análisis de Ciclo de Vida del estiércol bovino "
    "manejado mediante lombricompostaje y el aplicado como purines directamente en "
    "los campos de pastoreo."
)
OBJECTIVE_SPECIFIC_2 = (
    "Evaluar el impacto ambiental del estiércol bovino manejado mediante "
    "lombricompostaje y el aplicado como purines directamente en los campos de pastoreo."
)

EXPECTED_HEADINGS = [
    "1. Introducción",
    "2. Marco teórico y antecedentes",
    "3. Objetivos",
    "4. Metodología",
    "5. Resultados provisionales M1–M2",
    "6. Discusión provisional",
    "7. Conclusiones provisionales",
    "8. Recomendaciones",
    "9. Referencias",
    "Apéndice A. Correspondencia entre objetivos, resultados y conclusiones provisionales",
    "Apéndice B. Matriz detallada de procedencia de los datos del inventario",
    "Apéndice C. Matriz detallada de trazabilidad metodológica por etapa A1–B2",
    "Apéndice D. Trazabilidad experimental de las campañas M1–M2",
    "Apéndice E. Balances intermedios y emisiones desagregadas",
    "Apéndice F. Trazabilidad de la verificación independiente Python–SimaPro",
]

TOC_STYLE_NAME = "Título de contenido"
TOC_INSTRUCTION = ' TOC \\o "1-3" \\h \\z \\u '

REQUIRED_REFERENCE_KEYS = {
    "Arfelli2023",
    "Asman1998",
    "Baek2020",
    "Barrantes2019",
    "CalderonChaves2020",
    "Callejo2020",
    "ConejoMoralesWingChing2020",
    "Curran2006",
    "Curran2013",
    "EMEPEEA2023",
    "AndreasiBassi2023",
    "Fernandez2014",
    "Garro2016",
    "Garza2021",
    "Hou2015",
    "IMN2021",
    "IMN2026",
    "INEC2023",
    "IPCC2019",
    "ISO140402006",
    "ISO140442006",
    "ILCD2010",
    "Jjagwe2019",
    "Komakech2014",
    "Komakech2015",
    "Komakech2016",
    "Kupper2020",
    "Leitner2020",
    "Lim2016",
    "Macktoobian2024",
    "MAG2018",
    "MARM2010",
    "Moller2004",
    "Monteny1998",
    "NRCS2009",
    "RojasElizondo2020",
    "Salazar2012",
    "SanchezBrenes2026",
    "VargasSarmiento2023",
    "VanderZaag2013",
    "VanderZaag2018",
    "Zhou2017",
}

INTERNAL_CANDIDATE_REFERENCE_KEYS = {
    "Anton2004",
    "Cordero2013",
    "Ecobilan1999",
}


# El MASTER es una referencia protegida y no se corrige directamente. Estos
# reemplazos se limitan a párrafos heredados concretos cuya redacción fue
# revisada durante la Unidad 6; conservan cifras, citas y significado.
MASTER_PARAGRAPH_OVERRIDES = {
    29: (
        "La situación actual y futura de la ganadería depende de la presión ejercida por las fuerzas "
        "del mercado, influidas por factores como el cambio climático y el incremento de la demanda "
        "de alimentos. Estos factores están promoviendo el uso de tecnologías limpias, que incluyen "
        "la implementación de nuevos recursos forrajeros, la reducción de gases de efecto invernadero "
        "y el manejo de residuos (Ministerio de Agricultura y Ganadería [MAG], 2018). Uno de los "
        "principales inconvenientes de esta actividad son los residuos generados, ya que se calcula "
        "que un rebaño de 20 vacas puede producir más de 500 kg de estiércol al día (Salazar, 2012)."
    ),
    32: (
        "No obstante, el uso de purines o del estiércol bovino sin tratamiento previo influye en la "
        "calidad del aire al aumentar las emisiones de amoníaco y óxido nitroso (Hou et al., 2015; "
        "Zhou et al., 2017). Por su parte, el lombricompostaje, así como otros procesos de compostaje, "
        "genera óxido nitroso, amoníaco y metano (IMN, 2021; Komakech et al., 2016). Por lo tanto, "
        "estas prácticas contribuyen a las emisiones globales de gases de efecto invernadero (GEI). "
        "Según el Instituto Meteorológico Nacional (IMN, 2021), las emisiones del sector agricultura "
        "en 2017 fueron de 2962,8 Gg de CO₂ eq, de las cuales el 7 % correspondió a la categoría "
        "denominada gestión del estiércol. En ese mismo año, la emisión de metano de esta categoría "
        "fue de 1,841 Gg de CH₄, de la cual el 11,6 % fue generado por el ganado de leche."
    ),
    33: (
        "Por otra parte, la gestión inadecuada de estos residuos puede generar problemas ambientales, "
        "como la contaminación del suelo y de las aguas subterráneas. Además, puede causar "
        "eutrofización en cuerpos de agua debido al alto contenido de materia orgánica y nutrientes, "
        "como nitrógeno y fósforo, que se desplazan por escorrentía e infiltración (Baek et al., 2020)."
    ),
    35: (
        "Es fundamental investigar el impacto ambiental de los métodos de tratamiento de los residuos "
        "generados en esta actividad para tomar decisiones informadas, basadas en datos concretos, que "
        "ayuden a reducir los efectos negativos sobre el medio ambiente y la salud humana. Asimismo, "
        "es crucial fomentar alternativas para una gestión adecuada de los residuos y contribuir al "
        "cumplimiento de la Agenda 2030 y sus objetivos de desarrollo sostenible, entre ellos el 3, "
        "salud y bienestar; el 6, agua limpia y saneamiento; el 12, producción y consumo responsables; "
        "y el 13, acción por el clima."
    ),
    36: (
        "Además de reducir el impacto ambiental, la producción sostenible en lecherías busca disminuir "
        "los costos de producción y aprovechar los recursos de manera eficiente, considerando que el "
        "52 % de los costos de la producción lechera corresponde a la alimentación del ganado. A medida "
        "que se adopte una gestión adecuada de los recursos forrajeros disponibles y se utilicen "
        "alimentos producidos localmente, aumentarán las oportunidades de reducir los costos de "
        "producción de leche (Barrantes, 2019). Las iniciativas que consideran los ejes económico, "
        "social y ambiental han mostrado resultados favorables en otras lecherías de la comunidad y "
        "permiten a los productores contribuir a la conservación de los ecosistemas y los recursos "
        "hídricos mediante el manejo integral de la cosecha, el suelo y los desechos. Se ha reportado "
        "una reducción del 50 % en la factura de fertilizantes como resultado del aprovechamiento de "
        "los residuos de la actividad productiva como fertilizantes orgánicos en las fincas "
        "(Fernández, 2014)."
    ),
    39: (
        "El procesamiento del estiércol practicado en la lechería de la Sede del Atlántico consiste en "
        "recolectar los residuos sólidos y líquidos para implementar estrategias orientadas a reducir "
        "el impacto ambiental. La mayor parte del estiércol generado durante las labores de ordeño se "
        "destina al lombricompostaje, como se describe en Vargas Sarmiento (2023). Una parte menor, "
        "generalmente estiércol líquido conocido como aguas verdes, se recolecta y acumula durante dos "
        "o tres días en un tanque para luego aplicarla en el campo como enmienda agrícola."
    ),
    40: (
        "Sin embargo, no se dispone de datos sobre los GEI o los lixiviados emitidos por el "
        "procesamiento del estiércol bovino mediante lombricompostaje en la lechería de la Sede del "
        "Atlántico, ni por su almacenamiento y aplicación directa en los campos de pastoreo. Por ello, "
        "la lechería de la Sede del Atlántico, como finca modelo, debe generar información que permita "
        "conocer el impacto ambiental derivado del manejo de residuos mediante estas dos prácticas."
    ),
    50: (
        "De acuerdo con el Ministerio de Medio Ambiente y Medio Rural y Marino de España (2010), las "
        "características de las excretas de los animales varían ampliamente según diversos factores. "
        "Entre ellos destacan las condiciones del alojamiento, como la superficie disponible por "
        "animal y el ancho y diseño de los pasillos; el tipo de animal, por ejemplo, vaca lechera, "
        "novilla o ganado de engorde; y la composición de la dieta, con predominio de ensilado de maíz, "
        "hierba o heno. Otros factores son la cantidad y calidad del material absorbente utilizado en "
        "las camas, la frecuencia y el método de encamado, la regularidad de la limpieza y la "
        "disponibilidad de mano de obra. Estos aspectos influyen directamente en la consistencia y "
        "fluidez de las excretas y, por tanto, en el sistema de recolección, transporte y almacenamiento "
        "de los residuos."
    ),
    52: (
        "De acuerdo con el Servicio de Conservación de Recursos Naturales de los Estados Unidos "
        "(NRCS, 2009), el Departamento de Agricultura de los Estados Unidos (USDA) clasifica las "
        "excretas bovinas según el porcentaje de materia seca (MS). Se reconocen tres categorías: "
        "sólidas (más del 20 % de MS), semisólidas (10–22 % de MS) y líquidas o semilíquidas (0–15 % "
        "de MS). Los residuos sólidos pueden almacenarse en pilas y manipularse con un cargador frontal "
        "de tractor. Los residuos líquidos requieren bombas de succión o la adición de material "
        "absorbente para facilitar su manejo. Por su parte, los residuos semisólidos presentan "
        "variabilidad según el tipo de sólidos y su rango de MS (10–20 %), por lo que el porcentaje de "
        "MS no determina de manera uniforme sus propiedades de manejo."
    ),
    58: (
        "El lombricompostaje, que consiste en la biodegradación de residuos orgánicos mediante "
        "lombrices y microorganismos, se ha identificado como una tecnología efectiva y relativamente "
        "económica para el manejo del estiércol bovino. Esta técnica también se considera un proceso "
        "bioecológicamente sostenible, ya que produce recursos biológicos renovables con valor "
        "agregado. De este modo se generan tanto lombricompost, un producto rico en nutrientes para "
        "las plantas, como biomasa de lombrices, que puede emplearse como alimento para animales, aves "
        "o en acuicultura (Komakech et al., 2014)."
    ),
    61: (
        "En las fincas dedicadas a la ganadería lechera en Costa Rica se ha utilizado durante varios "
        "años la práctica de aplicar purines a los campos de pastoreo. Estos pueden incluir estiércol, "
        "aguas de lavado, agua de lluvia, restos de alimento balanceado y desechos de cama, entre otros "
        "(IMN, 2021). Rojas y Elizondo (2020) describieron esta práctica como una alternativa ecológica "
        "a la aplicación de fertilizantes químicos para aportar nutrientes a los forrajes destinados "
        "a la alimentación animal. Los purines pueden aplicarse manualmente con palas y cubetas "
        "o mediante una bomba de aspersión; la elección depende de las condiciones específicas de "
        "manejo del estiércol en cada finca (Callejo, 2020)."
    ),
    64: (
        "El ACV es una herramienta que evalúa de forma integral los impactos ambientales asociados "
        "con un producto, proceso o actividad humana, desde la obtención de materias primas, su "
        "producción y uso hasta el manejo de los residuos. Aunque enfrenta limitaciones, como "
        "dificultades de interpretación pese al marco general establecido por la Organización "
        "Internacional de Normalización (ISO), su capacidad para ofrecer una visión global lo hace útil "
        "para la gestión ambiental (Curran, 2013)."
    ),
    65: (
        "Una de las perspectivas utilizadas en el ACV es la de «cuna a tumba», que evalúa los sistemas "
        "desde la extracción de materias primas hasta la creación del producto y el retorno final de "
        "los materiales al entorno. Este análisis considera interdependiente cada etapa de la vida de "
        "un producto, de modo que una operación afecta a la siguiente. El ACV permite estimar impactos "
        "ambientales acumulativos y abarca etapas que suelen omitirse en análisis tradicionales, como "
        "la extracción de materias primas, el transporte y la eliminación del producto. Al considerar "
        "el ciclo de vida completo, ofrece una visión detallada de los aspectos ambientales y una "
        "comprensión más precisa de las compensaciones asociadas con la selección de productos y "
        "procesos (Curran, 2006)."
    ),
    66: (
        "La metodología de ACV para sistemas de gestión de residuos, conforme a la norma ISO 14040 "
        "(International Organization for Standardization, 2006), comprende cuatro fases "
        "interrelacionadas. La primera es la definición clara del objetivo y el alcance del estudio, "
        "que incluye la selección de una unidad funcional, entendida como una descripción cuantificada "
        "del desempeño del sistema de producto. En esta fase se identifican los escenarios que se "
        "compararán y las categorías de impacto ambiental que se evaluarán (Macktoobian, 2024)."
    ),
    67: (
        "En la segunda fase se elabora un inventario de entradas y salidas de energía y materiales, así "
        "como de emisiones al ambiente, mediante el análisis del Inventario del Ciclo de Vida (ICV). "
        "Esto abarca actividades como la extracción de materias primas, el transporte, el procesamiento "
        "y la disposición de residuos, junto con los insumos de energía y materiales involucrados. El "
        "análisis de ICV depende de factores como el tipo y la cantidad de recursos naturales utilizados, "
        "los materiales empleados en la fabricación, los modos de transporte, el uso del producto a lo "
        "largo de su vida útil y su método final de eliminación. La influencia de estos elementos puede "
        "variar según la región: un área puede carecer de recursos para fabricar un producto específico, "
        "mientras otra puede emplear tecnologías distintas o depender en mayor medida de fuentes "
        "renovables o de combustibles fósiles. Estas diferencias regionales pueden influir en los "
        "supuestos y restricciones necesarios del estudio de ACV (Curran, 2006)."
    ),
    68: (
        "La tercera fase es la Evaluación del Impacto del Ciclo de Vida (EICV), en la cual se estiman "
        "los impactos ambientales potenciales asociados con las entradas y emisiones identificadas. "
        "Esta fase analiza la relevancia de factores como las emisiones de gases de efecto invernadero, "
        "el consumo de energía, el uso de agua y la generación de residuos (Macktoobian, 2024)."
    ),
    69: (
        "De acuerdo con Macktoobian (2024), los indicadores se obtienen mediante una serie de pasos "
        "sugeridos por las normas ISO, algunos obligatorios y otros opcionales. Los pasos obligatorios "
        "incluyen la definición y clasificación de categorías de impacto y la caracterización; entre "
        "los opcionales se encuentran la normalización y la ponderación. Las categorías se seleccionan "
        "para representar los efectos de las emisiones y del consumo de recursos naturales durante la "
        "producción, el uso y la disposición del proceso evaluado. En la mayoría de las metodologías de "
        "EICV, estos flujos se relacionan con tres áreas principales de protección: la calidad del "
        "ecosistema, la salud humana y los recursos naturales. Estas áreas se vinculan con indicadores "
        "de punto medio y de punto final."
    ),
    70: (
        "La cuarta fase corresponde a la interpretación de los resultados y facilita una toma de "
        "decisiones más informada por parte de los interesados. Puede incluir la comparación del "
        "desempeño ambiental de distintos sistemas de gestión de residuos y la identificación de "
        "oportunidades de mejora. El análisis de sensibilidad permite evaluar si las incertidumbres de "
        "los datos o de los métodos seleccionados afectan los resultados y las conclusiones, con el "
        "propósito de aumentar la confianza en su correspondencia con el objetivo del estudio. Puede "
        "realizarse mediante escenarios hipotéticos que modifican sistemáticamente parámetros de "
        "entrada o mediante simulaciones de Monte Carlo (Macktoobian, 2024)."
    ),
    71: (
        "Según Macktoobian (2024), realizar un ACV puede ser exigente en términos de recursos y tiempo. "
        "Su exhaustividad depende de las decisiones del estudio; sin embargo, la recolección y la "
        "disponibilidad de datos pueden representar un desafío e influir considerablemente en la "
        "precisión de los resultados. Por ello, es esencial considerar la disponibilidad de datos, la "
        "duración del estudio y los recursos financieros en relación con los beneficios esperados."
    ),
    74: (
        "El Refinamiento de 2019 de las Directrices de 2006 del Grupo Intergubernamental de Expertos "
        "sobre el Cambio Climático (IPCC, por sus siglas en inglés) proporciona una metodología "
        "estandarizada para estimar las emisiones de GEI. Se organiza en diversos sectores, incluido el "
        "agrícola, y resulta fundamental para desarrollar inventarios en categorías de impacto como el "
        "cambio climático. Las directrices desglosan las emisiones por categorías y subcategorías; para "
        "este proyecto son pertinentes la gestión del estiércol y los suelos gestionados, pues permiten "
        "cuantificar emisiones directas de metano (CH₄) y óxido nitroso (N₂O), así como emisiones "
        "indirectas relacionadas con la volatilización y la lixiviación de compuestos nitrogenados, "
        "como amoníaco (NH₃) y nitratos (NO₃⁻)."
    ),
    75: (
        "En el contexto del ACV, las metodologías del IPCC (2019) no solo permiten estimar la "
        "contribución de estas emisiones al cambio climático, sino también aportar datos sobre el "
        "nitrógeno perdido del sistema que contribuye a la eutrofización. De esta manera, las directrices "
        "facilitan una aproximación sistemática y detallada para evaluar el impacto ambiental del "
        "manejo del estiércol en categorías clave del inventario."
    ),
    76: (
        "Según el IPCC (2019), las emisiones indirectas se originan en pérdidas de nitrógeno en formas "
        "volátiles, principalmente amoníaco (NH₃) y óxidos de nitrógeno (NOx). La fracción de nitrógeno "
        "orgánico que se mineraliza como nitrógeno amoniacal durante la recolección y el almacenamiento "
        "del estiércol depende principalmente de la disponibilidad de oxígeno, el tiempo y la "
        "temperatura. Formas simples de nitrógeno orgánico, como la urea en mamíferos y el ácido úrico "
        "en aves de corral, se mineralizan rápidamente y pueden transformarse en amoníaco en condiciones "
        "alcalinas. Debido a su alta volatilidad, el amoníaco se dispersa con facilidad en el aire "
        "circundante (Asman et al., 1998; Monteny y Erisman, 1998). Las pérdidas de nitrógeno comienzan "
        "en el punto de excreción de las áreas de producción animal, como las salas de ordeño, y "
        "continúan durante el almacenamiento y el tratamiento. Concluyen cuando los productos del "
        "sistema de gestión se disponen, en su mayoría, sobre suelos gestionados."
    ),
    79: (
        "En general, la reutilización de residuos sólidos mediante procesos de compostaje y "
        "lombricompostaje genera efectos ambientales favorables (Lim et al., 2016). Mediante un ACV "
        "aplicado al manejo de residuos municipales, Komakech et al. (2015) concluyeron que un sistema "
        "de digestión anaeróbica (DA) presentó mejor desempeño que el compostaje. En comparación con el "
        "lombricompostaje, la digestión anaerobia mostró diferencias de 104 kWh/t, 28,6 kg CO₂-eq/t y "
        "126,4 g PO₄³⁻-eq/t en uso de energía, cambio climático y eutrofización, respectivamente. No "
        "obstante, los sistemas de compostaje son más sencillos de implementar y, en cambio climático, "
        "el lombricompostaje supera al depósito en rellenos sanitarios. Además, su manejo eficiente "
        "puede reducir las emisiones y mejorar el desempeño climático."
    ),
    80: (
        "Macktoobian (2024) realizó un ACV detallado del lombricompostaje de residuos orgánicos "
        "municipales, con una unidad funcional de 1 kg de lombricompost, datos de la base Ecoinvent y "
        "el método ReCiPe. El estudio cuantificó las contribuciones al cambio climático, la "
        "eutrofización de agua dulce y la eutrofización marina. El proceso produjo 0,10999 kg CO₂-eq "
        "para cambio climático, 1,18 × 10⁻⁸ kg P-eq para eutrofización de agua dulce y 2,17 × 10⁻⁹ kg "
        "N-eq para eutrofización marina. Los resultados resaltaron el potencial del lombricompost como "
        "opción sostenible frente a los fertilizantes convencionales en la producción de cultivos."
    ),
    81: (
        "A continuación se resume la literatura reciente sobre ACV aplicada a sistemas de gestión de "
        "estiércol bovino que incluyen almacenamiento de purines, aplicación en campo como enmienda "
        "agrícola o lombricompostaje. Para los estudios revisados se identificaron la meta y el alcance, "
        "la unidad funcional, las fronteras del sistema, el inventario, la evaluación de impactos y los "
        "resultados más relevantes."
    ),
    82: (
        "Komakech et al. (2016) evaluaron un sistema de manejo de excretas mediante lombricompostaje en "
        "Kampala, Uganda, y lo compararon con dos escenarios: la práctica habitual de desechar las "
        "excretas a cielo abierto y su utilización como fertilizante en jardines. Se consideraron el "
        "cambio climático y la eutrofización. La unidad funcional fue una tonelada de residuos "
        "animales libres de impurezas, procesada para generar un fertilizante de alta calidad. El "
        "alcance comenzó con la recepción de los residuos y concluyó con la aplicación del fertilizante "
        "en el campo. Para el inventario se cuantificaron los insumos de materiales y energía, así como "
        "las emisiones y los productos generados en cada etapa y sistema, mediante datos de mediciones "
        "y literatura especializada."
    ),
    83: (
        "La evaluación de impactos estimó el cambio climático y la eutrofización de cada sistema. Los "
        "factores de emisión directa del lombricompostaje fueron 10,8 g, 62,3 g y 12,8 g por megagramo "
        "de residuos orgánicos para metano, óxido nitroso y amoníaco, respectivamente. El sistema "
        "mostró un desempeño favorable en cambio climático y eutrofización; sin embargo, la disposición "
        "inadecuada del lombricompost generado podría aumentar el riesgo de eutrofización."
    ),
    84: (
        "Komakech et al. (2016) analizaron las emisiones gaseosas directas de CH₄, N₂O y NH₃ de "
        "sistemas de lombricompostaje con estiércol bovino como sustrato. Sin embargo, las emisiones se "
        "midieron una sola vez durante un ciclo completo, por lo que no se obtuvo información sobre su "
        "variación entre etapas. El estudio de Jjagwe et al. (2019) se llevó a cabo para abordar esta "
        "limitación."
    ),
    86: (
        "El resumen de Jjagwe et al. (2019) imprime emisiones acumuladas de 102 g CO₂/kg de residuo, "
        "7,6 g CH₄/kg de residuo y 3,943 × 10⁻⁵ g N₂O/kg de residuo en base seca, además de indicar que "
        "no se detectó NH₃. La cifra impresa de N₂O no coincide con la escala presentada en los "
        "resultados del artículo; por ello, el contraste de este TFG conserva el valor aprobado de "
        "39,43 mg N₂O/kg y documenta la discrepancia en la sección de resultados, sin tratarla como una "
        "validación del modelo. En comparación con otros métodos de manejo, el lombricompostaje mostró "
        "potencial para conservar nutrientes y reducir emisiones de gases de efecto invernadero. Estos "
        "resultados son relevantes porque los datos de emisiones y distribución de nutrientes pueden "
        "ser útiles para gestores de residuos, especialistas ambientales y responsables de políticas "
        "públicas, así como para la aplicación de la metodología de ACV."
    ),
    100: (
        "La lechería de la Sede del Atlántico se ubicó aproximadamente a 630 m s. n. m., en las "
        "coordenadas 9°54'12,5\" N y 83°40'16,6\" O del sistema WGS84. Para la región de Turrialba, "
        "Calderón y Chaves (2020) informaron una precipitación total anual promedio de 2.375,6 mm y, "
        "en los meses más cálidos, promedios mensuales de temperatura máxima entre 28,2 °C y 28,5 °C. "
        "La lechería funcionó como un proyecto de vinculación remunerada externa, dedicado a la "
        "producción y venta de leche para fortalecer la investigación y la transferencia tecnológica "
        "dirigida a productores de Turrialba y Jiménez. La producción se realizó con semovientes de raza "
        "Jersey adaptados a las condiciones tropicales de bajura."
    ),
    101: (
        "El procesamiento estudiado correspondió al estiércol del ganado bovino, manejado mediante "
        "lombricompostaje y mediante la producción de aguas verdes para su aplicación en campos de "
        "pastoreo. Vargas Sarmiento (2023) describió previamente la operación y otros detalles del "
        "lombricario en pilas. El área funcional total fue de 156 m², distribuida entre precomposteo, "
        "camas y secado, con superficies de 15 m², 60 m² y 81 m², respectivamente. El piso del área y "
        "las paredes de las camas se construyeron con cemento y mampostería de bloques de 12 × 20 × "
        "40 cm, respectivamente. La sección de precomposteo midió 10,3 m de largo, 0,64 m de ancho y "
        "1,7 m de profundidad, con un volumen de 11,25 m³. Las camas tuvieron una longitud total de "
        "21,5 m, un ancho de 1,62 m y una profundidad de 0,425 m; se dividieron en cinco unidades, una "
        "de ellas con la mitad del ancho indicado, y alcanzaron un volumen total de 13,3 m³."
    ),
    102: (
        "La recolección de residuos se realizó durante la limpieza del área de estancia donde los "
        "bovinos esperaban recibir los cuidados rutinarios. Los residuos sólidos se recolectaron "
        "manualmente con palas y se transportaron en cubetas hacia la zona de precomposteo. El material "
        "remanente, principalmente líquido, se incorporó al agua utilizada para lavar el piso y formó "
        "las aguas verdes. Estas fluyeron por gravedad a través del drenaje y se acumularon en una "
        "tanqueta, donde permanecieron durante dos o tres días."
    ),
}

ACADEMIC_REGRESSION_PHRASES = (
    "Influenciadas por factores",
    "De las cuales el 7%",
    "Mientras que la emisión",
    "como describe en Sarmiento",
    "lombriompost",
    "ganadería lecheras",
    "depende las condiciones",
    "Aunque el ACV enfrenta",
    "Abarcando etapas",
    "Proporcionando una comprensión",
    "escenarios comparar",
    "Según (Macktoobian",
    "Y lo comparo",
    "Sin embargo, si el lombricompost",
    "por que los datos",
    "fue descrito anteriormente por Sarmiento",
    "fueron acumulados en un tanque",
)


@dataclass
class EditorialCounters:
    table: int = 0
    figure: int = 0
    equation: int = 0


def validate_inputs() -> Path:
    reference = get_reference_docx_path(ROOT)
    if reference != MASTER:
        raise RuntimeError("La ruta validada del MASTER no coincide con la esperada.")
    required = [
        REFERENCES,
        SENSITIVITY,
        ACV_SENSITIVITY_COMPARISON,
        ACV_SENSITIVITY_THRESHOLD,
        ACV_SENSITIVITY_FIGURE,
        SIMAPRO_UNIT_REGISTRY,
        SIMAPRO_PYTHON_SUMMARY,
        SIMAPRO_AGGREGATE_REGISTRY,
    ]
    missing = [path.relative_to(ROOT) for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Faltan entradas para el documento integral: {missing}")
    acv_sensitivity_source.validate_sensitivity_freshness()
    methodology_source.validate_inputs()
    results_source.validate_inputs()
    photographic_source.validate_sources()
    return reference


def master_text(document: Document, index: int) -> str:
    value = document.paragraphs[index].text.strip()
    if not value:
        raise RuntimeError(f"El párrafo {index} esperado del MASTER está vacío.")
    return value


def add_text(document: Document, paragraphs: list[str]) -> None:
    for value in paragraphs:
        document.add_paragraph(clean_academic_label(value), style="Normal")


def add_master_paragraphs(document: Document, master: Document, indexes: range | list[int]) -> None:
    values = []
    for index in indexes:
        original = master.paragraphs[index].text.strip()
        value = MASTER_PARAGRAPH_OVERRIDES.get(index, original)
        if index in MASTER_PARAGRAPH_OVERRIDES and value == original:
            raise RuntimeError(
                f"La corrección académica gobernada del párrafo {index} no produjo cambios."
            )
        if index == 28:
            value = value.replace(
                "Instituto Nacional de Estadística y Censo [INEC]",
                "Instituto Nacional de Estadística y Censos (INEC)",
                1,
            )
        elif index == 29:
            value = value.replace(
                "Ministerio de Agricultura y Ganadería [MAG]",
                "Ministerio de Agricultura y Ganadería (MAG)",
                1,
            )
        elif index == 31:
            value = value.replace("IMN, 2021", "Instituto Meteorológico Nacional (IMN), 2021", 1)
        elif index == 52:
            value = value.replace("(NRCS, 2009)", "(NRCS, por sus siglas en inglés; 2009)")
            value = value.replace("(USDA)", "(USDA, por sus siglas en inglés)")
        elif index == 74:
            value = value.replace(
                "Directrices del IPCC",
                "Directrices del Grupo Intergubernamental de Expertos sobre el Cambio Climático "
                "(IPCC, por sus siglas en inglés)",
                1,
            )
        values.append(value)
    add_text(document, [value for value in values if value])


def add_chapter(document: Document, title: str, *, first: bool = False) -> None:
    if not first:
        document.add_page_break()
    document.add_heading(title, level=1)


def display_value(value: object, decimals: int = 4, *, exact: bool = False) -> str:
    if pd.isna(value):
        return "—"
    if isinstance(value, bool):
        return "Sí" if value else "No"
    if isinstance(value, (int, float)):
        if exact:
            return format_number(
                value,
                NumberFormat(
                    decimal_places=0,
                    scientific_below=None,
                    scientific_at_or_above=None,
                ),
            )
        return significant(value, min(max(decimals, 3), 4))
    text = clean_academic_label(value)
    replacements = {
        "ESTIERCOL FRESCO": "Estiércol fresco",
        "SOL: PRECOMPOSTADO": "Estiércol precompostado",
        "LIQ: AGUA VERDE": "Aguas verdes",
        "LIQ: PURINES": "Purines",
        "ipcc": "IPCC",
        "Amoniaco": "Amoníaco",
        "NOx as NO₂": "NOx como NO₂",
        "15a edición": "15.ª edición",
    }
    for source, target in replacements.items():
        text = text.replace(source, target)
    return text


def experimental_body_table() -> pd.DataFrame:
    """Vista compacta de la procedencia experimental y su función en el ACV."""

    return pd.DataFrame(
        [
            {
                "Material": "Estiércol fresco",
                "Procedencia física": "Sala de espera; cinco submuestras de puntos aleatorios por muestra compuesta",
                "Determinaciones": "Humedad, materia seca, cenizas, sólidos volátiles y N total",
                "Laboratorio": "Laboratorio de Bioenergía y LASA",
                "Relación con el sistema": "A1: Precomposteo; A3: Almacenamiento de aguas verdes; B1: Almacenamiento de purines",
                "Función metodológica": "Materia seca y sólidos volátiles para CH₄; N total para inicializar N y TAN en las fronteras frescas; cenizas para la transformación A1→A2",
            },
            {
                "Material": "Estiércol precompostado",
                "Procedencia física": "Pila con mayor permanencia, lista para alimentar las lombrices; no corresponde a lombricompost terminado",
                "Determinaciones": "Humedad, materia seca, cenizas, sólidos volátiles, N total, C y relación C/N",
                "Laboratorio": "Laboratorio de Bioenergía y CIA",
                "Relación con el sistema": "Salida de A1 y material de entrada a A2: Lombricompostaje",
                "Función metodológica": "Materia seca y cenizas para la transformación A1→A2; materia seca y sólidos volátiles para CH₄; N como referencia de contraste sin reinicializar A2; C y C/N como caracterización descriptiva",
            },
            {
                "Material": "Aguas verdes",
                "Procedencia física": "Tanqueta del Escenario A, después de remoción manual; cinco alícuotas consecutivas desde una abertura",
                "Determinaciones": "M1: N–NH₄, N–NO₃ y N ureico; M2: N total",
                "Laboratorio": "CIA",
                "Relación con el sistema": "A3: Almacenamiento de aguas verdes y A4: Aplicación de aguas verdes en campos de pastoreo",
                "Función metodológica": "M1 se conserva como especiación de trazabilidad; M2 aporta la referencia provisional de contraste y no reinicializa el N ni el TAN propagados",
            },
            {
                "Material": "Purines",
                "Procedencia física": "Tanqueta durante la operación temporal del Escenario B, después de remoción manual; cinco alícuotas consecutivas desde una abertura",
                "Determinaciones": "M1: N–NH₄, N–NO₃ y N ureico; M2: N total",
                "Laboratorio": "CIA",
                "Relación con el sistema": "B1: Almacenamiento de purines y B2: Aplicación de purines en campo de pastoreo",
                "Función metodológica": "M1 se conserva como especiación de trazabilidad; M2 aporta la referencia provisional de contraste y no reinicializa el N ni el TAN propagados",
            },
        ]
    )


def experimental_campaign_table() -> pd.DataFrame:
    """Diseño físico ejecutado, sin reproducir observaciones ni réplicas crudas."""

    rows = [
        ("M1", "Muestreo: 10 de noviembre de 2025; recepción LASA: 11 de noviembre", "Estiércol fresco", "4: dos para el Laboratorio de Bioenergía y dos independientes para LASA", "Laboratorio de Bioenergía: gravimetría; LASA: N total por Kjeldahl", "Conjuntos físicos disjuntos entre laboratorios"),
        ("M1", "Recepción CIA: 10 de noviembre de 2025", "Estiércol precompostado", "4: dos para el Laboratorio de Bioenergía y dos independientes para CIA", "Laboratorio de Bioenergía: gravimetría; CIA: N y C por Dumas", "Conjuntos físicos disjuntos entre laboratorios"),
        ("M1", "Recepción CIA: 10 de noviembre de 2025", "Aguas verdes", "2", "CIA: N–NH₄, N–NO₃ y N ureico", "Especiación conservada únicamente para trazabilidad"),
        ("M1", "Recepción CIA: 17 de noviembre de 2025", "Purines", "2", "CIA: N–NH₄, N–NO₃ y N ureico", "Especiación conservada únicamente para trazabilidad"),
        ("M2", "Recepción LASA: 23 de julio de 2026", "Estiércol fresco", "3", "Laboratorio de Bioenergía: gravimetría; LASA: N total por Kjeldahl", "Tres réplicas gravimétricas por muestra; el remanente de las mismas muestras se remitió a LASA"),
        ("M2", "Recepción CIA: 23 de julio de 2026", "Estiércol precompostado", "3", "Laboratorio de Bioenergía: gravimetría; CIA: N y C por Dumas", "Tres réplicas gravimétricas por muestra; el remanente de las mismas muestras se remitió a CIA"),
        ("M2", "Recepción CIA: 23 de julio de 2026", "Aguas verdes", "3", "CIA: N total por Kjeldahl y colorimetría por análisis de inyección en flujo", "Estimador provisional líquido; uso de contraste"),
        ("M2", "Recepción CIA: 27 de julio de 2026", "Purines", "3", "CIA: N total por Kjeldahl y colorimetría por análisis de inyección en flujo", "Estimador provisional líquido; uso de contraste"),
    ]
    return pd.DataFrame(
        rows,
        columns=[
            "Campaña",
            "Identificación temporal",
            "Material",
            "Muestras compuestas",
            "Determinación y laboratorio",
            "Relación física y condición de uso",
        ],
    )


def experimental_parameter_table() -> pd.DataFrame:
    """Resultados intermedios esenciales recuperados de la integración vigente."""
    require_acv_promotion_ready()

    integration = pd.read_csv(
        ROOT / "processed" / INTEGRATION_FILENAME,
        encoding="utf-8-sig",
    )
    selected = {
        ("estiércol fresco", "N total"): "Inicialización productiva de N total y TAN en A1, A3 y B1",
        ("estiércol fresco", "materia seca"): "Conversión de sólidos volátiles a base húmeda y transformación A1→A2",
        ("estiércol fresco", "cenizas"): "Transformación de masa A1→A2",
        ("estiércol fresco", "sólidos volátiles"): "Estimación de CH₄ en A1, A3 y B1",
        ("estiércol precompostado", "N total"): "Referencia experimental de A2; no reinicializa N total ni TAN",
        ("estiércol precompostado", "materia seca"): "Conversión de sólidos volátiles a base húmeda, transformación A1→A2 y conversión autorizada de la referencia de N",
        ("estiércol precompostado", "cenizas"): "Transformación de masa A1→A2",
        ("estiércol precompostado", "sólidos volátiles"): "Estimación de CH₄ en A2",
        ("aguas verdes", "N total"): "Referencia provisional de contraste; no reinicializa A3 ni A4",
        ("purines", "N total"): "Referencia provisional de contraste; no reinicializa B1 ni B2",
        ("estiércol precompostado", "carbono"): "Caracterización descriptiva; no se consume en el ACV",
        ("estiércol precompostado", "relación C/N"): "Caracterización descriptiva; no se consume en el ACV",
    }
    rows: list[dict[str, str]] = []
    for _, source in integration.iterrows():
        key = (str(source["material"]), str(source["variable"]))
        if key not in selected:
            continue
        base = str(source["unidad"])
        if key == ("estiércol precompostado", "N total"):
            base = "% en material acondicionado a 80 °C durante 48 h"
        value = float(source["valor_integrado"])
        dispersion = source.get("desviacion_estandar_entre_jornadas", "")
        if pd.notna(dispersion) and str(dispersion).strip() and float(dispersion) > 0:
            visible_result = estimate_with_uncertainty(value, float(dispersion))
        elif key in {("aguas verdes", "N total"), ("purines", "N total")}:
            visible_result = fixed(value, 4, strip_trailing_zeros=False)
        elif key == ("estiércol precompostado", "relación C/N"):
            visible_result = fixed(value, 1)
        else:
            visible_result = significant(value, 4)
        rows.append(
            {
                "Material o derivación": source["material"].capitalize(),
                "Variable": "Relación C/N" if source["variable"] == "relación C/N" else source["variable"].capitalize(),
                "Campañas elegibles": str(source["jornadas_elegibles"]).replace(";", "–"),
                "Resultado provisional": visible_result,
                "Base o unidad": base,
                "Función en el modelo": selected[key],
            }
        )
    transformation = pd.read_csv(
        ROOT / "processed" / "muestreos_transformacion_masa_interjornada.csv",
        encoding="utf-8-sig",
    )
    integrated = transformation.loc[transformation["tipo_fila"] == "integracion"].iloc[0]
    rows.append(
        {
            "Material o derivación": "Transformación de estiércol fresco a precompostado",
            "Variable": "Razón de masa húmeda remanente",
            "Campañas elegibles": str(integrated["jornadas_elegibles"]).replace(";", "–"),
            "Resultado provisional": significant(float(integrated["mass_ratio_integrado"]), 3),
            "Base o unidad": "kg/kg",
            "Función en el modelo": "Masa húmeda inferida que ingresa a A2; calculada primero por campaña y luego integrada con igual peso temporal",
        }
    )
    return pd.DataFrame(rows)


def nitrogen_contrast_context() -> dict[str, dict[str, float]]:
    """Lee los contrastes auxiliares vigentes sin recalcular el ledger físico."""

    ledger = pd.read_csv(NITROGEN_AUDIT_LEDGER, encoding="utf-8-sig")
    concentrations = pd.read_csv(
        NITROGEN_CONCENTRATION_COMPARISON, encoding="utf-8-sig"
    )
    a1_rows = ledger.loc[ledger["stage"] == "A1: Precomposteo"]
    liquid_rows = {
        code: concentrations.loc[concentrations["stage"] == stage]
        for code, stage in {
            "A3": "A4: Aplicación de aguas verdes en campos de pastoreo",
            "B1": "B2: Aplicación de purines en campo de pastoreo",
        }.items()
    }
    if len(a1_rows) != 1 or any(len(rows) != 1 for rows in liquid_rows.values()):
        raise RuntimeError(
            "Los productos de auditoría no contienen un contraste único para A1, A3 y B1."
        )

    a1 = a1_rows.iloc[0]
    if a1["derived_reference_kind"] != "benchmark_parcial_masa_a2_inferida":
        raise RuntimeError("La referencia de A1 no conserva su semántica aprobada.")
    context = {
        "A1": {
            "reference": float(a1["derived_n_reference_kg"]),
            "model": float(a1["n_total_out_kg"]),
            "difference": float(a1["model_minus_derived_reference_kg"]),
            "relative": float(a1["relative_difference_vs_derived_reference_pct"]),
        }
    }
    for code, rows in liquid_rows.items():
        source = rows.iloc[0]
        context[code] = {
            "reference": float(source["experimental_n_pct"]),
            "model": float(source["modelled_n_pct_on_theoretical_mixture"]),
            "difference": float(source["difference_model_minus_experiment_percentage_points"]),
            "relative": float(source["relative_difference_vs_experiment_pct"]),
        }

    for code, values in context.items():
        if not all(math.isfinite(value) for value in values.values()):
            raise RuntimeError(f"El contraste {code} contiene valores no finitos.")
        expected_difference = values["model"] - values["reference"]
        expected_relative = expected_difference / values["reference"] * 100.0
        if not math.isclose(
            values["difference"], expected_difference, rel_tol=0.0, abs_tol=1e-12
        ) or not math.isclose(
            values["relative"], expected_relative, rel_tol=0.0, abs_tol=1e-10
        ):
            raise RuntimeError(
                f"Las diferencias publicadas para {code} no coinciden con sus bases."
            )
    return context


NITROGEN_CONTRAST_PRECISION = {
    "A1": {"value": 1, "difference": 1, "relative": 1},
    "A3": {"value": 4, "difference": 4, "relative": 1},
    "B1": {"value": 4, "difference": 4, "relative": 1},
}


def nitrogen_direction_wording(
    value: float,
    decimals: int,
    *,
    positive: str,
    negative: str,
    zero: str,
) -> str:
    """Selecciona una interpretación coherente con el signo visible."""

    direction = rounded_direction(value, decimals)
    if direction > 0:
        return positive
    if direction < 0:
        return negative
    return zero


def nitrogen_contrast_table(context: dict[str, dict[str, float]]) -> pd.DataFrame:
    """Vista académica compacta de los tres contrastes provisionales."""

    a1_precision = NITROGEN_CONTRAST_PRECISION["A1"]
    a3_precision = NITROGEN_CONTRAST_PRECISION["A3"]
    b1_precision = NITROGEN_CONTRAST_PRECISION["B1"]

    return pd.DataFrame(
        [
            {
                "Contraste": "A1: N residual después del precomposteo",
                "Referencia experimental o derivada": f"{format_spanish_number(context['A1']['reference'], a1_precision['value'])} kg N/año",
                "Estimación modelada": f"{format_spanish_number(context['A1']['model'], a1_precision['value'])} kg N/año",
                "Diferencia absoluta (modelo − referencia)": f"{format_spanish_number(context['A1']['difference'], a1_precision['difference'], explicit_sign=True)} kg N/año",
                "Diferencia relativa": f"{format_spanish_number(context['A1']['relative'], a1_precision['relative'], explicit_sign=True)} %",
            },
            {
                "Contraste": "A3→A4: Aguas verdes",
                "Referencia experimental o derivada": f"{format_spanish_number(context['A3']['reference'], a3_precision['value'])} % N",
                "Estimación modelada": f"{format_spanish_number(context['A3']['model'], a3_precision['value'])} % N",
                "Diferencia absoluta (modelo − referencia)": f"{format_spanish_number(context['A3']['difference'], a3_precision['difference'], explicit_sign=True)} puntos porcentuales",
                "Diferencia relativa": f"{format_spanish_number(context['A3']['relative'], a3_precision['relative'], explicit_sign=True)} %",
            },
            {
                "Contraste": "B1→B2: Purines",
                "Referencia experimental o derivada": f"{format_spanish_number(context['B1']['reference'], b1_precision['value'])} % N",
                "Estimación modelada": f"{format_spanish_number(context['B1']['model'], b1_precision['value'])} % N",
                "Diferencia absoluta (modelo − referencia)": f"{format_spanish_number(context['B1']['difference'], b1_precision['difference'], explicit_sign=True)} puntos porcentuales",
                "Diferencia relativa": f"{format_spanish_number(context['B1']['relative'], b1_precision['relative'], explicit_sign=True)} %",
            },
        ]
    )


def nitrogen_results_paragraphs(
    context: dict[str, dict[str, float]],
) -> list[str]:
    """Redacta los resultados con signo y precisión coherentes."""

    def shown(code: str, key: str, *, signed: bool = False) -> str:
        precision_key = "relative" if key == "relative" else (
            "difference" if key == "difference" else "value"
        )
        return format_spanish_number(
            context[code][key],
            NITROGEN_CONTRAST_PRECISION[code][precision_key],
            explicit_sign=signed,
        )

    a1_relation = nitrogen_direction_wording(
        context["A1"]["difference"],
        NITROGEN_CONTRAST_PRECISION["A1"]["difference"],
        positive="el modelo conservó más N residual que la referencia derivada",
        negative="el modelo conservó menos N residual que la referencia derivada",
        zero="el modelo y la referencia derivada no mostraron una diferencia visible de N residual",
    )
    a3_relation = nitrogen_direction_wording(
        context["A3"]["difference"],
        NITROGEN_CONTRAST_PRECISION["A3"]["difference"],
        positive="la concentración modelada fue mayor que la medición M2",
        negative="la concentración modelada fue menor que la medición M2",
        zero="la concentración modelada no se distinguió de la medición M2",
    )
    b1_relation = nitrogen_direction_wording(
        context["B1"]["difference"],
        NITROGEN_CONTRAST_PRECISION["B1"]["difference"],
        positive="la concentración modelada fue mayor que la medición M2",
        negative="la concentración modelada fue menor que la medición M2",
        zero="la concentración modelada no se distinguió de la medición M2",
    )
    return [
        f"Después de A1, el modelo estimó {shown('A1', 'model')} kg N/año, frente a una referencia derivada de {shown('A1', 'reference')} kg N/año. La diferencia modelo menos referencia fue {shown('A1', 'difference', signed=True)} kg N/año, equivalente a {shown('A1', 'relative', signed=True)} % de la referencia; con el redondeo adoptado, {a1_relation}.",
        f"En aguas verdes, la concentración modelada fue {shown('A3', 'model')} % N y la medida en M2 fue {shown('A3', 'reference')} % N. La diferencia fue {shown('A3', 'difference', signed=True)} puntos porcentuales ({shown('A3', 'relative', signed=True)} %); con el redondeo adoptado, {a3_relation}. En purines, los valores respectivos fueron {shown('B1', 'model')} % N y {shown('B1', 'reference')} % N, con una diferencia de {shown('B1', 'difference', signed=True)} puntos porcentuales ({shown('B1', 'relative', signed=True)} %); {b1_relation}.",
    ]


def nitrogen_discussion_paragraphs(
    context: dict[str, dict[str, float]],
) -> list[str]:
    """Interpreta el sentido de cada contraste sin convertirlo en causalidad."""

    def magnitude(code: str, key: str) -> str:
        precision_key = "relative" if key == "relative" else "difference"
        return format_spanish_number(
            abs(context[code][key]),
            NITROGEN_CONTRAST_PRECISION[code][precision_key],
        )

    a1_opening = nitrogen_direction_wording(
        context["A1"]["difference"],
        NITROGEN_CONTRAST_PRECISION["A1"]["difference"],
        positive=f"el N residual modelado superó a la referencia derivada del precompostado en {magnitude('A1', 'difference')} kg N/año ({magnitude('A1', 'relative')} %)",
        negative=f"el N residual modelado fue inferior a la referencia derivada del precompostado en {magnitude('A1', 'difference')} kg N/año ({magnitude('A1', 'relative')} %)",
        zero="el N residual modelado no mostró una diferencia visible respecto de la referencia derivada del precompostado",
    )
    a3_opening = nitrogen_direction_wording(
        context["A3"]["difference"],
        NITROGEN_CONTRAST_PRECISION["A3"]["difference"],
        positive=f"la concentración modelada fue {magnitude('A3', 'relative')} % mayor que la medición M2",
        negative=f"la concentración modelada fue {magnitude('A3', 'relative')} % menor que la medición M2",
        zero="la concentración modelada no mostró una diferencia visible respecto de la medición M2",
    )
    b1_relation = nitrogen_direction_wording(
        context["B1"]["difference"],
        NITROGEN_CONTRAST_PRECISION["B1"]["difference"],
        positive="la concentración modelada fue mayor que la medición M2",
        negative="la concentración modelada fue menor que la medición M2",
        zero="la concentración modelada no mostró una diferencia visible respecto de la medición M2",
    )
    b1_rank = (
        "la discrepancia relativa de mayor magnitud entre los tres contrastes"
        if abs(context["B1"]["relative"])
        == max(abs(values["relative"]) for values in context.values())
        else "una discrepancia relativa"
    )
    b1_relative = format_spanish_number(
        context["B1"]["relative"],
        NITROGEN_CONTRAST_PRECISION["B1"]["relative"],
        explicit_sign=True,
    )
    return [
        f"En A1, {a1_opening}. El resultado indica concordancia limitada entre ambas construcciones, pero no demuestra que el modelo subestime o sobreestime una ruta específica. El N del estiércol fresco se determinó mediante Kjeldahl y el del precompostado mediante Dumas sobre material acondicionado; la conversión a base húmeda combinó este último resultado con materia seca gravimétrica independiente. Además, la masa de A2 se infirió mediante conservación supuesta de cenizas y las muestras no correspondieron a un mismo lote pesado antes y después del precomposteo.",
        f"En aguas verdes, {a3_opening}. Esta discrepancia puede relacionarse hipotéticamente con diferencias entre la dilución anual teórica y la condición puntual muestreada, así como con la acumulación, la residencia, la mezcla, la sedimentación o entradas no representadas con igual detalle. La muestra de la tanqueta no estuvo acompañada por una descarga real medida que permitiera convertir la concentración en un balance anual observado.",
        f"En purines se obtuvo {b1_rank}: {b1_relative} %. Con el redondeo adoptado, {b1_relation}. Su magnitud no demuestra una pérdida gaseosa mayor ni una pérdida real total de N, porque la concentración modelada combina N propagado, una masa teórica de estiércol depositado y agua anualizada, mientras la referencia procede de muestras M2 de una operación temporal. La dilución efectiva, las condiciones de acumulación y la representatividad temporal pueden contribuir a la discrepancia, pero no fueron identificadas causalmente por el diseño experimental.",
        "El cierre del balance demuestra coherencia matemática de las ecuaciones implementadas. El contraste anterior constituye una evaluación parcial de plausibilidad frente a determinaciones experimentales. Una validación experimental completa requeriría masas de entrada y salida emparejadas en A1 y caudales o masas reales de descarga asociados con las muestras líquidas, además de evidencia que permitiera diferenciar las rutas de N.",
    ]


def nitrogen_conclusion_text(context: dict[str, dict[str, float]]) -> str:
    """Sintetiza los contrastes sin fijar una dirección independiente de los datos."""

    displayed = {
        code: format_spanish_number(
            values["relative"],
            NITROGEN_CONTRAST_PRECISION[code]["relative"],
            explicit_sign=True,
        )
        for code, values in context.items()
    }
    directions = {
        code: nitrogen_direction_wording(
            values["difference"],
            NITROGEN_CONTRAST_PRECISION[code]["difference"],
            positive="superó la referencia",
            negative="fue inferior a la referencia",
            zero="no mostró diferencia visible respecto de la referencia",
        )
        for code, values in context.items()
    }
    return (
        "El contraste provisional del nitrógeno mostró diferencias modelo menos referencia "
        f"de {displayed['A1']} % en el N residual de A1, {displayed['A3']} % en aguas verdes "
        f"y {displayed['B1']} % en purines. Con el redondeo adoptado, el modelo "
        f"{directions['A1']} en A1, {directions['A3']} en aguas verdes y "
        f"{directions['B1']} en purines. Estas discrepancias "
        "delimitan la concordancia observada y orientan la revisión posterior a M3, pero no "
        "permiten validar experimentalmente los factores IPCC–EMEP/EEA ni atribuir la "
        "diferencia a mecanismos específicos."
    )


def nitrogen_propagation_table() -> pd.DataFrame:
    """Vista académica del balance canónico, sin recalcular sus magnitudes."""

    ledger = pd.read_csv(
        ROOT / "processed" / "reactive_n_ledger.csv",
        encoding="utf-8-sig",
    )
    propagated = ledger["n_total_out_kg"].where(
        ledger["n_total_out_kg"].notna(), ledger["n_returned_emep_kg"]
    )
    return pd.DataFrame(
        {
            "Etapa del sistema": ledger["stage"],
            "N total de entrada (kg N/año)": ledger["n_total_in_kg"],
            "TAN de entrada (kg N/año)": ledger["tan_in_kg"],
            "N transferido o retornado según EMEP (kg N/año)": propagated,
            "N residual del suelo después de pérdidas directas (kg N/año)": ledger[
                "soil_n_remaining_after_direct_losses_kg"
            ],
            "TAN de salida (kg N/año)": ledger["tan_out_kg"],
        }
    )


def nitrogen_direct_loss_table() -> pd.DataFrame:
    """Pérdidas físicas del balance expresadas sobre una base común de N."""

    ledger = pd.read_csv(
        ROOT / "processed" / "reactive_n_ledger.csv",
        encoding="utf-8-sig",
    )
    tan_basis = ledger["stage"].map(
        {
            "A1: Precomposteo": "TAN de entrada",
            "A2: Lombricompostaje": "TAN de entrada",
            "A3: Almacenamiento de aguas verdes": "TAN disponible después de mineralización",
            "A4: Aplicación de aguas verdes en campos de pastoreo": "TAN de entrada a la aplicación",
            "B1: Almacenamiento de purines": "TAN disponible después de mineralización",
            "B2: Aplicación de purines en campo de pastoreo": "TAN de entrada a la aplicación",
        }
    )
    return pd.DataFrame(
        {
            "Etapa del sistema": ledger["stage"],
            "Base de TAN para las pérdidas": tan_basis,
            "NH₃-N (kg N/año)": ledger["nh3_n_kg"],
            "NOx-N (kg N/año)": ledger["nox_n_kg"],
            "N₂-N (kg N/año)": ledger["n2_n_kg"],
            "N₂O-N directo (kg N/año)": ledger["n2o_n_direct_kg"],
            "N perdido en agua durante el manejo (kg N/año)": ledger["n_water_loss_kg"],
            "N por lixiviación o escorrentía (kg N/año)": ledger["n_leach_runoff_kg"],
        }
    )


def detailed_emission_table() -> pd.DataFrame:
    """Desagrega rutas ya calculadas en la tabla canónica de emisiones."""

    emissions = pd.read_csv(
        ROOT / "outputs" / "tablas_tesis" / "tabla_06_emisiones_por_etapa.csv",
        encoding="utf-8-sig",
    )
    emissions = emissions.loc[
        ~emissions["sustancia"].astype(str).str.contains("diésel", case=False, na=False)
    ].copy()
    stages = (
        emissions[["escenario", "etapa", "nombre_etapa"]]
        .drop_duplicates()
        .sort_values(["escenario", "etapa"])
    )
    rows: list[dict[str, str | float]] = []
    for _, stage in stages.iterrows():
        selected = emissions.loc[
            (emissions["escenario"] == stage["escenario"])
            & (emissions["etapa"] == stage["etapa"])
        ]
        values = {
            "CH₄ (kg/año)": 0.0,
            "N₂O directo (kg/año)": 0.0,
            "N₂O indirecto por volatilización (kg/año)": 0.0,
            "N₂O indirecto por lixiviación (kg/año)": 0.0,
            "NH₃ (kg/año)": 0.0,
            "NOx como NO₂ (kg/año)": 0.0,
            "NO₃⁻ (kg/año)": 0.0,
        }
        for _, emission in selected.iterrows():
            substance = str(emission["sustancia"])
            description = str(emission["emision"]).casefold()
            value = float(emission["valor"])
            if substance == "CH4":
                values["CH₄ (kg/año)"] = value
            elif substance == "N2O" and (
                "indirecto por volatilizacion" in description
                or "indirecto por deposicion atmosferica" in description
            ):
                values["N₂O indirecto por volatilización (kg/año)"] = value
            elif substance == "N2O" and "indirecto" in description and "lixiviacion" in description:
                values["N₂O indirecto por lixiviación (kg/año)"] = value
            elif substance == "N2O" and description.startswith("n2o directo"):
                values["N₂O directo (kg/año)"] = value
            elif substance == "NH3":
                values["NH₃ (kg/año)"] = value
            elif substance == "NOx":
                values["NOx como NO₂ (kg/año)"] = value
            elif substance == "NO3":
                values["NO₃⁻ (kg/año)"] = value
        rows.append(
            {
                "Etapa del sistema": f"{stage['escenario']}{int(stage['etapa'])}: "
                + re.sub(r"^Etapa\s+\d+:\s*", "", str(stage["nombre_etapa"])),
                **values,
            }
        )
    return pd.DataFrame(rows)


def climate_contribution_table() -> pd.DataFrame:
    """Recupera la desagregación climática ya calculada por el pipeline."""

    totals = pd.read_csv(
        ROOT / "processed" / "acv_impacto_total_por_escenario.csv",
        encoding="utf-8-sig",
    )
    return totals[
        [
            "Escenario",
            "clima_manejo_ef31_kg_co2eq",
            "clima_electricidad_imn_kg_co2eq",
            "clima_diesel_ef31_kg_co2eq",
            "impacto_calentamiento_global_kg_co2eq",
        ]
    ].rename(
        columns={
            "clima_manejo_ef31_kg_co2eq": "Manejo del estiércol (kg CO₂-eq/año)",
            "clima_electricidad_imn_kg_co2eq": "Electricidad (kg CO₂-eq/año)",
            "clima_diesel_ef31_kg_co2eq": "Diésel (kg CO₂-eq/año)",
            "impacto_calentamiento_global_kg_co2eq": "Cambio climático total (kg CO₂-eq/año)",
        }
    )


def operational_resource_context() -> dict[str, float]:
    """Magnitudes operativas únicas recuperadas de las salidas responsables."""

    inventory = pd.read_csv(
        ROOT / "processed" / "acv_inventario_recursos_operativos.csv",
        encoding="utf-8-sig",
    )
    totals = pd.read_csv(
        ROOT / "processed" / "acv_impacto_total_por_escenario.csv",
        encoding="utf-8-sig",
    )
    electricity = inventory.loc[inventory["flujo"] == "Electricidad"].iloc[0]
    diesel = inventory.loc[inventory["flujo"] == "Diésel"].iloc[0]
    climate = totals.loc[totals["Escenario"] == "A"].iloc[0]
    return {
        "electricity_kwh": float(electricity["cantidad_anual"]),
        "diesel_l": float(diesel["cantidad_anual"]),
        "electricity_climate": float(climate["clima_electricidad_imn_kg_co2eq"]),
        "diesel_climate": float(climate["clima_diesel_ef31_kg_co2eq"]),
        "diesel_co2": float(diesel["co2_fosil_diesel_kg"]),
        "diesel_ch4": float(diesel["ch4_fosil_diesel_kg"]),
        "diesel_n2o": float(diesel["n2o_combustion_diesel_kg"]),
    }


def inventory_mass_table() -> pd.DataFrame:
    """Masas activas por etapa recuperadas de la vista académica vigente."""

    flows = results_source.flow_summary()
    stage_codes = flows["Escenario"].astype(str) + flows["Etapa"].astype(int).astype(str)
    stage_names = flows["Nombre de etapa"].astype(str).str.replace(
        r"^Etapa\s+\d+:\s*", "", regex=True
    )
    meanings = {
        "A1": "Estiércol fresco recolectado; masa húmeda anual",
        "A2": "Precompostado de entrada; masa húmeda inferida mediante la transformación A1→A2",
        "A3": "Fracción de boñiga incorporada a las aguas verdes; el agua se excluye de esta masa de actividad",
        "A4": "Masa equivalente: agua de lavado + fracción de boñiga; no es masa de estiércol medida ni base de N",
        "B1": "Estiércol fresco teóricamente depositado; el agua se excluye de esta masa de actividad",
        "B2": "Masa equivalente: agua de lavado + boñiga; no es masa de estiércol medida ni base de N",
    }
    return pd.DataFrame(
        {
            "Etapa del sistema": stage_codes + ": " + stage_names,
            "Masa gestionada (kg eq/año)": flows[
                "Masa equivalente total (kg eq/año)"
            ],
            "Significado físico": stage_codes.map(meanings),
        }
    )


def add_dataframe(
    document: Document,
    profile,
    counters: EditorialCounters,
    description: str,
    dataframe: pd.DataFrame,
    *,
    decimals: int = 4,
    column_formats: dict[str, NumberFormat] | None = None,
    exact_columns: set[str] | None = None,
    font_size_pt: float | None = None,
    column_widths_inches: list[float] | None = None,
    body_alignment: WD_ALIGN_PARAGRAPH | None = None,
) -> int:
    counters.table += 1
    caption_start = len(document.paragraphs)
    add_master_caption(document, f"Tabla {counters.table}. {description}")
    caption_paragraphs = document.paragraphs[caption_start:]
    for paragraph in caption_paragraphs:
        paragraph.paragraph_format.keep_together = True
        paragraph.paragraph_format.keep_with_next = True
    table = document.add_table(rows=1, cols=len(dataframe.columns))
    for column_index, column in enumerate(dataframe.columns):
        table.rows[0].cells[column_index].text = clean_academic_label(column)
    column_formats = column_formats or {}
    exact_columns = exact_columns or set()
    for _, row in dataframe.iterrows():
        cells = table.add_row().cells
        for column_index, (column, value) in enumerate(row.items()):
            if column in column_formats and isinstance(value, (int, float)) and not pd.isna(value):
                cells[column_index].text = format_number(value, column_formats[column])
            else:
                cells[column_index].text = display_value(
                    value,
                    decimals,
                    exact=column in exact_columns,
                )
    for row_index, row in enumerate(table.rows):
        tr_properties = row._tr.get_or_add_trPr()
        cant_split = OxmlElement("w:cantSplit")
        tr_properties.append(cant_split)
        if row_index == 0:
            table_header = OxmlElement("w:tblHeader")
            table_header.set(qn("w:val"), "true")
            tr_properties.append(table_header)
    format_table_like_master(table, profile)
    # Word respeta de forma más fiable la unión rótulo–tabla cuando la cadena
    # keep-with-next alcanza el encabezado y la primera fila de datos.
    if len(table.rows) > 1:
        for row in table.rows[:2]:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.keep_together = True
                    paragraph.paragraph_format.keep_with_next = True
    if column_widths_inches is not None:
        if len(column_widths_inches) != len(dataframe.columns):
            raise ValueError("La cantidad de anchos no coincide con las columnas de la tabla.")
        table.autofit = False
        for row in table.rows:
            for cell, width in zip(row.cells, column_widths_inches):
                cell.width = Inches(width)
    if font_size_pt is not None or body_alignment is not None:
        for row_index, row in enumerate(table.rows):
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    if body_alignment is not None and row_index > 0:
                        paragraph.alignment = body_alignment
                    if font_size_pt is not None:
                        for run in paragraph.runs:
                            run.font.size = Pt(font_size_pt)
    return counters.table


def add_table_note(document: Document, text: str) -> None:
    """Añade una nota académica inmediatamente después de una tabla."""

    style_name = "Nota de tabla"
    if style_name not in document.styles:
        style = document.styles.add_style(style_name, WD_STYLE_TYPE.PARAGRAPH)
        style.font.name = "Times New Roman"
        style.font.size = Pt(10)
        style.paragraph_format.first_line_indent = Pt(0)
        style.paragraph_format.left_indent = Pt(0)
        style.paragraph_format.space_before = Pt(3)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.line_spacing = 1.0
    paragraph = document.add_paragraph(style=style_name)
    paragraph.add_run("Nota. ").bold = True
    paragraph.add_run(clean_academic_label(text))


def add_oriented_section(document: Document, orientation: WD_ORIENT):
    """Inicia una sección en página nueva con la orientación solicitada."""

    section = document.add_section(WD_SECTION.NEW_PAGE)
    if section.orientation != orientation:
        width, height = section.page_width, section.page_height
        section.orientation = orientation
        section.page_width = height
        section.page_height = width
    return section


def add_page_field(paragraph) -> None:
    """Inserta un campo PAGE nativo de Word con un resultado de reserva visible."""

    paragraph.clear()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    result = OxmlElement("w:t")
    result.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for element in (begin, instruction, separate, result, end):
        run._r.append(element)


def enable_automatic_field_updates(document: Document) -> None:
    """Solicita a Word actualizar campos al abrir el documento."""

    settings = document.settings.element
    update_fields = settings.find(qn("w:updateFields"))
    if update_fields is None:
        update_fields = OxmlElement("w:updateFields")
        settings.append(update_fields)
    update_fields.set(qn("w:val"), "true")


def add_native_table_of_contents(document: Document) -> None:
    """Inserta una tabla de contenido Word actualizable con niveles 1–3."""

    if TOC_STYLE_NAME not in document.styles:
        toc_title_style = document.styles.add_style(
            TOC_STYLE_NAME, WD_STYLE_TYPE.PARAGRAPH
        )
        toc_title_style.base_style = document.styles["Heading 1"]
        style_properties = toc_title_style.element.get_or_add_pPr()
        outline_level = style_properties.find(qn("w:outlineLvl"))
        if outline_level is None:
            outline_level = OxmlElement("w:outlineLvl")
            style_properties.append(outline_level)
        # El nivel 9 equivale a texto independiente del esquema: conserva la
        # apariencia de título sin incluir «Contenido» dentro de su propio índice.
        outline_level.set(qn("w:val"), "9")

    title = document.add_paragraph("Contenido", style=TOC_STYLE_NAME)
    title.paragraph_format.keep_with_next = True
    field_paragraph = document.add_paragraph(style="Normal")
    field_paragraph.paragraph_format.left_indent = Pt(0)
    field_paragraph.paragraph_format.first_line_indent = Pt(0)

    begin_run = field_paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    begin.set(qn("w:dirty"), "true")
    begin_run._r.append(begin)

    instruction_run = field_paragraph.add_run()
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = TOC_INSTRUCTION
    instruction_run._r.append(instruction)

    separator_run = field_paragraph.add_run()
    separator = OxmlElement("w:fldChar")
    separator.set(qn("w:fldCharType"), "separate")
    separator_run._r.append(separator)

    placeholder_run = field_paragraph.add_run(
        "La tabla de contenido se actualizará automáticamente al abrir el documento en Microsoft Word."
    )
    placeholder_run.italic = True

    end_run = field_paragraph.add_run()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    end_run._r.append(end)
    enable_automatic_field_updates(document)


def configure_page_numbering(document: Document) -> None:
    """Numera el integral de forma continua y oculta el número solo en portada."""

    if not document.sections:
        raise RuntimeError("El documento integral no contiene secciones.")
    first_section = document.sections[0]
    first_section.different_first_page_header_footer = True
    first_page_header = first_section.first_page_header
    first_page_header.is_linked_to_previous = False
    first_page_header.paragraphs[0].text = PROVISIONAL_LABEL
    first_page_header.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    first_page_footer = first_section.first_page_footer
    first_page_footer.is_linked_to_previous = False
    first_page_footer.paragraphs[0].clear()

    first_footer = first_section.footer
    first_footer.is_linked_to_previous = False
    add_page_field(first_footer.paragraphs[0])
    for section in document.sections[1:]:
        section.footer.is_linked_to_previous = True


def add_figure(
    document: Document,
    counters: EditorialCounters,
    file_name: str | Path,
    description: str,
    *,
    page_break_before: bool = False,
) -> int:
    image = Path(file_name)
    if not image.is_absolute():
        image = FIG_DIR / image
    if not image.exists():
        raise FileNotFoundError(f"No existe la figura requerida: {image.relative_to(ROOT)}")
    counters.figure += 1
    caption_start = len(document.paragraphs)
    add_master_caption(document, f"Figura {counters.figure}. {description}")
    caption_paragraphs = document.paragraphs[caption_start:]
    if page_break_before and caption_paragraphs:
        caption_paragraphs[0].paragraph_format.page_break_before = True
    for caption_paragraph in caption_paragraphs:
        caption_paragraph.paragraph_format.keep_together = True
        caption_paragraph.paragraph_format.keep_with_next = True
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.keep_together = True
    paragraph.add_run().add_picture(str(image), width=Inches(6.0))
    return counters.figure


def add_equation(
    document: Document,
    counters: EditorialCounters,
    equation_latex: str,
    introduction: str | None = None,
    definitions: list[tuple[str, str]] | None = None,
) -> int:
    counters.equation += 1
    if introduction:
        paragraph = document.add_paragraph(
            clean_academic_label(introduction), style="Normal"
        )
        paragraph.paragraph_format.keep_with_next = True
    equation = add_word_equation(document, equation_latex, number=counters.equation)
    if definitions:
        equation.paragraph_format.keep_with_next = True
        add_symbol_definitions(document, definitions)
    return counters.equation


def generate_system_boundary_figure() -> None:
    """Reconstruye las fronteras vigentes de ambos escenarios desde código."""

    def box(axis, x, y, width, height, text, *, facecolor="#EAF2F8", fontsize=8.5):
        patch = FancyBboxPatch(
            (x, y),
            width,
            height,
            boxstyle="round,pad=0.015,rounding_size=0.012",
            linewidth=1.0,
            edgecolor="#1F3A4D",
            facecolor=facecolor,
        )
        axis.add_patch(patch)
        axis.text(x + width / 2, y + height / 2, text, ha="center", va="center", fontsize=fontsize)
        return patch

    def arrow(axis, start, end, *, text=None, text_offset=(0.0, 0.0), style="-"):
        axis.add_patch(
            FancyArrowPatch(
                start,
                end,
                arrowstyle="-|>",
                mutation_scale=12,
                linewidth=1.2,
                linestyle=style,
                color="#263238",
                shrinkA=2,
                shrinkB=2,
            )
        )
        if text:
            axis.text(
                (start[0] + end[0]) / 2 + text_offset[0],
                (start[1] + end[1]) / 2 + text_offset[1],
                text,
                ha="center",
                va="center",
                fontsize=7.5,
                color="#263238",
            )

    def prepare_axis(axis, title):
        axis.set_xlim(0, 1)
        axis.set_ylim(0, 1)
        axis.axis("off")
        axis.add_patch(Rectangle((0.025, 0.07), 0.95, 0.84, fill=False, linewidth=1.4, edgecolor="#2E75B6"))
        axis.text(0.5, 0.955, title, ha="center", va="top", fontsize=11, fontweight="bold")
        axis.text(0.965, 0.925, "Frontera del sistema", ha="right", va="bottom", fontsize=7.5, color="#2E75B6")

    fig, axes = plt.subplots(2, 1, figsize=(10, 9.2))

    ax = axes[0]
    prepare_axis(ax, "Escenario A: ruta sólida y ruta de aguas verdes")
    box(ax, 0.36, 0.76, 0.28, 0.09, "Flujo común de estiércol fresco\n26 278,7 kg/año", facecolor="#F3F6F8")
    ax.text(0.50, 0.69, "Separación física durante la limpieza", ha="center", va="center", fontsize=7.5, fontstyle="italic")
    box(ax, 0.11, 0.49, 0.25, 0.10, "A1: Precomposteo")
    box(ax, 0.11, 0.21, 0.25, 0.10, "A2: Lombricompostaje")
    box(ax, 0.64, 0.49, 0.25, 0.10, "A3: Almacenamiento\nde aguas verdes")
    box(ax, 0.64, 0.21, 0.25, 0.10, "A4: Aplicación de aguas verdes\nen campos de pastoreo")
    arrow(ax, (0.46, 0.76), (0.235, 0.59), text="Fracción paleada\n17 525,1 kg/año", text_offset=(-0.06, 0.035))
    arrow(ax, (0.54, 0.76), (0.765, 0.59), text="Fracción remanente\n8 753,6 kg/año", text_offset=(0.06, 0.035))
    arrow(ax, (0.235, 0.49), (0.235, 0.31))
    arrow(ax, (0.765, 0.49), (0.765, 0.31))
    arrow(ax, (0.97, 0.54), (0.89, 0.54), text="Agua de lavado", text_offset=(0.0, 0.045))
    arrow(ax, (0.11, 0.525), (0.055, 0.40), text="Drenaje a suelo agrícola\no matorral", text_offset=(0.035, -0.01), style="--")
    ax.text(0.90, 0.64, "Electricidad", ha="center", va="center", fontsize=7.5)
    arrow(ax, (0.88, 0.62), (0.85, 0.59))
    ax.text(0.765, 0.14, "Diésel", ha="center", va="center", fontsize=7.5)
    arrow(ax, (0.765, 0.16), (0.765, 0.21))
    ax.text(0.235, 0.13, "Lombricompost", ha="center", va="center", fontsize=7.5)
    arrow(ax, (0.235, 0.21), (0.235, 0.16))
    arrow(ax, (0.36, 0.54), (0.45, 0.54), text="Emisiones", text_offset=(0.0, 0.035), style="--")
    arrow(ax, (0.36, 0.26), (0.45, 0.26), text="Emisiones", text_offset=(0.0, 0.035), style="--")
    arrow(ax, (0.64, 0.54), (0.55, 0.54), text="Emisiones", text_offset=(0.0, 0.035), style="--")
    arrow(ax, (0.64, 0.26), (0.55, 0.26), text="Emisiones", text_offset=(0.0, 0.035), style="--")

    ax = axes[1]
    prepare_axis(ax, "Escenario B: almacenamiento y aplicación de purines")
    box(ax, 0.08, 0.54, 0.25, 0.12, "Flujo común de estiércol fresco\n26 278,7 kg/año", facecolor="#F3F6F8")
    box(ax, 0.40, 0.54, 0.22, 0.12, "B1: Almacenamiento\nde purines")
    box(ax, 0.70, 0.54, 0.24, 0.12, "B2: Aplicación de purines\nen campo de pastoreo")
    arrow(ax, (0.33, 0.60), (0.40, 0.60))
    arrow(ax, (0.62, 0.60), (0.70, 0.60))
    arrow(ax, (0.51, 0.80), (0.51, 0.66), text="Agua de lavado", text_offset=(0.09, 0.0))
    ax.text(0.46, 0.43, "Electricidad", ha="center", va="center", fontsize=7.5)
    arrow(ax, (0.46, 0.46), (0.46, 0.54))
    ax.text(0.77, 0.43, "Diésel", ha="center", va="center", fontsize=7.5)
    arrow(ax, (0.77, 0.46), (0.77, 0.54))
    ax.text(0.50, 0.22, "Se cuantifican emisiones de manejo y consumos operativos dentro de la frontera.", ha="center", va="center", fontsize=8)
    arrow(ax, (0.57, 0.54), (0.57, 0.31), text="Emisiones", text_offset=(0.065, 0.0), style="--")
    arrow(ax, (0.88, 0.54), (0.88, 0.31), text="Emisiones", text_offset=(0.065, 0.0), style="--")

    fig.subplots_adjust(left=0.03, right=0.97, top=0.98, bottom=0.03, hspace=0.10)
    INTEGRAL_FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(SYSTEM_BOUNDARY_PNG, dpi=300, bbox_inches="tight", metadata={"Date": None})
    with matplotlib.rc_context({"svg.hashsalt": SVG_HASHSALT}):
        fig.savefig(SYSTEM_BOUNDARY_SVG, bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)
    svg_lines = SYSTEM_BOUNDARY_SVG.read_text(encoding="utf-8").splitlines()
    SYSTEM_BOUNDARY_SVG.write_text(
        "\n".join(line.rstrip() for line in svg_lines) + "\n",
        encoding="utf-8",
    )


def read_reference_registry() -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for line in REFERENCES.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 6 or cells[0] in {"Clave", "---"} or set(cells[0]) == {"-"}:
            continue
        entries.append(
            {
                "key": cells[0],
                "reference": cells[1].replace("*", "").replace("`", ""),
                "section": cells[2],
                "purpose": cells[3],
                "status": cells[4],
                "notes": cells[5],
            }
        )
    keys = [entry["key"] for entry in entries]
    duplicates = sorted(key for key, count in Counter(keys).items() if count > 1)
    if duplicates:
        raise RuntimeError(f"Hay claves bibliográficas duplicadas en el registro: {duplicates}")
    found = set(keys)
    missing = sorted(REQUIRED_REFERENCE_KEYS - found)
    if missing:
        raise RuntimeError(f"Faltan referencias requeridas en el registro: {missing}")
    missing_candidates = sorted(INTERNAL_CANDIDATE_REFERENCE_KEYS - found)
    if missing_candidates:
        raise RuntimeError(f"Faltan referencias candidatas gobernadas en el registro: {missing_candidates}")
    unclassified = sorted(found - REQUIRED_REFERENCE_KEYS - INTERNAL_CANDIDATE_REFERENCE_KEYS)
    if unclassified:
        raise RuntimeError(
            "Hay referencias sin clasificación visible/candidata en el registro: "
            f"{unclassified}"
        )
    return entries


def visible_reference_entries(entries: list[dict[str, str]]) -> list[dict[str, str]]:
    """Devuelve únicamente las referencias con una cita vigente en el integral."""

    visible = [entry for entry in entries if entry["key"] in REQUIRED_REFERENCE_KEYS]
    visible_keys = {entry["key"] for entry in visible}
    if visible_keys != REQUIRED_REFERENCE_KEYS:
        missing = sorted(REQUIRED_REFERENCE_KEYS - visible_keys)
        extra = sorted(visible_keys - REQUIRED_REFERENCE_KEYS)
        raise RuntimeError(
            f"La selección de bibliografía visible no coincide con las citas gobernadas; "
            f"faltan={missing}, sobran={extra}"
        )
    return visible


def conclusion_items() -> list[dict[str, str]]:
    totals = conclusions_source.impact_totals()
    percentages = conclusions_source.comparisons(totals)
    reference_flow, normalized = conclusions_source.processed_indicators(totals)
    collected, remainder = conclusions_source.flow_inventory(reference_flow)
    stages = conclusions_source.stage_totals()
    conclusions_source.validate_stage_sums(stages, totals)
    return conclusions_source.build_conclusions(
        totals,
        normalized,
        percentages,
        stages,
        reference_flow,
        collected,
        remainder,
    )


def sensitivity_summary() -> tuple[pd.DataFrame, float]:
    source = pd.read_csv(SENSITIVITY, encoding="utf-8-sig")
    table = pd.DataFrame(
        {
            "Factor de N₂-N respecto al TAN": source["emep_n2_factor_fraction_tan"],
            "N₂-N estimado (kg)": source["n2_n_kg"],
            "N total remanente (kg)": source["n_total_out_kg"],
            "Cambio respecto al caso central (% del N de entrada)": source[
                "change_vs_central_pct_n_total_in"
            ],
        }
    )
    maximum = float(source["change_vs_central_pct_n_total_in"].abs().max())
    return table, maximum


def acv_sensitivity_summary() -> tuple[pd.DataFrame, float]:
    source = pd.read_csv(ACV_SENSITIVITY_COMPARISON, encoding="utf-8-sig")
    climate = source[source["Categoría de impacto"].eq("Cambio climático")].copy()
    climate["Parámetro y caso"] = climate["Factor evaluado"] + ": " + climate["Caso del factor"]
    climate["Valor evaluado"] = climate.apply(
        lambda row: (
            f"{fixed(row['Valor del parámetro'], 1)} %"
            if row["Unidad del parámetro"] == "%"
            else f"{fixed(row['Valor del parámetro'], 3)} m³ CH₄/kg SV"
        ),
        axis=1,
    )
    table = climate[
        [
            "Parámetro y caso",
            "Valor evaluado",
            "Impacto escenario A",
            "Impacto escenario B",
            "Diferencia B − A",
            "Escenario de menor impacto",
            "Clasificación estable respecto a referencia",
        ]
    ].rename(
        columns={
            "Impacto escenario A": "Escenario A (kg CO₂-eq/año)",
            "Impacto escenario B": "Escenario B (kg CO₂-eq/año)",
            "Diferencia B − A": "Diferencia B − A (kg CO₂-eq/año)",
        }
    )
    threshold = pd.read_csv(ACV_SENSITIVITY_THRESHOLD, encoding="utf-8-sig")
    return table, float(threshold.iloc[0]["MCF crítico (%)"])


def simapro_aggregate_comparison() -> pd.DataFrame:
    """Cruza resultados Python regenerables con observaciones SimaPro fechadas."""

    python = pd.read_csv(
        SIMAPRO_PYTHON_SUMMARY, encoding="utf-8-sig", dtype=str, keep_default_na=False
    )
    observed = pd.read_csv(
        SIMAPRO_AGGREGATE_REGISTRY, encoding="utf-8-sig", dtype=str, keep_default_na=False
    )
    keys = ["escenario", "categoria_ef31"]
    expected_keys = {
        (scenario, category)
        for scenario in ("A", "B")
        for category in (
            "Cambio climático",
            "Eutrofización marina",
            "Eutrofización terrestre",
        )
    }
    if len(python) != 6 or len(observed) != 6:
        raise RuntimeError("La comparación agregada Python–SimaPro debe contener seis filas.")
    if set(map(tuple, python[keys].to_numpy())) != expected_keys:
        raise RuntimeError("El resumen Python no contiene las seis combinaciones esperadas.")
    if set(map(tuple, observed[keys].to_numpy())) != expected_keys:
        raise RuntimeError("El registro SimaPro no contiene las seis combinaciones esperadas.")
    if python.duplicated(keys).any() or observed.duplicated(keys).any():
        raise RuntimeError("La comparación agregada contiene claves duplicadas.")
    if not python["corrida_python"].eq(PROVISIONAL_LABEL).all():
        raise RuntimeError("El resumen Python no corresponde a PROVISIONAL M1–M2.")
    if not observed["corrida_python"].eq(PROVISIONAL_LABEL).all():
        raise RuntimeError("El registro SimaPro no corresponde a PROVISIONAL M1–M2.")
    if not observed["fecha_verificacion"].eq("2026-10-07").all():
        raise RuntimeError("El registro agregado no corresponde a la sesión del 2026-10-07.")
    if not observed["clasificacion_A_H"].eq("A").all():
        raise RuntimeError("Las seis comparaciones agregadas deben conservar clasificación A.")

    python_columns = keys + [
        "corrida_python",
        "resultado_python_esperado",
        "unidad_resultado",
        "alcance",
    ]
    observed_columns = keys + [
        "corrida_python",
        "fecha_verificacion",
        "resultado_simapro_observado",
        "unidad_resultado",
        "clasificacion_A_H",
        "evidencia_conservada",
    ]
    merged = python[python_columns].merge(
        observed[observed_columns],
        on=keys,
        how="inner",
        validate="one_to_one",
        suffixes=("_python", "_simapro"),
    )
    if not (
        merged["unidad_resultado_python"] == merged["unidad_resultado_simapro"]
    ).all():
        raise RuntimeError("Las unidades Python y SimaPro no coinciden.")
    if not merged["alcance"].str.contains("electricidad IMN excluida", regex=False).all():
        raise RuntimeError("El resumen Python no declara la exclusión de electricidad IMN.")

    evidence_root = SIMAPRO_DIR.resolve()
    for relative in merged["evidencia_conservada"]:
        evidence = (SIMAPRO_DIR / relative).resolve()
        if evidence_root not in evidence.parents or not evidence.is_file():
            raise RuntimeError(f"No existe la evidencia agregada declarada: {relative}")

    merged["diferencia_calculada"] = [
        Decimal(simapro) - Decimal(python_value)
        for simapro, python_value in zip(
            merged["resultado_simapro_observado"],
            merged["resultado_python_esperado"],
        )
    ]
    order = {
        ("A", "Cambio climático"): 0,
        ("A", "Eutrofización marina"): 1,
        ("A", "Eutrofización terrestre"): 2,
        ("B", "Cambio climático"): 3,
        ("B", "Eutrofización marina"): 4,
        ("B", "Eutrofización terrestre"): 5,
    }
    merged["orden"] = [order[(row.escenario, row.categoria_ef31)] for row in merged.itertuples()]
    return merged.sort_values("orden").reset_index(drop=True)


def simapro_aggregate_academic_table() -> pd.DataFrame:
    comparison = simapro_aggregate_comparison()

    def observed_places(value: str) -> int:
        return len(value.partition(".")[2]) if "." in value else 0

    categories = [
        f"{row.categoria_ef31} ({row.unidad_resultado_python})"
        for row in comparison.itertuples()
    ]
    return pd.DataFrame(
        {
            "Escenario": comparison["escenario"],
            "Categoría y unidad": categories,
            "Python": [
                fixed(
                    Decimal(value),
                    observed_places(observed),
                    strip_trailing_zeros=False,
                )
                for value, observed in zip(
                    comparison["resultado_python_esperado"],
                    comparison["resultado_simapro_observado"],
                )
            ],
            "SimaPro": [
                fixed(
                    Decimal(value),
                    observed_places(value),
                    strip_trailing_zeros=False,
                )
                for value in comparison["resultado_simapro_observado"]
            ],
            "Diferencia (SimaPro − Python)": [
                significant(value, 3, explicit_sign=True)
                for value in comparison["diferencia_calculada"]
            ],
            "Clasificación": comparison["clasificacion_A_H"],
        }
    )


def simapro_unit_academic_table() -> pd.DataFrame:
    """Vista académica de las nueve combinaciones verificadas en la sesión."""

    source = pd.read_csv(
        SIMAPRO_UNIT_REGISTRY, encoding="utf-8-sig", dtype=str, keep_default_na=False
    )
    expected_ids = {f"EF31-U{index:02d}" for index in range(1, 10)}
    if len(source) != 9 or set(source["id_caso"]) != expected_ids:
        raise RuntimeError("El registro presencial no conserva los nueve casos EF 3.1.")
    if source.duplicated("id_caso").any():
        raise RuntimeError("El registro presencial contiene casos duplicados.")
    if not source["version_simapro"].eq("10.4.0.0 Educational").all():
        raise RuntimeError("La versión SimaPro del registro presencial cambió.")
    if not source["nombre_metodo_simapro"].eq("Environmental Footprint 3.1 (adapted)").all():
        raise RuntimeError("El método SimaPro del registro presencial cambió.")
    if not source["version_metodo_simapro"].eq("V1.05").all():
        raise RuntimeError("La versión del método SimaPro cambió.")
    observable = source["resultado_simapro_observado"].ne("")
    if int(observable.sum()) != 7:
        raise RuntimeError("El registro presencial debe conservar siete resultados observables.")
    if source.loc[observable, "clasificacion_A_H"].value_counts().to_dict() != {"A": 6, "B": 1}:
        raise RuntimeError("La distribución A/B de los resultados unitarios cambió.")

    labels = {
        "EF31-U01": "CH₄ biogénico",
        "EF31-U02": "N₂O",
        "EF31-U03": "NH₃",
        "EF31-U04": "NH₃",
        "EF31-U05": "NOx como NO₂",
        "EF31-U06": "NOx como NO₂",
        "EF31-U07": "NO₃⁻",
        "EF31-U08": "CO₂ fósil",
        "EF31-U09": "CH₄ fósil",
    }
    rows: list[dict[str, str]] = []
    for row in source.itertuples():
        python_factor = f"{row.factor_python.replace('.', ',')} {row.unidad_factor_python}"
        observed_factor = (
            f"{row.factor_simapro_observado.replace('.', ',')} {row.unidad_factor_python}"
        )
        if row.resultado_simapro_observado:
            observed_value = (
                f"{observed_factor}; resultado: "
                f"{row.resultado_simapro_observado.replace('.', ',')} {row.unidad_resultado}"
            )
            classification = row.clasificacion_A_H
            explanation = (
                "Redondeo visible del resultado; el factor observado fue 13,47."
                if row.id_caso == "EF31-U03"
                else "Concordancia dentro de la precisión observada."
            )
        else:
            if Decimal(row.factor_python) != Decimal(row.factor_simapro_observado):
                raise RuntimeError(f"El factor inspeccionado no coincide en {row.id_caso}.")
            observed_value = f"{observed_factor}; sin resultado unitario independiente"
            classification = "A para el factor"
            explanation = "Factor inspeccionado directamente; no se ejecutó un proceso unitario."
        rows.append(
            {
                "Flujo": labels[row.id_caso],
                "Compartimento y subcompartimento": (
                    f"{row.compartimento_referencia.capitalize()}; {row.subcompartimento_referencia}"
                ),
                "Categoría": row.categoria_ef31,
                "Factor Python": python_factor,
                "Observación en SimaPro": observed_value,
                "Clasificación": classification,
                "Explicación": explanation,
            }
        )
    return pd.DataFrame(rows)


def committee_from_master(master: Document) -> list[tuple[str, str]]:
    director = master_text(master, 10)
    director_role = master_text(master, 11)
    members_line = master_text(master, 16)
    parts = [part.strip() for part in members_line.split("\t") if part.strip()]
    if len(parts) != 3 or "Miembro, Comité Asesor" not in members_line:
        raise RuntimeError("La estructura del comité asesor cambió en el MASTER.")
    first_member = parts[0]
    second_member = parts[1].removesuffix(" Miembro, Comité Asesor").strip()
    member_role = parts[2]
    committee = [
        (director, director_role),
        (first_member, member_role),
        (second_member, "Miembro, Comité Asesor"),
    ]
    if any(not name or "Comité Asesor" not in role for name, role in committee):
        raise RuntimeError("No fue posible extraer el comité asesor completo del MASTER.")
    return committee


def add_title_page(document: Document, profile, master: Document) -> None:
    centered = document.styles.add_style("Portada centrada", WD_STYLE_TYPE.PARAGRAPH)
    centered.base_style = document.styles["Normal"]
    centered.font.name = profile.font_name
    centered.font.size = Pt(profile.body_size_pt)
    centered.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    centered.paragraph_format.left_indent = Pt(0)
    centered.paragraph_format.first_line_indent = Pt(0)
    centered.paragraph_format.space_after = Pt(8)

    title_style = document.styles.add_style("Título integral", WD_STYLE_TYPE.PARAGRAPH)
    title_style.base_style = centered
    title_style.font.name = profile.font_name
    title_style.font.size = Pt(profile.title_size_pt)
    title_style.font.italic = True
    title_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_style.paragraph_format.space_before = Pt(24)
    title_style.paragraph_format.space_after = Pt(24)

    title_lines = [
        "Universidad de Costa Rica",
        "Escuela de Ingeniería de Biosistemas",
        "Trabajo Final de Graduación",
    ]
    title_paragraphs = []
    for line in title_lines:
        paragraph = document.add_paragraph(style="Portada centrada")
        paragraph.add_run(line).bold = True
        title_paragraphs.append(paragraph)
    title_paragraph = document.add_paragraph(
        "Análisis de ciclo de vida de los desechos bovinos, sólidos y líquidos "
        "producidos en una lechería especializada en Turrialba, Costa Rica",
        style="Título integral",
    )
    author = document.add_paragraph(style="Portada centrada")
    author.add_run("Mateo Cerdas Barboza\nCarné B71946")
    author.paragraph_format.space_after = Pt(18)
    for name, role in committee_from_master(master):
        committee_paragraph = document.add_paragraph(style="Portada centrada")
        committee_paragraph.add_run(name).bold = True
        committee_paragraph.add_run(f"\n{role}")
        committee_paragraph.paragraph_format.space_after = Pt(8)
    status = document.add_paragraph(style="Portada centrada")
    run = status.add_run(PROVISIONAL_LABEL)
    run.bold = True
    status.paragraph_format.space_before = Pt(18)
    note = document.add_paragraph(style="Portada centrada")
    note.add_run(
        "Resultados provisionales basados exclusivamente en las dos primeras campañas "
        "experimentales. La tercera campaña cuenta con trabajo experimental realizado y "
        "evidencia parcial, aún no validada para su integración."
    ).italic = True
    date = document.add_paragraph(style="Portada centrada")
    date.add_run(
        f"Turrialba, Costa Rica\nVersión provisional actualizada en {COVER_VERSION_DATE}"
    )

    # Espaciado estructural de los bloques de portada. La cadena keep-with-next
    # conserva el conjunto en una página sin párrafos vacíos ni saltos internos.
    for paragraph in title_paragraphs[:2]:
        paragraph.paragraph_format.space_after = Pt(4)
    title_paragraphs[-1].paragraph_format.space_after = Pt(24)
    title_paragraph.paragraph_format.space_before = Pt(20)
    title_paragraph.paragraph_format.space_after = Pt(30)
    author.paragraph_format.space_before = Pt(8)
    author.paragraph_format.space_after = Pt(24)
    for committee_paragraph in document.paragraphs[-6:-3]:
        committee_paragraph.paragraph_format.space_after = Pt(12)
    status.paragraph_format.space_before = Pt(44)
    status.paragraph_format.space_after = Pt(8)
    note.paragraph_format.space_before = Pt(8)
    note.paragraph_format.space_after = Pt(44)
    date.paragraph_format.space_before = Pt(20)
    for paragraph in document.paragraphs:
        paragraph.paragraph_format.keep_with_next = paragraph is not date


def add_preliminaries(document: Document):
    document.add_page_break()
    document.add_heading("Estado del documento", level=1)
    add_text(
        document,
        [
            "Este trabajo final de graduación (TFG) presenta resultados, discusión y conclusiones provisionales basados en la primera y la segunda campañas experimentales, designadas M1 y M2, respectivamente. La tercera campaña experimental (M3) cuenta con actividades de campo y laboratorio realizadas y evidencia gravimétrica parcial. El paquete analítico requerido todavía no está completo ni validado para su integración en el análisis de ciclo de vida; por ello, M3 no forma parte de los datos, parámetros, ecuaciones ni resultados presentados. Su incorporación futura puede modificar las magnitudes, comparaciones e interpretaciones.",
            "El alcance provisional permite interpretar de forma conjunta la caracterización experimental, el inventario del ciclo de vida, las emisiones estimadas y los indicadores de impacto, sin atribuir carácter definitivo a la comparación entre alternativas.",
        ],
    )
    add_native_table_of_contents(document)
    marker = document.add_paragraph("__LISTA_SIGLAS__")
    marker.paragraph_format.page_break_before = True
    return marker


def populate_acronym_list(document: Document, marker) -> list[str]:
    body_text = all_document_text(document).replace("__LISTA_SIGLAS__", "")
    entries = used_acronyms(body_text)
    marker.text = "Lista de siglas y abreviaturas"
    marker.style = document.styles["Heading 1"]
    anchor = marker._p
    for entry in entries:
        paragraph = document.add_paragraph(style="Normal")
        paragraph.paragraph_format.left_indent = Inches(0.35)
        paragraph.paragraph_format.first_line_indent = Inches(-0.35)
        paragraph.add_run(entry.code).bold = True
        paragraph.add_run(f" — {entry.list_definition}")
        anchor.addnext(paragraph._p)
        anchor = paragraph._p
    return [entry.code for entry in entries]


def build_document() -> tuple[int, int, int, int]:
    master = Document(str(MASTER))
    document = Document()
    profile = apply_master_format(document, MASTER)
    counters = EditorialCounters()
    methodology_context = methodology_source.methodology_context()
    result_context = results_source.results_context()
    resource_context = operational_resource_context()
    nitrogen_context = nitrogen_contrast_context()
    reference_registry = read_reference_registry()
    references = visible_reference_entries(reference_registry)
    photographic_source.generate_photographic_figures()

    for section in document.sections:
        header = section.header.paragraphs[0]
        header.text = PROVISIONAL_LABEL
        header.alignment = WD_ALIGN_PARAGRAPH.CENTER

    add_title_page(document, profile, master)
    acronym_marker = add_preliminaries(document)

    add_chapter(document, "1. Introducción")
    document.add_heading("1.1 Justificación", level=2)
    add_master_paragraphs(document, master, range(28, 37))
    document.add_heading("1.2 Delimitación del problema", level=2)
    add_master_paragraphs(document, master, [39, 40])
    add_text(
        document,
        [
            "El estudio aplicó el análisis de ciclo de vida (ACV) a dos alternativas de manejo del estiércol en la lechería. El Escenario A representa la operación habitual y comprende A1: Precomposteo, A2: Lombricompostaje, A3: Almacenamiento de aguas verdes y A4: Aplicación de aguas verdes en campos de pastoreo. El Escenario B representa el manejo conjunto de los residuos líquidos y sólidos y comprende B1: Almacenamiento de purines y B2: Aplicación de purines en campo de pastoreo. Los códigos A1–A4 y B1–B2 identifican etapas productivas y no campañas experimentales.",
            "La evaluación abarcó cambio climático, eutrofización terrestre y eutrofización marina. La evidencia experimental se organizó por campañas de muestreo: M1 corresponde a la primera campaña y M2 a la segunda; ambas sustentan los resultados provisionales. M3 corresponde a la tercera campaña, con trabajo experimental realizado y evidencia parcial disponible; sus fuentes analíticas todavía no están completas ni validadas para integrarlas al ACV. Por tanto, los resultados actuales corresponden exclusivamente a M1 y M2.",
        ],
    )

    add_chapter(document, "2. Marco teórico y antecedentes")
    inherited_theoretical_blocks = [
        ("2.1 Generación de excreta bovina", range(50, 55)),
        ("2.2 Métodos para el manejo de la excreta bovina", []),
        ("2.2.1 Lombricompostaje", [58]),
        ("2.2.2 Enmienda agrícola", [61]),
        ("2.3 Análisis de ciclo de vida e impacto ambiental", range(64, 72)),
    ]
    for title, indexes in inherited_theoretical_blocks:
        document.add_heading(title, level=2 if title.count(".") == 1 else 3)
        if indexes:
            add_master_paragraphs(document, master, indexes)

    document.add_heading("2.4 Modelado de emisiones del manejo del estiércol", level=2)
    add_text(
        document,
        [
            "En este TFG se distinguen tres niveles que no deben confundirse. El inventario reúne datos de actividad, como masas de material, contenido de sólidos volátiles, N total, nitrógeno amoniacal total, electricidad y diésel. El modelado de emisiones relaciona esos datos con factores y aproximaciones metodológicas para estimar flujos elementales hacia el aire, el agua o el suelo. La evaluación de impactos se realiza después, al caracterizar los flujos elementales obtenidos. Por tanto, un factor de emisión no es una medición directa de la finca y un factor de caracterización no genera por sí mismo una emisión.",
        ],
    )
    document.add_heading("2.4.1 Directrices para inventarios de gases de efecto invernadero", level=3)
    add_text(
        document,
        [
            "El Refinamiento de 2019 de las Directrices de 2006 del Grupo Intergubernamental de Expertos sobre el Cambio Climático (IPCC, por sus siglas en inglés) se adoptó porque actualiza el marco internacional para inventarios de gases de efecto invernadero y contiene métodos aplicables al manejo de estiércol y a las entradas orgánicas en suelos gestionados (IPCC, 2019). En las etapas de manejo A1, A2, A3 y B1, este marco permite estimar CH₄ y N₂O directo; en A4 y B2 permite representar el N₂O directo del suelo y las rutas indirectas asociadas con volatilización y con lixiviación o escorrentía. Estas estimaciones forman parte del inventario de emisiones y anteceden a la evaluación de impactos.",
            "Para CH₄, B₀ expresa la capacidad máxima de producción de metano de los sólidos volátiles; el factor de conversión de metano (MCF, por sus siglas en inglés) representa la fracción de ese potencial que se alcanza bajo el sistema de manejo y las condiciones climáticas consideradas; y la fracción asignada al sistema de manejo de desechos animales (AWMS, por sus siglas en inglés) representa la parte de la corriente ya asignada que se maneja mediante el sistema correspondiente. La masa manejada y su fracción de sólidos volátiles son datos de actividad, mientras que B₀, MCF y AWMS cumplen una función metodológica. Estos factores no constituyen mediciones directas de la lechería.",
            "Para las rutas de N, EF₃ relaciona el N que ingresa al sistema de manejo con el N₂O-N directo; EF₁ cumple la función equivalente para entradas orgánicas al suelo; EF₄ transforma en N₂O-N indirecto la deposición derivada de las pérdidas explícitas de NH₃-N y NOx-N; y EF₅ se aplica al N perdido por lixiviación o escorrentía. FracLEACH representa la fracción de N que sigue la ruta hídrica una vez que el N ha llegado al suelo. Las fracciones específicas de drenaje del manejo se mantienen separadas de esta última ruta. Así, los factores describen fenómenos y bases de actividad diferentes y se aplican únicamente en las etapas donde la ruta física está representada.",
        ],
    )
    document.add_heading("2.4.2 Emisiones de N reactivo y guía europea de inventarios atmosféricos", level=3)
    add_text(
        document,
        [
            "El marco del IPCC se complementó con la Guía de inventarios de emisiones atmosféricas 2023 del Programa cooperativo de seguimiento y evaluación del transporte a larga distancia de contaminantes atmosféricos en Europa (EMEP) y la Agencia Europea de Medio Ambiente (EEA, por sus siglas en inglés) para representar rutas de N reactivo que el modelo vigente calcula de forma explícita (European Environment Agency, 2023). Esta guía conjunta no sustituye al IPCC: aporta factores de NH₃-N, NO-N o NOx-N y N₂-N, además de la mineralización previa del N orgánico en el almacenamiento líquido, mientras el IPCC conserva las rutas de CH₄, N₂O directo e indirecto y las pérdidas hídricas que le corresponden.",
            "El nitrógeno amoniacal total constituye la base de actividad para las pérdidas atmosféricas de almacenamiento y manejo cuando así lo establece EMEP/EEA. La volatilización de NH₃ puede comenzar desde la excreción y continuar durante el almacenamiento y tratamiento del estiércol; una vez emitido, el NH₃ participa en procesos de transporte y deposición atmosférica (Asman et al., 1998; Monteny y Erisman, 1998). En A1 se utilizan relaciones para almacenamiento sólido; en A3 y B1 se representan el almacenamiento líquido y la mineralización previa; y en A4 y B2 se distinguen los factores propios de aplicación al suelo. Las masas explícitas de NH₃-N y NOx-N alimentan después la ruta indirecta de N₂O del IPCC mediante EF₄. El N₂ se conserva como pérdida física del balance de N, pero no recibe caracterización ambiental en las categorías evaluadas.",
            "A2 constituye una excepción acotada. Komakech et al. (2016) aporta la aproximación experimental adoptada para estimar NH₃ a partir de la masa húmeda de residuo que ingresa a la etapa. Esta relación no sustituye las aproximaciones EMEP/EEA utilizadas para NO y N₂, no se extiende a otras rutas o etapas y no reinicializa las reservas propagadas de N total y nitrógeno amoniacal total.",
        ],
    )
    document.add_heading("2.5 Evaluación de impactos y factores nacionales", level=2)
    document.add_heading("2.5.1 Método de Huella Ambiental 3.1", level=3)
    add_text(
        document,
        [
            "El método de Huella Ambiental 3.1 (EF 3.1, por sus siglas en inglés) pertenece a la fase de Evaluación del Impacto del Ciclo de Vida. Su función es aplicar factores de caracterización que relacionan la masa de cada flujo elemental, su compartimento ambiental y una categoría de impacto con un indicador común (Andreasi Bassi et al., 2023). En este TFG se utilizan únicamente cambio climático, eutrofización terrestre y eutrofización marina, expresadas respectivamente en kg CO₂-eq, mol N-eq y kg N-eq. El potencial de calentamiento global (PCG) expresa, en una base común de CO₂ equivalente, la contribución relativa de los gases de efecto invernadero al cambio climático durante el horizonte temporal definido por el método.",
            "La secuencia conceptual es flujo elemental por factor de caracterización igual a contribución a la categoría de impacto. Emitir una masa de CH₄, N₂O, NH₃, NOx o NO₃⁻ pertenece al inventario modelado; convertirla en una contribución potencial a cambio climático o eutrofización pertenece a la caracterización. EF 3.1 no estima ni genera las emisiones. Esta relación se implementó de forma reproducible en Python a partir de la identidad del flujo, el compartimento y la categoría; SimaPro se delimitó como herramienta de verificación independiente y no como fuente sustitutiva del inventario o de los resultados calculados en Python.",
        ],
    )
    document.add_heading("2.5.2 Factores oficiales nacionales para recursos operativos", level=3)
    add_text(
        document,
        [
            "Los factores oficiales del Instituto Meteorológico Nacional permiten representar los consumos energéticos con información nacional pertinente para Costa Rica (IMN, 2026). Su función depende del recurso. Para la electricidad se utiliza un factor agregado de consumo que entrega directamente una contribución de cambio climático y no se vuelve a caracterizar con EF 3.1. Para el diésel se emplean factores físicos de combustión que convierten el volumen consumido en masas de CO₂ fósil, CH₄ fósil y N₂O; estas emisiones elementales sí se caracterizan posteriormente con EF 3.1. La separación evita recaracterizar la electricidad o mezclar factores nacionales de inventario con factores de evaluación de impacto.",
        ],
    )
    document.add_heading("2.6 Antecedentes", level=2)
    add_master_paragraphs(document, master, range(79, 88))

    add_chapter(document, "3. Objetivos")
    document.add_heading("3.1 Objetivo general", level=2)
    document.add_paragraph(master_text(master, 91), style="Normal")
    document.add_heading("3.2 Objetivos específicos", level=2)
    document.add_paragraph(master_text(master, 93), style="Normal")
    document.add_paragraph(master_text(master, 94), style="Normal")

    add_chapter(document, "4. Metodología")
    document.add_heading("4.1 Enfoque metodológico y sitio de estudio", level=2)
    add_text(
        document,
        [
            "El estudio se desarrolló como un Análisis de Ciclo de Vida aplicado al manejo del estiércol bovino en una lechería especializada de Turrialba, Costa Rica. Comprendió la definición de meta y alcance, la construcción del Inventario de Ciclo de Vida, la estimación de emisiones por etapa y la conversión de esas emisiones a indicadores de impacto ambiental.",
        ],
    )
    add_master_paragraphs(document, master, range(100, 103))
    add_text(
        document,
        [
            "La descripción del sistema se sustentó en observaciones de campo, consultas operativas presenciales y datos publicados para la misma lechería por Sánchez-Romero y Brenes-Gamboa (2026). Cada parámetro conservó la procedencia correspondiente y no se atribuyeron a la publicación las estimaciones comunicadas o los supuestos del estudio.",
            "En la operación habitual del Escenario A, el estiércol recogido con pala se conduce a A1: Precomposteo y después a A2: Lombricompostaje. El remanente del piso se incorpora al agua de lavado y las aguas verdes llegan mediante el drenaje o canal a la tanqueta para su almacenamiento en A3. La tanqueta se vacía aproximadamente cada tres días y el tractor acciona el cañón VAIA para la aplicación en A4. La tanqueta almacena; el cañón aplica.",
        ],
    )
    document.add_heading("4.2 Meta, alcance, unidad funcional y escenarios", level=2)
    add_text(
        document,
        [
            "La meta fue comparar el desempeño ambiental de dos alternativas de manejo bajo una misma unidad funcional de 1 kg de estiércol fresco manejado. Los flujos y emisiones anuales describen la escala operacional; los indicadores por kilogramo corresponden a la normalización respecto a la unidad funcional.",
            f"El flujo anual común fue aproximadamente {results_source.fmt(methodology_context['flujo_referencia'], 1)} kg de estiércol fresco/año. En el Escenario A, la fracción sólida ingresó a A1: Precomposteo y continuó hacia A2: Lombricompostaje; el remanente se incorporó a A3: Almacenamiento de aguas verdes y A4: Aplicación de aguas verdes en campos de pastoreo. En el Escenario B, el flujo completo ingresó a B1: Almacenamiento de purines y continuó hacia B2: Aplicación de purines en campo de pastoreo.",
            "El Escenario B no fue la operación habitual permanente ni una alternativa puramente hipotética. Para materializarlo temporalmente se suspendió la desviación normal del sólido hacia precomposteo y lombricompostaje, el estiércol paleado se dirigió a la tanqueta y el remanente del piso se incorporó mediante lavado. Los purines resultantes fueron acumulados, observados y muestreados físicamente. Los escenarios A y B se materializaron en momentos distintos con la misma tanqueta y no implicaron la coexistencia de ambos contenidos. B1 representa el almacenamiento y B2 la aplicación con el mismo conjunto tractor–cañón utilizado para A4.",
            "La duración habitual de A1 fue comunicada como una estimación operativa de aproximadamente 21 días a cerca de un mes; por ello, se representa como tres a cuatro semanas sin tratar 28 días como una medición instrumentada. A2 comenzó después de A1, cuando el material precompostado ingresó a las camas, y su operación regular duró aproximadamente 13 semanas. Vargas Sarmiento (2023, sección 5.2.2.1, p. 14; sección 6.1.3, p. 25) documentó en el mismo lombricario 13 semanas desde la siembra de las lombrices y para procesar toda la boñiga. Esta referencia respalda la duración de A2, pero no se utilizó como confirmación inequívoca del tiempo operativo de A1. Las duraciones son contextuales y no escalan factores. El presente TFG no muestreó lombricompost terminado; las muestras correspondieron a material precompostado previo a A2.",
        ],
    )
    generate_system_boundary_figure()
    boundary_figure = counters.figure + 1
    add_text(
        document,
        [
            f"La Figura {boundary_figure} representa las fronteras y conexiones físicas de las alternativas evaluadas. En el Escenario A, la fracción paleada y la fracción remanente siguen rutas físicamente separadas; en el Escenario B, el flujo común completo continúa por almacenamiento y aplicación. Los consumos de electricidad y diésel se asignan a las etapas operativas correspondientes.",
        ],
    )
    boundary_figure = add_figure(
        document,
        counters,
        SYSTEM_BOUNDARY_PNG,
        "Fronteras y conexiones físicas de los escenarios evaluados.",
    )
    stage_table = methodology_source.stage_summary().drop(
        columns=["Modelo de estimación"], errors="ignore"
    )
    table_1 = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {table_1} sintetiza la jerarquía de etapas presentada en la introducción y utilizada en todo el manuscrito. En los gráficos por etapa se emplean las claves A1–A4 y B1–B2.",
        ],
    )
    table_1 = add_dataframe(
        document,
        profile,
        counters,
        "Etapas oficiales de los escenarios evaluados.",
        stage_table,
        decimals=2,
    )
    system_photo_figure = counters.figure + 1
    add_text(
        document,
        [
            f"La Figura {system_photo_figure} aporta evidencia visual complementaria de los elementos físicos asociados con las rutas descritas. Las fotografías documentan las unidades observadas y no sustituyen la definición de fronteras ni los registros operativos empleados en el inventario.",
        ],
    )
    system_photo_figure = add_figure(
        document,
        counters,
        photographic_source.SYSTEM_PHOTO_FIGURE,
        "Elementos físicos de las rutas de manejo estudiadas: (a) pila de precomposteo; (b) camas de lombricompostaje y tanques de almacenamiento del agua de lavado; (c) abertura de la tanqueta de almacenamiento con aguas verdes; y (d) cañón VAIA empleado para la aplicación de aguas verdes o purines al campo.",
    )

    document.add_heading("4.3 Diseño experimental, muestreo y análisis de laboratorio", level=2)
    document.add_heading("4.3.1 Campañas y procedencia física de las muestras", level=3)
    add_text(
        document,
        [
            "La caracterización primaria vigente procede exclusivamente de las campañas M1 y M2. En M1, las fotografías de campo y el informe de los Laboratorios de Servicios Analíticos de la Escuela de Química (LASA) documentan el muestreo de estiércol fresco el 10 de noviembre de 2025. LASA recibió esas muestras el 11 de noviembre, realizó el análisis del 13 al 14 de noviembre y emitió el informe el 19 de noviembre. Las fotografías registran trabajo experimental en el Laboratorio de Bioenergía de la Escuela de Ingeniería de Biosistemas de la Universidad de Costa Rica entre el 10 y el 11 de noviembre, sin implicar que todos los materiales se procesaran el mismo día. El Centro de Investigaciones Agronómicas (CIA) recibió el precompostado y las aguas verdes el 10 de noviembre y emitió sus informes el 21 de noviembre; recibió los purines el 17 de noviembre y emitió el informe correspondiente el 28 de noviembre.",
            "En M2, las fotografías documentan la preparación de campo el 20 de julio de 2026 y el trabajo en el Laboratorio de Bioenergía el 21 de julio. LASA recibió el estiércol fresco el 23 de julio, realizó el análisis entre el 24 de julio y el 4 de agosto y emitió el informe el 5 de agosto. El CIA recibió el precompostado y las aguas verdes el 23 de julio y emitió sus informes el 30 de julio; recibió los purines el 27 de julio y emitió el informe el 6 de agosto. Las fechas de recepción o emisión no se utilizaron como sustitutos de fechas de muestreo o de análisis cuando estas no constaban expresamente.",
            "Se distinguieron submuestra, muestra compuesta y réplica analítica. Cada muestra compuesta sólida reunió aproximadamente 500 g a partir de cinco submuestras de cerca de 100 g. El estiércol fresco se tomó en cinco puntos aleatorios de la sala de espera donde permanecían las vacas antes del ordeño. El estiércol precompostado se tomó en cinco puntos aleatorios de la pila con mayor tiempo de permanencia, cuyo material estaba listo para alimentar las lombrices. Por tanto, esta segunda muestra representa la salida de A1 y la entrada a A2, no una muestra de lombricompost terminado.",
            "Las aguas verdes y los purines se muestrearon en campañas separadas y en condiciones operativas distintas, aunque se utilizó la misma tanqueta. Antes de la toma, el contenido se removió manualmente desde el fondo durante aproximadamente 2 min con un rastrillo. Luego se reunieron cinco alícuotas consecutivas de cerca de 100 mL, tomadas con un vaso de laboratorio desde una misma abertura, hasta obtener aproximadamente 500 mL. Las dos aberturas de la tanqueta estaban muy próximas; el procedimiento no se interpreta como un muestreo espacial de zonas distantes.",
            "Antes de cada muestreo líquido, la tanqueta se vació el jueves por la tarde y recibió entradas continuas hasta el lunes por la mañana; durante ese intervalo de acumulación previo al muestreo ocurrieron dos lavados de la sala de espera. La muestra representó una acumulación operacional dinámica y no una carga estática aislada. Esta condición específica de campaña se mantuvo separada de la frecuencia operativa anual, representada por el vaciado aproximado cada tres días.",
            "En M1 se obtuvieron, para cada sólido, dos muestras compuestas destinadas al Laboratorio de Bioenergía y otras dos muestras compuestas físicamente independientes destinadas al laboratorio externo: LASA para estiércol fresco y el Laboratorio de Suelos y Foliares del CIA para precompostado. En M2 se obtuvieron tres muestras compuestas por sólido; de cada una se tomaron tres réplicas para el Laboratorio de Bioenergía y el material remanente de esas mismas muestras se remitió a LASA o CIA. En M1 se recolectaron además dos muestras compuestas de cada líquido y en M2, tres. El Apéndice D presenta el diseño ejecutado sin reproducir las observaciones ni las réplicas crudas.",
        ],
    )

    document.add_heading("4.3.2 Preparación, conservación y transporte", level=3)
    add_text(
        document,
        [
            "Las porciones sólidas se pesaron durante el muestreo con una balanza electrónica de campo A&D EJ-610. La fotografía de una pesada representativa no documenta por sí sola las cinco porciones sucesivas que formaron cada muestra compuesta. Las muestras se colocaron en recipientes de polipropileno para alimentos con capacidad aproximada de 750–900 mL, se etiquetaron y se transportaron desde Turrialba hasta la Universidad de Costa Rica en San Pedro dentro de una hielera con hielo. En M2, la identidad física compartida entre el Laboratorio de Bioenergía y los laboratorios externos se conservó tomando primero las porciones requeridas para la gravimetría y remitiendo después el material remanente de cada muestra compuesta.",
        ],
    )
    sampling_photo_figure = counters.figure + 1
    add_text(
        document,
        [
            f"La Figura {sampling_photo_figure} relaciona la toma de submuestras sólidas y líquidas con la preparación previa de la tanqueta y con las condiciones de conservación descritas. La evidencia fotográfica complementa el registro experimental y no permite identificar por sí sola si el líquido de la secuencia mostrada correspondía a aguas verdes o purines.",
        ],
    )
    sampling_photo_figure = add_figure(
        document,
        counters,
        photographic_source.SAMPLING_PHOTO_FIGURE,
        "Procedimiento de muestreo y conservación de las muestras: (a) pesada representativa de una porción sólida con la balanza electrónica de campo; (b) vaso de precipitados de 150 mL empleado para obtener las alícuotas líquidas; (c) rastrillo utilizado para remover previamente el contenido de la tanqueta; y (d) recipientes y bolsas conservados con hielo dentro de una hielera durante el transporte desde Turrialba hasta la UCR. El panel (a) no muestra las cinco porciones sucesivas de una muestra compuesta.",
    )

    document.add_heading("4.3.3 Determinaciones en el Laboratorio de Bioenergía", level=3)
    add_text(
        document,
        [
            "El Laboratorio de Bioenergía determinó humedad, materia seca, cenizas y sólidos volátiles en estiércol fresco y precompostado, con tres réplicas analíticas por muestra compuesta. Para humedad y materia seca se colocaron aproximadamente 10 g de muestra fresca por réplica en recipientes limpios, secos y previamente pesados. Mediante balanza analítica se registraron por separado la masa del recipiente vacío y la masa del recipiente con la muestra fresca. Las porciones se secaron en estufa a 105 °C durante 16 h, se enfriaron en desecador y se pesaron nuevamente para obtener la masa seca por diferencia y calcular gravimétricamente la materia seca y la humedad. Estas condiciones experimentales también fueron empleadas por Jjagwe et al. (2019) para determinar sólidos totales en estiércol bovino.",
            "Para determinar cenizas y sólidos volátiles se transfirió aproximadamente 1 g del material seco a un crisol limpio, seco y previamente pesado. Se registraron la masa del crisol vacío y la masa del crisol con la porción seca; luego se incineró la muestra en mufla a 575 °C durante 4 h, se enfrió el crisol en desecador y se realizó la pesada final. La masa de cenizas se obtuvo como la diferencia entre la masa final y la masa del crisol vacío; los sólidos volátiles correspondieron a la fracción de la masa seca perdida durante la incineración. El procedimiento se apoyó en Leitner et al. (2020), sin atribuirle el carácter de norma universal.",
            "Entre los equipos utilizados y documentados fotográficamente se encuentran una balanza analítica OHAUS PR Series, un horno de secado cuya carcasa presenta la inscripción OF-22 y una mufla Yamato con la identificación visible F0810CR. La inscripción OF-22 no se interpreta como fabricante ni como confirmación independiente del modelo, y no se infieren números de serie ni exactitudes instrumentales. Las temperaturas y los tiempos experimentales proceden de los registros del procedimiento, no de las pantallas visibles en las fotografías.",
        ],
    )
    bioenergy_photo_figure = counters.figure + 1
    add_text(
        document,
        [
            f"La Figura {bioenergy_photo_figure} presenta los principales equipos utilizados para las pesadas, el secado, la incineración y el enfriamiento en desecador. Las fotografías fueron tomadas en octubre de 2026 como documentación instrumental posterior del procedimiento común; no se atribuyen a M1 o M2 los materiales visibles ni se incorporan resultados de M3.",
        ],
    )
    bioenergy_photo_figure = add_figure(
        document,
        counters,
        photographic_source.BIOENERGY_PHOTO_FIGURE,
        "Equipos utilizados en el procedimiento fisicoquímico del Laboratorio de Bioenergía, fotografiados en octubre de 2026 como documentación instrumental posterior: (a) balanza analítica OHAUS PR Series; (b) horno de secado con la inscripción OF-22 en la carcasa; (c) mufla Yamato F0810CR; y (d) crisoles dentro de un desecador cerrado. Las imágenes documentan los equipos y el procedimiento común, pero no identifican los materiales visibles con M1 o M2 ni establecen resultados o condiciones experimentales a partir de las pantallas.",
        page_break_before=True,
    )

    document.add_heading("4.3.4 Determinaciones en LASA y CIA", level=3)
    add_text(
        document,
        [
            "LASA determinó el N total del estiércol fresco mediante Kjeldahl. El procedimiento utilizó entre 0,2 g y 0,3 g de muestra homogénea por triplicado, digestión con mezcla catalítica, destilación por arrastre de vapor hacia una solución receptora y valoración con ácido sulfúrico 0,0500 mol/L. Los resultados se expresaron como porcentaje en masa del material presentado al laboratorio.",
            "En M1, el CIA determinó por separado N–NH₄, N–NO₃ y N ureico en aguas verdes y purines. Estas especies se conservaron para trazabilidad y no se sumaron para reconstruir N total. En M2, el CIA determinó N total de ambos líquidos mediante digestión húmeda de 10 g con ácido sulfúrico por Kjeldahl, aforo a 250 mL y determinación colorimétrica mediante análisis por inyección en flujo. Los decimales internos almacenados se conservaron para el cálculo, sin atribuirles una precisión analítica formal mayor que la reportada por el laboratorio.",
            "Para el precompostado, el CIA secó el material a 80 °C durante 48 h, lo molió, lo cribó a 1 mm y pesó aproximadamente 80–100 mg para determinar N y C por combustión seca de Dumas en un autoanalizador Elementar Vario Macro Cube. Este acondicionamiento no fue una determinación de humedad y no sustituyó la gravimetría independiente del Laboratorio de Bioenergía a 105 °C durante 16 h.",
            "El porcentaje integrado de N del precompostado se conservó en la base preparada por el CIA. Únicamente para construir la referencia experimental en base húmeda de A2 se combinó con la materia seca gravimétrica del Laboratorio de Bioenergía. Esa referencia se utilizó como contraste: A2 recibió productivamente el N total y el nitrógeno amoniacal total propagados desde A1. El carbono y la relación C/N permanecieron como caracterización descriptiva, sin conversión a base húmeda ni consumo en el ACV.",
        ],
    )

    document.add_heading("4.3.5 Integración M1–M2 y relación con el modelo", level=3)
    add_text(
        document,
        [
            "La jerarquía estadística fue réplica analítica, muestra compuesta, promedio de campaña e integración entre campañas. Primero se resumieron las réplicas dentro de cada muestra compuesta y las muestras dentro de cada campaña; después se integraron los promedios de las campañas elegibles. Las réplicas analíticas no se trataron como observaciones temporales independientes y M1 y M2 recibieron igual peso, aunque M2 contuviera más muestras y réplicas.",
            "Para los sólidos metodológicamente comparables, la integración provisional combinó M1 y M2 mediante la media de sus promedios de campaña. Cuando una variable no fue compatible, no se forzó la combinación: en líquidos, M1 correspondió a especiación y se mantuvo como trazabilidad, mientras que el N total provisional procedió solo de M2 mediante Kjeldahl. No se aplicaron pruebas inferenciales.",
            "La transformación de estiércol fresco a precompostado se calculó primero por campaña a partir de la materia seca y las cenizas de ambos materiales. Después se integraron las razones de M1 y M2 con igual peso temporal y la diferencia de masa se derivó de esa razón integrada; no se construyó a partir de un promedio global previo de las cuatro mediciones.",
            "La secuencia experimental fue muestra, determinación, resultado analítico, resumen de campaña, integración M1–M2, parámetro experimental y consumo por una etapa o ecuación. La materia seca y los sólidos volátiles del estiércol fresco alimentaron las estimaciones de CH₄ de A1, A3 y B1; las variables equivalentes del precompostado alimentaron A2. La materia seca y las cenizas de ambos sólidos construyeron la transformación A1→A2. El N del estiércol fresco inicializó el N total en A1, A3 y B1, mientras que el N del precompostado y de los líquidos se conservó como contraste sin reinicializar las cadenas propagadas.",
            "La caracterización permanece identificada como PROVISIONAL M1–M2. Aunque M3 cuenta con trabajo experimental realizado y evidencia gravimétrica parcial, el paquete analítico todavía no está completo ni validado; por tanto, M3 no interviene en los datos, parámetros, ecuaciones o resultados presentados.",
        ],
    )
    table_2 = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {table_2} sintetiza la relación entre el punto de muestreo, las determinaciones, el laboratorio y la función metodológica, sin duplicar la matriz general por etapa ni trasladar al cuerpo las réplicas crudas.",
        ],
    )
    table_2 = add_dataframe(
        document,
        profile,
        counters,
        "Procedencia experimental, determinaciones y función metodológica de los materiales analizados.",
        experimental_body_table(),
        decimals=3,
    )

    document.add_heading("4.4 Fuentes y levantamiento del inventario", level=2)
    add_text(
        document,
        [
            "El Inventario de Ciclo de Vida se levantó mediante seis componentes complementarios: caracterización experimental; observaciones y registros operativos de la finca; datos previamente publicados cuando fueron necesarios; factores metodológicos oficiales o de literatura; supuestos explícitos; y cálculos, integraciones y transformaciones reproducibles.",
            "La procedencia y el tratamiento se registraron por separado. Se clasificaron como mediciones experimentales los resultados obtenidos específicamente de las muestras del TFG, incluidos los servicios analíticos de CIA y LASA. Las características verificadas presencialmente, como la potencia nominal indicada en la placa de la bomba, se clasificaron como observaciones directas.",
            "Los parámetros operativos sin mediciones instrumentales o registros documentales suficientes se obtuvieron mediante consultas presenciales con Saúl Brenes Gamboa, administrador y responsable académico de la lechería. Cuando fue necesario, él consultó al personal encargado de las operaciones habituales y comunicó posteriormente las estimaciones al investigador. Esta información se trató como comunicación primaria de campo con un informante clave, no como una entrevista formal ni como mediciones realizadas por Saúl o por los operarios. Sus valores aproximados representan el conocimiento operativo disponible y conservan la incertidumbre asociada con la ausencia de registros instrumentales.",
            "Los datos preexistentes de la misma lechería y los factores del IPCC, del Programa cooperativo de seguimiento y evaluación del transporte a larga distancia de contaminantes atmosféricos en Europa (EMEP) y la Agencia Europea de Medio Ambiente (EEA, por sus siglas en inglés), del IMN y de Environmental Footprint 3.1 se clasificaron como secundarios con subtipos que identifican su función. La eficiencia de la bomba de 0,80 y el consumo de diésel de 3 L/h se mantuvieron como supuestos de modelación: no fueron mediciones ni se atribuyeron al informante. En cambio, los 686,5 L/día de agua de lavado procedieron de Sánchez-Romero y Brenes-Gamboa (2026), y la potencia nominal de 1,5 kW se obtuvo de la placa del equipo.",
            f"La masa anual común de aproximadamente {results_source.fmt(methodology_context['flujo_referencia'], 1)} kg de estiércol fresco/año fue un resultado calculado y no un valor publicado directamente. Sánchez-Romero y Brenes-Gamboa (2026) aportaron la masa viva media de {results_source.fmt(methodology_context['peso_vivo_promedio'], 1)} kg/animal, una población media de {results_source.fmt(methodology_context['poblacion_media'], 0)} animales, una permanencia aproximada de {results_source.fmt(methodology_context['permanencia_sala'], 1)} h/día, {results_source.fmt(methodology_context['estiercol_recolectado_animal'], 1)} kg/animal recolectados durante las actividades evaluadas y {results_source.fmt(methodology_context['estiercol_recolectado_anual'], 1)} kg/año recolectados. El TFG adoptó separadamente el límite inferior de {results_source.fmt(100 * methodology_context['fraccion_generacion_diaria'], 0)} % de la masa viva por día del intervalo bibliográfico citado por esos autores. La generación diaria teórica por animal se prorrateó por la permanencia de {results_source.fmt(methodology_context['permanencia_sala'], 1)}/24 del día; la fracción recolectada se estimó al dividir la masa recolectada por animal entre ese depósito teórico, y la masa total anual depositada se obtuvo al dividir el total anual recolectado entre la fracción estimada. La precisión completa se conservó para los cálculos, mientras que el texto presenta una precisión acorde con los datos de entrada.",
            "La categoría terciaria se reservó para materiales de compilación o localización y no se asignó a ninguna entrada cuantitativa activa. Medido, observado, publicado, supuesto, calculado, integrado, propagado, factor metodológico y factor de caracterización describen el tratamiento del dato; no alteran por sí mismos su procedencia.",
        ],
    )
    provenance_table = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {provenance_table} resume seis macrofamilias de datos y su uso. El Apéndice B, Matriz detallada de procedencia de los datos del inventario, conserva las 15 familias, etapas, subtipos, fuentes concretas y tratamientos necesarios para la trazabilidad fina.",
        ],
    )
    provenance_table = add_dataframe(
        document,
        profile,
        counters,
        "Procedencia y tratamiento de las familias de datos del inventario.",
        methodology_source.provenance_summary(),
        decimals=2,
    )

    methodology_trace_table = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {methodology_trace_table} sintetiza la secuencia metodológica de cada etapa A1–B2. El Apéndice C, Matriz detallada de trazabilidad metodológica por etapa A1–B2, relaciona cada fenómeno con su ecuación vigente, dato de actividad, factor, procedencia, fuente y uso posterior.",
            "Esta vista conserva separadas la generación del inventario y la caracterización de impactos: una emisión elemental o un consumo se obtiene primero y, cuando corresponde, se vincula después con el factor de Environmental Footprint 3.1. La electricidad mantiene el resultado agregado del Instituto Meteorológico Nacional y no se presenta como un flujo elemental caracterizado.",
        ],
    )
    methodology_trace_table = add_dataframe(
        document,
        profile,
        counters,
        "Síntesis de la trazabilidad metodológica por etapa A1–B2.",
        methodology_source.methodological_summary(),
        decimals=2,
    )

    document.add_heading("4.5 Construcción de masas y bases experimentales", level=2)
    add_text(
        document,
        [
            "Las masas anuales de las seis etapas se construyeron a partir del estiércol fresco recolectado, la fracción recolectada respecto del depósito teórico en la sala de ordeño, el balance de la fracción remanente y el volumen anual de agua de lavado. El primer conjunto de relaciones define las masas de estiércol que ingresan a A1, A3 y B1; todas se expresan en kg/año.",
        ],
    )
    add_equation(
        document,
        counters,
        r"m_{\mathrm{A1}}=m_{\mathrm{recolectado}};\quad m_{\mathrm{B1}}=m_{\mathrm{depositado}}=\frac{m_{\mathrm{recolectado}}}{f_{\mathrm{recolectada}}};\quad m_{\mathrm{A3}}=m_{\mathrm{depositado}}-m_{\mathrm{recolectado}}",
        definitions=[
            (r"m_{\mathrm{A1}}", "es la masa anual de estiércol recolectado que ingresa a A1 (kg/año)"),
            (r"m_{\mathrm{recolectado}}", "es la masa anual recuperada por paleado (kg/año)"),
            (r"m_{\mathrm{B1}}", "es la masa anual de estiércol que ingresa a B1 (kg/año)"),
            (r"m_{\mathrm{depositado}}", "es la masa anual teóricamente depositada en la sala de ordeño (kg/año)"),
            (r"f_{\mathrm{recolectada}}", "es la fracción másica recuperada por paleado respecto del depósito teórico (kg/kg; adimensional)"),
            (r"m_{\mathrm{A3}}", "es la masa anual remanente que puede incorporarse a las aguas verdes (kg/año)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"m_{\mathrm{eq,A4}}=m_{\mathrm{A3}}+V_{\mathrm{agua}}\left(1\ \frac{\mathrm{kg}}{\mathrm{L}}\right);\quad m_{\mathrm{eq,B2}}=m_{\mathrm{B1}}+V_{\mathrm{agua}}\left(1\ \frac{\mathrm{kg}}{\mathrm{L}}\right)",
        "Las masas equivalentes de A4 y B2 expresan la mezcla física o dilución del estiércol con el agua de lavado. No crean N, no reinicializan N total ni nitrógeno amoniacal total (TAN, por sus siglas en inglés) y no constituyen la base de las ecuaciones nitrogenadas del suelo, que reciben las reservas propagadas desde A3 y B1.",
        definitions=[
            (r"m_{\mathrm{eq,A4}}", "es la masa equivalente anual de la mezcla aplicada en A4 (kg eq/año)"),
            (r"m_{\mathrm{eq,B2}}", "es la masa equivalente anual de la mezcla aplicada en B2 (kg eq/año)"),
            (r"m_{\mathrm{A3}}", "es la masa anual de estiércol incorporada a las aguas verdes (kg/año)"),
            (r"m_{\mathrm{B1}}", "es la masa anual de estiércol incorporada al purín (kg/año)"),
            (r"V_{\mathrm{agua}}", "es el volumen anual de agua de lavado (L/año)"),
            (r"1\ \mathrm{kg/L}", "es la equivalencia de masa adoptada para el agua"),
        ],
    )
    add_equation(
        document,
        counters,
        r"R_j=\frac{f_{\mathrm{MS,fresco},j}\,f_{\mathrm{cenizas,fresco},j}}{f_{\mathrm{MS,precompostado},j}\,f_{\mathrm{cenizas,precompostado},j}};\quad \overline R=\frac{1}{n}\sum_{j=1}^{n}R_j;\quad \widehat m_{\mathrm{A2}}=m_{\mathrm{A1}}\,\overline R",
        "La transformación húmeda A1→A2 se calculó primero en cada jornada elegible mediante R_j y luego se integró con igual peso temporal. Las fracciones de materia seca (MS) se expresan respecto de la masa húmeda y las fracciones de cenizas respecto de la materia seca; el acento circunflejo identifica que la masa húmeda de A2 fue inferida, no pesada a la salida de A1.",
        definitions=[
            (r"R_j", "es la razón de masa húmeda precompostada respecto de la masa húmeda fresca en la campaña elegible j (kg/kg; adimensional)"),
            (r"f_{\mathrm{MS,fresco},j}", "es la fracción de materia seca del estiércol fresco en la campaña j (kg MS/kg de muestra húmeda)"),
            (r"f_{\mathrm{cenizas,fresco},j}", "es la fracción de cenizas del estiércol fresco en la campaña j (kg de cenizas/kg MS)"),
            (r"f_{\mathrm{MS,precompostado},j}", "es la fracción de materia seca del precompostado en la campaña j (kg MS/kg de muestra húmeda)"),
            (r"f_{\mathrm{cenizas,precompostado},j}", "es la fracción de cenizas del precompostado en la campaña j (kg de cenizas/kg MS)"),
            (r"\overline R", "es la media con igual peso temporal de las razones de las n campañas elegibles (kg/kg; adimensional)"),
            (r"\widehat m_{\mathrm{A2}}", "es la masa húmeda anual inferida que ingresa a A2 (kg/año)"),
            (r"m_{\mathrm{A1}}", "es la masa húmeda anual de entrada a A1 (kg/año)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"f_{\mathrm{SV,húmeda}}=\left(\frac{SV_{\mathrm{base\ seca}}}{100}\right)\left(\frac{MS}{100}\right)",
        "Antes de estimar CH₄, el porcentaje de sólidos volátiles (SV) en base seca se convirtió a fracción de SV en base húmeda mediante la materia seca gravimétrica de la etapa.",
        definitions=[
            (r"f_{\mathrm{SV,húmeda}}", "es la fracción de sólidos volátiles en base húmeda (kg SV/kg de muestra húmeda; adimensional)"),
            (r"SV_{\mathrm{base\ seca}}", "es el contenido de sólidos volátiles expresado respecto de la materia seca (%)"),
            (r"MS", "es el contenido gravimétrico de materia seca respecto de la masa húmeda (%)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"N_{\mathrm{total,entrada}}=m_{\mathrm{fresca}}\,f_{\mathrm{N,húmeda}}",
        "En las fronteras frescas A1, A3 y B1, la masa anual de N total de entrada se obtuvo a partir de la masa fresca de estiércol —sin sumar el agua de lavado— y su fracción másica de N. Las mediciones intermedias se conservaron como referencias experimentales y no reinicializaron el balance.",
        definitions=[
            (r"N_{\mathrm{total,entrada}}", "es la masa anual de N total que ingresa a la frontera (kg N/año)"),
            (r"m_{\mathrm{fresca}}", "es la masa anual de estiércol fresco correspondiente (kg de estiércol/año)"),
            (r"f_{\mathrm{N,húmeda}}", "es la fracción másica de N en base húmeda (kg N/kg de estiércol; adimensional)"),
        ],
    )

    document.add_heading("4.6 Balance secuencial de nitrógeno y estimación de emisiones", level=2)
    add_text(
        document,
        [
            "El N total constituyó el balance físico principal y el nitrógeno amoniacal total (TAN, por sus siglas en inglés) una reserva subordinada sujeta a 0 ≤ TAN ≤ N total. El TAN se inicializó como 0,60 del N total únicamente en las fronteras de estiércol fresco y ambos componentes se propagaron entre etapas físicamente conectadas.",
            "En particular, A2 recibió el N total y el TAN remanentes de A1. La medición de N del precompostado se mantuvo como referencia de contraste experimental y no reinicializó estos flujos productivos.",
            "Las pérdidas explícitas de NH₃-N, NOx-N y N₂-N definidas por la guía conjunta del Programa cooperativo de seguimiento y evaluación del transporte a larga distancia de contaminantes atmosféricos en Europa (EMEP) y la Agencia Europea de Medio Ambiente (EEA, por sus siglas en inglés) redujeron el TAN y el N total. El N₂O-N directo y las pérdidas hídricas definidas por IPCC redujeron el N total una sola vez. El N₂O indirecto por volatilización se calculó con las especies explícitas NH₃-N y NOx-N; el NO₃⁻ se originó únicamente en rutas hídricas justificadas.",
            "El balance se aplicó de forma secuencial: A2 recibió el N total y la reserva residual de TAN a la salida de A1. Por ello, aplicar factores en ambas etapas no duplicó matemáticamente las reservas originales. FracGasMS permaneció exclusivamente como referencia de contraste y no generó otra volatilización ni alimentó EF4. Las duraciones específicas introducen incertidumbre de representatividad temporal y de transferencia de las aproximaciones, pero no justifican escalado lineal de los factores.",
            "A2: Lombricompostaje se representó mediante una arquitectura híbrida explícita y trazable: la categoría IPCC de compostaje en hileras pasivas se utilizó como aproximación para CH₄ y N₂O directo; Komakech et al. (2016), como aproximación experimental aprobada para NH₃; y EMEP/EEA de almacenamiento sólido, como aproximación metodológica aprobada provisionalmente para NO y N₂. La fracción de pérdida de N por lixiviación se estableció en cero para las condiciones operativas modeladas, sin cambiar el factor genérico de la categoría ni afirmar imposibilidad física universal. Las ecuaciones siguientes documentan el núcleo necesario para reproducir la lógica vigente.",
            "El contraste provisional se realizó sobre dos bases. Para A1 se comparó el N residual modelado después del precomposteo con una referencia derivada del N medido en el precompostado, convertido a base húmeda y multiplicado por la masa húmeda inferida de A2. Para A3 y B1 se comparó la concentración de N propagado, expresada sobre la mezcla anual teórica de estiércol y agua de lavado, con la concentración de N total medida en M2 para aguas verdes y purines, respectivamente.",
            "En los tres casos, la diferencia absoluta se calculó como estimación modelada menos referencia. La diferencia relativa utilizó la referencia como denominador y se expresó en porcentaje. La diferencia absoluta de A1 se expresó en kg N/año; en los líquidos se expresó en puntos porcentuales de N. Los cálculos conservaron la precisión interna y la presentación se redondeó a una decimal para masas y diferencias relativas, y a cuatro decimales para las concentraciones pequeñas y sus diferencias; estos cuatro decimales permiten distinguir las magnitudes comparadas, pero no representan mayor precisión analítica formal de las mediciones del CIA. Estas comparaciones examinan la plausibilidad del balance, pero no constituyen balances experimentales cerrados ni una validación experimental de los factores IPCC–EMEP/EEA.",
        ],
    )
    document.add_heading("4.6.1 Metano de las etapas de manejo", level=3)
    add_equation(
        document,
        counters,
        r"m_{\mathrm{CH_4}} = m_{\mathrm{manejada}} \times VS_{\mathrm{húmeda}} \times B_0 \times \rho_{\mathrm{CH_4}} \times \left(\frac{MCF}{100}\right) \times AWMS",
        "La emisión anual de CH₄ de cada etapa de manejo se estimó a partir de la masa húmeda tratada, su contenido de sólidos volátiles y los factores del IPCC aplicables.",
        definitions=[
            (r"m_{\mathrm{CH_4}}", "es la masa anual de metano emitida por la etapa (kg CH₄/año)"),
            (r"m_{\mathrm{manejada}}", "es la masa húmeda anual tratada en la etapa (kg/año)"),
            (r"VS_{\mathrm{húmeda}}", "es la fracción de sólidos volátiles en base húmeda calculada como en la ecuación (4) (kg SV/kg de muestra húmeda; adimensional)"),
            (r"B_0", "es la capacidad máxima de producción de metano (m³ CH₄/kg SV)"),
            (r"\rho_{\mathrm{CH_4}}", "es el factor de conversión de volumen a masa del IPCC, igual a 0,67 kg CH₄/m³ CH₄"),
            (r"MCF", "es el factor de conversión de metano expresado en porcentaje (%)"),
            (r"AWMS", "es la fracción de la corriente asignada al sistema de manejo de desechos animales (kg/kg; adimensional)"),
        ],
    )
    document.add_heading("4.6.2 Balance secuencial de N total y TAN", level=3)
    add_equation(
        document,
        counters,
        r"TAN_{\mathrm{fresco}} = 0{,}60 \times N_{\mathrm{total,fresco}}",
        "La reserva inicial de TAN se estableció como el 60 % del N total únicamente en las fronteras de estiércol fresco.",
        definitions=[
            (r"TAN_{\mathrm{fresco}}", "es la masa anual de nitrógeno amoniacal total en la frontera fresca (kg N/año)"),
            (r"N_{\mathrm{total,fresco}}", "es la masa anual de N total del estiércol fresco (kg N/año)"),
            (r"0{,}60", "es la fracción inicial de TAN respecto del N total (kg N/kg N; adimensional)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"N_{\mathrm{mineralizado}}=\left(N_{\mathrm{total,entrada}}-TAN_{\mathrm{entrada}}\right)f_{\mathrm{min}};\quad TAN_{\mathrm{disponible}}=TAN_{\mathrm{entrada}}+N_{\mathrm{mineralizado}}",
        "En A3 y B1, la mineralización se calculó sobre el N orgánico, definido como la diferencia entre N total y TAN de entrada, antes de estimar en paralelo las pérdidas EMEP/EEA sobre el TAN disponible.",
        definitions=[
            (r"N_{\mathrm{mineralizado}}", "es la masa anual de N orgánico que pasa a la reserva de TAN (kg N/año)"),
            (r"N_{\mathrm{total,entrada}}", "es la masa anual de N total que ingresa a la etapa (kg N/año)"),
            (r"TAN_{\mathrm{entrada}}", "es la masa anual de TAN que ingresa a la etapa (kg N/año)"),
            (r"f_{\mathrm{min}}", "es la fracción de N orgánico mineralizada (kg N mineralizado/kg N orgánico; adimensional)"),
            (r"TAN_{\mathrm{disponible}}", "es la masa anual de TAN disponible después de la mineralización (kg N/año)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"N_j = TAN_{\mathrm{disponible}} \times f_j,\quad j \in \{\mathrm{NH_3-N},\,\mathrm{NO-N},\,\mathrm{N_2-N}\}",
        "La expresión resume las rutas parametrizadas con factores EMEP/EEA. En A2, la masa de NH₃ se estima una sola vez con la aproximación experimental aprobada de Komakech et al. (2016), aplicada a la masa húmeda inferida de residuo orgánico que ingresa a la etapa, mientras NO-N y N₂-N conservan las aproximaciones para sólidos de EMEP/EEA aprobadas provisionalmente.",
        definitions=[
            (r"N_j", "es la pérdida anual de N por la ruta j (kg N/año)"),
            (r"TAN_{\mathrm{disponible}}", "es la reserva anual de TAN disponible definida en la ecuación (8) (kg N/año)"),
            (r"f_j", "es el factor de pérdida de la ruta j respecto del TAN disponible (kg N de la especie/kg TAN; adimensional)"),
            (r"j", "identifica las rutas expresadas como NH₃-N, NO-N o N₂-N"),
        ],
    )
    add_equation(
        document,
        counters,
        r"TAN_{\mathrm{salida}}=TAN_{\mathrm{disponible}}-N_{\mathrm{NH_3}}-N_{\mathrm{NO_x}}-N_{\mathrm{N_2}}",
        "El cierre de TAN descuenta conjuntamente las tres pérdidas calculadas en paralelo sobre la misma reserva disponible; la ecuación no representa una secuencia ficticia de bases decrecientes.",
        definitions=[
            (r"TAN_{\mathrm{salida}}", "es la masa anual de TAN que permanece a la salida de la etapa (kg N/año)"),
            (r"N_{\mathrm{NH_3}}", "es la pérdida anual expresada como NH₃-N (kg N/año)"),
            (r"N_{\mathrm{NO_x}}", "es la pérdida anual expresada como NOx-N (kg N/año)"),
            (r"N_{\mathrm{N_2}}", "es la pérdida anual expresada como N₂-N (kg N/año)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"m_{\mathrm{NH_3,A2}}=\left(\frac{\widehat m_{\mathrm{A2}}}{1000\ \mathrm{kg/Mg}}\right)\left(12{,}8\ \frac{\mathrm{g\ NH_3}}{\mathrm{Mg}}\right)\left(\frac{1\ \mathrm{kg}}{1000\ \mathrm{g}}\right);\quad N_{\mathrm{NH_3,A2}}=m_{\mathrm{NH_3,A2}}\frac{14}{17}",
        "Como excepción exclusiva de A2, Komakech et al. (2016) aporta 12,8 g NH₃ por Mg de entrada húmeda; la masa de NH₃ se convierte después a NH₃-N mediante 14/17. Esta relación no reinicializa N total ni TAN, y NO-N y N₂-N continúan calculándose con EMEP/EEA.",
        definitions=[
            (r"m_{\mathrm{NH_3,A2}}", "es la masa anual de NH₃ emitida en A2 (kg NH₃/año)"),
            (r"\widehat m_{\mathrm{A2}}", "es la masa húmeda anual inferida que ingresa a A2 (kg/año)"),
            (r"12{,}8\ \mathrm{g\ NH_3/Mg}", "es el factor experimental aplicado a la entrada húmeda de A2"),
            (r"N_{\mathrm{NH_3,A2}}", "es la emisión anual de A2 expresada como NH₃-N (kg N/año)"),
            (r"\frac{14}{17}", "es la razón estequiométrica de masa de N por masa de NH₃ (kg N/kg NH₃)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"N_{\mathrm{N_2O-N,directo}} = N_{\mathrm{total,entrada}} \times EF_3",
        "El N₂O-N directo de las etapas de manejo se estimó con EF₃ sobre el N total de entrada.",
        definitions=[
            (r"N_{\mathrm{N_2O-N,directo}}", "es la emisión anual directa expresada como N₂O-N (kg N/año)"),
            (r"N_{\mathrm{total,entrada}}", "es la masa anual de N total que ingresa a la etapa (kg N/año)"),
            (r"EF_3", "es el factor de emisión directa del sistema de manejo (kg N₂O-N/kg N de entrada; adimensional en el balance másico de N)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"m_{\mathrm{N_2O,directo}} = N_{\mathrm{N_2O-N,directo}} \times \frac{44}{28}",
        "La masa de N₂O-N directo se convirtió a masa molecular de N₂O mediante la razón 44/28.",
        definitions=[
            (r"m_{\mathrm{N_2O,directo}}", "es la emisión anual directa de N₂O (kg N₂O/año)"),
            (r"N_{\mathrm{N_2O-N,directo}}", "es la emisión anual directa expresada como N₂O-N (kg N/año)"),
            (r"\frac{44}{28}", "es la razón de masa molecular de N₂O respecto del N contenido como N₂O-N (kg N₂O/kg N)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"N_{\mathrm{total,salida}} = N_{\mathrm{total,entrada}} - N_{\mathrm{NH_3}} - N_{\mathrm{NO_x}} - N_{\mathrm{N_2}} - N_{\mathrm{N_2O-N,directo}} - N_{\mathrm{pérdida,hídrica}}",
        "Esta identidad expresa el cierre secuencial de N total en las etapas de manejo; cada pérdida física se descuenta una sola vez.",
        definitions=[
            (r"N_{\mathrm{total,salida}}", "es la masa anual de N total que permanece a la salida de la etapa (kg N/año)"),
            (r"N_{\mathrm{total,entrada}}", "es la masa anual de N total que ingresa a la etapa (kg N/año)"),
            (r"N_{\mathrm{NH_3}}", "es la pérdida anual como NH₃-N (kg N/año)"),
            (r"N_{\mathrm{NO_x}}", "es la pérdida anual como NOx-N (kg N/año)"),
            (r"N_{\mathrm{N_2}}", "es la pérdida anual como N₂-N (kg N/año)"),
            (r"N_{\mathrm{N_2O-N,directo}}", "es la pérdida anual directa como N₂O-N (kg N/año)"),
            (r"N_{\mathrm{pérdida,hídrica}}", "es la pérdida anual de N por la ruta hídrica correspondiente (kg N/año)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"N_{\mathrm{precursor,vol}} = N_{\mathrm{NH_3}} + N_{\mathrm{NO_x}}",
        "Las especies explícitas NH₃-N y NOx-N se sumaron para definir el precursor volatilizado que alimenta EF₄; FracGasMS permaneció solo como referencia de contraste.",
        definitions=[
            (r"N_{\mathrm{precursor,vol}}", "es la masa anual de N volatilizado que actúa como precursor de N₂O indirecto (kg N/año)"),
            (r"N_{\mathrm{NH_3}}", "es la pérdida anual como NH₃-N (kg N/año)"),
            (r"N_{\mathrm{NO_x}}", "es la pérdida anual como NOx-N (kg N/año)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"m_{\mathrm{N_2O,ind,vol}} = N_{\mathrm{precursor,vol}} \times EF_4 \times \frac{44}{28}",
        "El N₂O indirecto por volatilización se obtuvo aplicando EF₄ al N precursor y convirtiendo N₂O-N a N₂O.",
        definitions=[
            (r"m_{\mathrm{N_2O,ind,vol}}", "es la emisión anual indirecta de N₂O por volatilización (kg N₂O/año)"),
            (r"N_{\mathrm{precursor,vol}}", "es la masa anual de N precursor volatilizado (kg N/año)"),
            (r"EF_4", "es el factor de emisión indirecta por volatilización (kg N₂O-N/kg N volatilizado; adimensional en el balance másico de N)"),
            (r"\frac{44}{28}", "convierte la masa de N₂O-N a masa molecular de N₂O (kg N₂O/kg N)"),
        ],
    )
    document.add_heading("4.6.3 Rutas de N hacia el suelo y aplicación", level=3)
    add_text(
        document,
        [
            "A4 y B2 recibieron el N total y el TAN propagados desde sus etapas de almacenamiento. La volatilización de NH₃ se estimó sobre el TAN aplicado; el NOx, expresado como NO₂, se estimó sobre el N aplicado y se convirtió a masa de N. El N₂O directo y la lixiviación o escorrentía conservaron como base el N de estiércol aplicado.",
        ],
    )
    add_equation(
        document,
        counters,
        r"N_{\mathrm{drenaje,A1}} = N_{\mathrm{total,A1}} \times FracLeachMS_{\mathrm{A1}}",
        "El drenaje de A1 se trata como entrada de N al suelo y no como una masa de NO₃⁻ directa.",
        definitions=[
            (r"N_{\mathrm{drenaje,A1}}", "es la masa anual de N transferida desde A1 por la ruta hídrica (kg N/año)"),
            (r"N_{\mathrm{total,A1}}", "es la masa anual de N total que ingresa a A1 (kg N/año)"),
            (r"FracLeachMS_{\mathrm{A1}}", "es la fracción de N transferida por lixiviación o escorrentía en A1 (kg N/kg N de entrada; adimensional)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"N_{\mathrm{NH_3,aplic}} = TAN_{\mathrm{aplicado}} \times f_{\mathrm{NH_3}};\quad N_{\mathrm{NO_x,aplic}} = \left(N_{\mathrm{aplicado}} \times f_{\mathrm{NO_2}}\right) \times \frac{14}{46}",
        "En las aplicaciones al suelo, NH₃-N se estimó sobre el TAN propagado, mientras NOx-N se obtuvo sobre el N aplicado y se convirtió desde NO₂ mediante 14/46.",
        definitions=[
            (r"N_{\mathrm{NH_3,aplic}}", "es la pérdida anual por aplicación expresada como NH₃-N (kg N/año)"),
            (r"TAN_{\mathrm{aplicado}}", "es la masa anual de TAN aplicada al suelo (kg N/año)"),
            (r"f_{\mathrm{NH_3}}", "es el factor de volatilización por aplicación (kg NH₃-N/kg TAN; adimensional)"),
            (r"N_{\mathrm{NO_x,aplic}}", "es la pérdida anual por aplicación expresada como NOx-N (kg N/año)"),
            (r"N_{\mathrm{aplicado}}", "es la masa anual de N de estiércol aplicada al suelo (kg N/año)"),
            (r"f_{\mathrm{NO_2}}", "es el factor de emisión expresado como masa de NO₂ por masa de N aplicada (kg NO₂/kg N)"),
            (r"\frac{14}{46}", "es la razón estequiométrica que convierte NO₂ a masa de N (kg N/kg NO₂)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"m_{\mathrm{N_2O,directo,suelo}} = N_{\mathrm{aplicado}} \times EF_1 \times \frac{44}{28}",
        "El N₂O directo del suelo se estimó con EF₁ sobre el N propagado y aplicado, no sobre la masa equivalente de la mezcla.",
        definitions=[
            (r"m_{\mathrm{N_2O,directo,suelo}}", "es la emisión anual directa de N₂O del suelo (kg N₂O/año)"),
            (r"N_{\mathrm{aplicado}}", "es la masa anual de N de estiércol aplicada al suelo (kg N/año)"),
            (r"EF_1", "es el factor de emisión directa de N del suelo (kg N₂O-N/kg N aplicado; adimensional en el balance másico de N)"),
            (r"\frac{44}{28}", "convierte la masa de N₂O-N a masa molecular de N₂O (kg N₂O/kg N)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"N_{\mathrm{lix,esc}} = N_{\mathrm{entrada,suelo}} \times FracLEACH_{\mathrm{suelo}}",
        "El N lixiviado o escurrido se estimó únicamente en las rutas hídricas justificadas a partir del N que ingresa al suelo.",
        definitions=[
            (r"N_{\mathrm{lix,esc}}", "es la masa anual de N perdida por lixiviación o escorrentía (kg N/año)"),
            (r"N_{\mathrm{entrada,suelo}}", "es la masa anual de N que ingresa al suelo por la ruta correspondiente (kg N/año)"),
            (r"FracLEACH_{\mathrm{suelo}}", "es la fracción de N perdida por lixiviación o escorrentía (kg N/kg N de entrada; adimensional)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"m_{\mathrm{NO_3^-}} = N_{\mathrm{lix,esc}} \times \frac{62}{14}",
        "La masa de N lixiviado o escurrido se expresó como NO₃⁻ mediante la razón estequiométrica 62/14.",
        definitions=[
            (r"m_{\mathrm{NO_3^-}}", "es la masa anual equivalente de nitrato asociada con la pérdida hídrica (kg NO₃⁻/año)"),
            (r"N_{\mathrm{lix,esc}}", "es la masa anual de N lixiviado o escurrido (kg N/año)"),
            (r"\frac{62}{14}", "es la razón de masa molecular de NO₃⁻ respecto del N contenido (kg NO₃⁻/kg N)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"m_{\mathrm{N_2O,ind,lix}} = N_{\mathrm{lix,esc}} \times EF_5 \times \frac{44}{28}",
        "El N₂O indirecto de la ruta hídrica se calculó con EF₅ y la conversión de N₂O-N a N₂O.",
        definitions=[
            (r"m_{\mathrm{N_2O,ind,lix}}", "es la emisión anual indirecta de N₂O por lixiviación o escorrentía (kg N₂O/año)"),
            (r"N_{\mathrm{lix,esc}}", "es la masa anual de N lixiviado o escurrido (kg N/año)"),
            (r"EF_5", "es el factor de emisión indirecta de la ruta hídrica (kg N₂O-N/kg N lixiviado o escurrido; adimensional en el balance másico de N)"),
            (r"\frac{44}{28}", "convierte la masa de N₂O-N a masa molecular de N₂O (kg N₂O/kg N)"),
        ],
    )

    document.add_heading("4.7 Recursos operativos y evaluación de impactos", level=2)
    add_text(
        document,
        [
            "El método de Huella Ambiental 3.1 (EF 3.1, por sus siglas en inglés), desarrollado por la Comisión Europea y su Centro Común de Investigación (JRC, por sus siglas en inglés), se aplicó a las emisiones directas. El cambio climático se expresó en kg CO₂-eq, la eutrofización terrestre en mol N-eq y la eutrofización marina en kg N-eq; las categorías se interpretaron por separado.",
            "La electricidad de la bomba se evaluó con el factor agregado de consumo del IMN para 2025 como aproximación temporal del patrón observado en 2026. La combustión de diésel se representó mediante masas físicas de CO₂ fósil, CH₄ fósil y N₂O obtenidas con factores IMN y caracterizadas con EF 3.1. No se incorporaron cadenas completas de fondo.",
            "Los factores, la asignación de sistemas y los consumos operativos se aplicaron de forma consistente con la definición del inventario y con las funciones metodológicas descritas para el IPCC, EMEP/EEA, EF 3.1 y el IMN.",
            "En A3/B1, el MCF de 38 % se mantuvo como aproximación conservadora del IPCC de la categoría tabulada de un mes para clima tropical húmedo. No corresponde a una medición específica del MCF para la residencia operativa de tres días y no se escaló como 38 % × 3/30. La mineralización EMEP del 10 % tampoco se escaló por tres días. El tiempo físico de operación, el intervalo específico de preparación de las muestras y la duración tabulada de la aproximación metodológica se trataron como conceptos distintos.",
            "El B₀ de 0,24 m³ CH₄/kg SV se mantuvo como valor por defecto del IPCC para ganado lechero de alta productividad en otras regiones. La evidencia histórica del mismo Módulo Lechero publicada por Conejo-Morales y WingChing-Jones (2020) respalda esa clasificación, pero no constituye una medición local de B₀ ni demuestra la productividad actual de 2026. El valor por defecto de baja productividad no sustituyó el valor central aprobado; la dependencia de B₀ respecto de la especie y la dieta permanece como incertidumbre paramétrica.",
        ],
    )
    add_equation(
        document,
        counters,
        r"E=\left(\frac{P_{\mathrm{mec}}}{\eta}\right)\left(\frac{365}{d_{\mathrm{ciclo}}}\right)n_{\mathrm{lavados}}\left(\frac{t_{\mathrm{lavado}}}{60}\right);\quad CC_{\mathrm{electricidad}}=E\,FE_{\mathrm{IMN,elec}}",
        "El consumo anual de electricidad E, en kWh/año, combina potencia mecánica, eficiencia, frecuencia y duración del lavado. Su contribución climática se obtiene con el factor agregado de consumo del IMN y no vuelve a caracterizarse como flujo elemental de EF 3.1.",
        definitions=[
            (r"E", "es el consumo anual de electricidad (kWh/año)"),
            (r"P_{\mathrm{mec}}", "es la potencia mecánica nominal de la bomba (kW)"),
            (r"\eta", "es la eficiencia de conversión de potencia de la bomba (kW mecánico/kW eléctrico; adimensional)"),
            (r"d_{\mathrm{ciclo}}", "es la duración del ciclo operativo entre vaciados (días/ciclo)"),
            (r"n_{\mathrm{lavados}}", "es el número de lavados efectuados por ciclo (lavados/ciclo)"),
            (r"t_{\mathrm{lavado}}", "es la duración de cada lavado (min/lavado)"),
            (r"CC_{\mathrm{electricidad}}", "es la contribución climática anual del consumo eléctrico (kg CO₂-eq/año)"),
            (r"FE_{\mathrm{IMN,elec}}", "es el factor agregado de emisión eléctrica del IMN (kg CO₂-eq/kWh)"),
        ],
    )
    add_equation(
        document,
        counters,
        r"V_{\mathrm{diésel}}=\left(\frac{365}{d_{\mathrm{ciclo}}}\right)\left(\frac{t_{\mathrm{operación}}}{60}\right)q_{\mathrm{diésel}};\quad m_i=V_{\mathrm{diésel}}FE_{\mathrm{IMN},i}k_i,\quad k_i=1\ \mathrm{para\ kg/L},\ k_i=10^{-3}\ \mathrm{para\ g/L}",
        "El volumen anual de diésel V_diésel, en L/año, se obtiene de la frecuencia, duración y consumo horario. Los factores IMN producen masas físicas de CO₂ fósil, CH₄ fósil y N₂O; k_i hace explícita la conversión de g a kg cuando corresponde, y esas masas se caracterizan después con EF 3.1.",
        definitions=[
            (r"V_{\mathrm{diésel}}", "es el volumen anual de diésel consumido (L/año)"),
            (r"d_{\mathrm{ciclo}}", "es la duración del ciclo operativo entre vaciados (días/ciclo)"),
            (r"t_{\mathrm{operación}}", "es la duración de operación del tractor en cada ciclo (min/ciclo)"),
            (r"q_{\mathrm{diésel}}", "es el consumo horario de diésel del tractor (L/h)"),
            (r"m_i", "es la masa anual emitida del compuesto i (kg del compuesto/año)"),
            (r"FE_{\mathrm{IMN},i}", "es el factor físico del IMN para el compuesto i, expresado en kg/L o g/L según la fuente"),
            (r"k_i", "es el coeficiente de conversión: 1 cuando el factor está en kg/L y 10⁻³ kg/g cuando está en g/L"),
            (r"i", "identifica CO₂ fósil, CH₄ fósil o N₂O"),
        ],
    )
    add_equation(
        document,
        counters,
        r"I_c = \sum_i \left(m_i \times CF_{i,c}\right)",
        "Los indicadores ambientales se obtuvieron sumando, para cada categoría, los flujos elementales multiplicados por sus factores de caracterización EF 3.1.",
        definitions=[
            (r"I_c", "es el indicador de impacto de la categoría c, expresado en la unidad equivalente propia de la categoría por año"),
            (r"m_i", "es la masa anual del flujo elemental i (kg del flujo/año)"),
            (r"CF_{i,c}", "es el factor de caracterización del flujo i en la categoría c (unidad equivalente de c/kg del flujo)"),
            (r"i", "identifica el flujo elemental caracterizado"),
            (r"c", "identifica cambio climático, eutrofización terrestre o eutrofización marina"),
        ],
    )
    add_equation(
        document,
        counters,
        r"CC_{\mathrm{total}} = CC_{\mathrm{manejo}} + CC_{\mathrm{electricidad}} + CC_{\mathrm{diésel}}",
        "El cambio climático total suma una sola vez las contribuciones del manejo, la electricidad agregada y las emisiones físicas del diésel caracterizadas con EF 3.1.",
        definitions=[
            (r"CC_{\mathrm{total}}", "es el indicador anual total de cambio climático (kg CO₂-eq/año)"),
            (r"CC_{\mathrm{manejo}}", "es la contribución anual de las emisiones del manejo del estiércol (kg CO₂-eq/año)"),
            (r"CC_{\mathrm{electricidad}}", "es la contribución climática anual del consumo eléctrico (kg CO₂-eq/año)"),
            (r"CC_{\mathrm{diésel}}", "es la contribución climática anual de las emisiones físicas del diésel (kg CO₂-eq/año)"),
        ],
    )
    factor_table = methodology_source.characterization_factors()
    table_3 = counters.table + 1
    figure_1 = counters.figure + 1
    add_text(
        document,
        [
            f"La Tabla {table_3} documenta los factores visibles principales y la Figura {figure_1} muestra la escala operacional de los flujos. La fuente del Instituto Meteorológico Nacional se identifica por su portada como 16.ª edición de 2026; sin embargo, los encabezados de las páginas interiores 2–10 indican 15.ª edición de 2025. Esta discrepancia editorial se conserva de forma explícita y no modifica los factores seleccionados.",
        ],
    )
    table_3 = add_dataframe(
        document,
        profile,
        counters,
        "Factores de emisión IMN y caracterización EF 3.1.",
        factor_table,
        decimals=4,
    )
    add_table_note(
        document,
        "La identificación bibliográfica principal sigue la portada del documento del IMN (16.ª edición, 2026); la identificación interior divergente (15.ª edición, 2025) se informa para permitir la verificación de las páginas citadas. Los valores y sus unidades permanecen sin cambios.",
    )
    figure_1 = add_figure(
        document,
        counters,
        "fig_04_flujos_masa_equivalente_total.png",
        "Masa equivalente total por etapa y escenario.",
    )

    document.add_heading("4.8 Verificación independiente de la caracterización", level=2)
    add_text(
        document,
        [
            "La verificación independiente tuvo como propósito el aseguramiento y control de la calidad de la caracterización EF 3.1 implementada en Python. Python permaneció como fuente de verdad del inventario, la estimación de emisiones, la caracterización, la agregación, la normalización y los resultados canónicos. SimaPro no se utilizó para construir el inventario ni para sustituir esos cálculos.",
            "La sesión se efectuó el 7 de octubre de 2026 con SimaPro 10.4.0.0 Educational, instalación UCR 004, en el proyecto local MATEO_TFG_TESTING y con el método Environmental Footprint 3.1 (adapted) V1.05. Se inspeccionaron directamente las nueve combinaciones activas de flujo, compartimento y categoría. Además, se ejecutaron de extremo a extremo cinco procesos unitarios de 1 kg para N₂O, CH₄ biogénico, NH₃, NOx y NO₃⁻. Los factores de CO₂ fósil y CH₄ fósil se inspeccionaron directamente, pero no se ejecutaron procesos unitarios independientes para esos dos flujos.",
            "Después de los casos unitarios se compararon por escenario los subtotales de cambio climático, eutrofización marina y eutrofización terrestre obtenidos con las mismas cantidades elementales. La diferencia se definió como el resultado SimaPro menos el resultado Python y, cuando el resultado Python era distinto de cero, la diferencia relativa se calculó respecto de este. La clasificación A identificó identidad o concordancia dentro de la precisión mostrada; B, diferencias explicables por precisión o redondeo; y C–H reservaron, respectivamente, diferencias de versión o configuración, identidad del flujo, compartimento, unidad o conversión, ausencia de correspondencia verificable y discrepancia no resuelta.",
            "La comprobación excluyó la contribución eléctrica agregada del IMN, los procesos de fondo y la normalización respecto de la unidad funcional dentro de SimaPro. Tampoco reconstruyó las etapas A1–A4 y B1–B2 como procesos del programa. Por ello, el valor climático comparado corresponde exclusivamente al subtotal caracterizable con EF 3.1: incluye los flujos elementales del manejo y las emisiones fósiles del diésel, pero no el total climático publicado por el ACV, que incorpora además la electricidad IMN. Todo el ejercicio conserva carácter PROVISIONAL M1–M2.",
        ],
    )

    document.add_heading("4.9 Evaluación determinística de sensibilidad", level=2)
    add_text(
        document,
        [
            "La interpretación incorporó una evaluación determinística de sensibilidad de un factor a la vez, conforme a los requisitos de interpretación y comprobación de sensibilidad de ISO 14044:2006 y a las recomendaciones de la sección 9.3.3 del manual del Sistema Internacional de Datos de Referencia sobre Ciclo de Vida (ILCD, por sus siglas en inglés) (European Commission, 2010). El procedimiento conservó la unidad funcional, los balances de masa, el balance secuencial de N total y nitrógeno amoniacal total, los factores de caracterización EF 3.1 y los consumos operativos.",
            "El factor de conversión de metano del almacenamiento líquido se aplicó simultáneamente a A3: Almacenamiento de aguas verdes y B1: Almacenamiento de purines. Se conservó 38 % como referencia y se examinó el dominio matemático de 0–100 % para localizar, si existía, una inversión de la comparación climática. Este dominio cumple una función exploratoria: sus valores no son mediciones, estimaciones validadas para tres días ni resultados de un escalado temporal lineal del valor mensual del IPCC.",
            "El potencial máximo de producción de metano se evaluó en 0,204, 0,240 y 0,276 m³ CH₄/kg SV. Los extremos corresponden a ±15 % respecto del valor central de 0,24 m³ CH₄/kg SV, de acuerdo con la incertidumbre indicada en la tabla 10.16A del Refinamiento 2019 del IPCC. Cada variación se aplicó conjuntamente a A1, A2, A3 y B1, que son las etapas que consumen B₀.",
            "Para cada caso se recalcularon los impactos por etapa y escenario en las tres categorías vigentes, la diferencia B menos A, la variación respecto del caso de referencia y la estabilidad de la clasificación. El caso central se contrastó numéricamente con los resultados oficiales y la ejecución verificó que los insumos y resultados canónicos permanecieran sin cambios.",
        ],
    )

    document.add_heading("4.10 Supuestos, consistencia y limitaciones", level=2)
    add_text(
        document,
        [
            "Los supuestos dominantes incluyen la equivalencia entre litro de agua y kilogramo equivalente, la extrapolación anual de las operaciones, la generación teórica de estiércol durante la permanencia en sala, la conservación de cenizas, la asignación de sistemas de manejo y sus factores, la relación TAN/N inicial y la representación del almacenamiento líquido mediante un MCF de 38 %.",
            "La consistencia se controló mediante balances de masa y nitrógeno, normalización común, trazabilidad entre integración experimental y parámetros activos, sumas por etapa y escenario, y comprobaciones de dirección, signo, unidad, dominancia y redondeo de las comparaciones narrativas.",
            "Las limitaciones principales son la representatividad temporal de M1–M2, la ausencia de una medición directa del MCF para aproximadamente tres días de residencia y la incertidumbre documentada para los factores de conversión de metano de la guía IPCC (VanderZaag, 2018), la transferibilidad de Komakech, la representatividad de las categorías IPCC y del factor EMEP de N₂ en A2, la masa húmeda inferida de A2 y la ausencia de un balance cerrado de agua y sólidos. Estas fuentes de incertidumbre delimitan la interpretación de los resultados provisionales M1–M2.",
        ],
    )

    add_chapter(document, "5. Resultados provisionales M1–M2")
    add_text(
        document,
        [
            "Todos los resultados de este capítulo corresponden a la integración PROVISIONAL M1–M2. No constituyen una caracterización definitiva ni anticipan los resultados de M3.",
        ],
    )
    document.add_heading("5.1 Caracterización y flujos del inventario", level=2)
    characterization = results_source.characterization_summary()
    characterization_index = characterization.set_index("Tipo de muestra")
    fresh = characterization_index.loc["Estiércol fresco"]
    precomposted = characterization_index.loc["Estiércol precompostado"]
    add_text(
        document,
        [
            f"El estiércol fresco presentó {results_source.fmt(fresh['Humedad (%)'], 2)} % de humedad y {results_source.fmt(fresh['Materia seca (%)'], 2)} % de materia seca. El material precompostado presentó {results_source.fmt(precomposted['Humedad (%)'], 2)} % de humedad y {results_source.fmt(precomposted['Materia seca (%)'], 2)} % de materia seca.",
            "La distribución de flujos mantuvo el mismo flujo anual de referencia para ambos escenarios. La ruta A separó la fracción sólida recolectada de la fracción incorporada a las aguas verdes; la ruta B condujo el flujo completo al almacenamiento y posterior aplicación de purines.",
        ],
    )
    mass_table_number = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {mass_table_number} presenta la masa húmeda o equivalente gestionada en cada etapa. En A4 y B2, la masa equivalente integra el agua de lavado con la fracción de estiércol correspondiente; no constituye la base para inicializar N total.",
        ],
    )
    mass_table_number = add_dataframe(
        document,
        profile,
        counters,
        "Masas anuales gestionadas por etapa.",
        inventory_mass_table(),
        column_formats={
            "Masa gestionada (kg eq/año)": NumberFormat(
                decimal_places=1, scientific_below=None
            )
        },
    )
    figure_2 = counters.figure + 1
    add_text(document, [f"La Figura {figure_2} presenta la caracterización gravimétrica provisional."])
    figure_2 = add_figure(
        document,
        counters,
        "fig_01_caracterizacion_humedad_materia_seca.png",
        "Humedad y materia seca promedio por tipo de muestra.",
    )

    document.add_heading(
        "5.1.1 Contraste provisional del nitrógeno experimental con el balance modelado",
        level=3,
    )
    nitrogen_table_number = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {nitrogen_table_number} compara las referencias experimentales o derivadas con las estimaciones del balance secuencial. Una diferencia positiva indica que el modelo supera la referencia, una negativa indica que es inferior y cero señala que no hay diferencia visible con el redondeo adoptado.",
        ],
    )
    nitrogen_table_number = add_dataframe(
        document,
        profile,
        counters,
        "Contraste provisional del N experimental con el balance modelado.",
        nitrogen_contrast_table(nitrogen_context),
        decimals=9,
        font_size_pt=8.5,
        column_widths_inches=[1.25, 1.35, 1.15, 1.55, 0.95],
        body_alignment=WD_ALIGN_PARAGRAPH.LEFT,
    )
    add_table_note(
        document,
        "La referencia de A1 es una masa de N derivada del análisis del precompostado y de la masa húmeda inferida de A2; no fue observada directamente. Para aguas verdes y purines, las referencias son concentraciones medidas en M2 y las concentraciones modeladas usan mezclas anuales teóricas, no descargas medidas. Las diferencias se calcularon con la precisión interna antes del redondeo visible; los cuatro decimales de las concentraciones permiten distinguir valores menores que 0,01 % N y no expresan mayor precisión analítica formal. Las diferencias no validan experimentalmente los factores IPCC–EMEP/EEA ni identifican una ruta específica de pérdida de N.",
    )
    add_text(
        document,
        nitrogen_results_paragraphs(nitrogen_context),
    )

    document.add_heading("5.2 Emisiones estimadas", level=2)
    emissions = results_source.emissions_summary()
    table_4 = counters.table + 1
    figure_3 = counters.figure + 1
    add_text(
        document,
        [
            f"La Tabla {table_4} resume las emisiones del manejo y la Figura {figure_3} muestra la distribución de CH₄. Las contribuciones operativas de electricidad y diésel se incorporaron en el indicador de cambio climático, manteniendo separada su trazabilidad. El Apéndice E presenta las rutas de N₂O directo e indirecto, NH₃, NOx y NO₃⁻ por etapa sin duplicar el inventario completo.",
            f"La combustión de {fixed(resource_context['diesel_l'], 1)} L/año de diésel produjo {significant(resource_context['diesel_co2'], 4)} kg/año de CO₂ fósil, {significant(resource_context['diesel_ch4'], 4)} kg/año de CH₄ fósil y {significant(resource_context['diesel_n2o'], 4)} kg/año de N₂O en cada escenario. Estas masas se caracterizaron después con EF 3.1 y permanecen separadas de las emisiones del manejo resumidas en la Tabla {table_4}.",
        ],
    )
    table_4 = add_dataframe(
        document,
        profile,
        counters,
        "Emisiones anuales del manejo por escenario y sustancia.",
        emissions,
        decimals=4,
    )
    add_table_note(
        document,
        "El valor 0 de CO₂ expresa que esta tabla resume las emisiones del manejo del estiércol y que esa ruta no incorpora CO₂ dentro del inventario aprobado; no representa ausencia de información. El CO₂ fósil de la combustión del diésel se cuantifica por separado y se incorpora al indicador de cambio climático, sin añadir CO₂ biogénico.",
    )
    figure_3 = add_figure(
        document,
        counters,
        "fig_06_emisiones_ch4.png",
        "Emisiones anuales de CH₄ por etapa y escenario.",
    )

    document.add_heading("5.3 Impactos por etapa y por escenario", level=2)
    stage_impacts = results_source.impact_stage_summary()
    if {"Escenario", "Etapa", "Nombre de etapa"} <= set(stage_impacts.columns):
        stage_codes = stage_impacts["Escenario"].astype(str) + stage_impacts["Etapa"].astype(int).astype(str)
        stage_names = stage_impacts["Nombre de etapa"].astype(str).str.replace(
            r"^Etapa\s+\d+:\s*", "", regex=True
        )
        stage_impacts.insert(1, "Etapa del sistema", stage_codes + ": " + stage_names)
        stage_impacts = stage_impacts.drop(columns=["Etapa", "Nombre de etapa"])
    table_5 = counters.table + 1
    figure_4 = counters.figure + 1
    figure_5 = counters.figure + 2
    add_text(
        document,
        [
            f"La Tabla {table_5} presenta los impactos por etapa. En el Escenario A, {result_context['cg_dominant_a_name']} aportó {fixed(result_context['cg_dominant_a_percentage'], 1)} % del cambio climático; en el Escenario B, {result_context['cg_dominant_b_name']} aportó {fixed(result_context['cg_dominant_b_percentage'], 1)} %. Las Figuras {figure_4} y {figure_5} muestran la distribución por etapa de cambio climático y eutrofización terrestre.",
        ],
    )
    table_5 = add_dataframe(
        document,
        profile,
        counters,
        "Impactos ambientales por etapa.",
        stage_impacts,
        decimals=4,
    )
    figure_4 = add_figure(
        document,
        counters,
        "fig_11_impactos_cambio_climatico_etapa.png",
        "Cambio climático total por etapa y escenario.",
    )
    figure_5 = add_figure(
        document,
        counters,
        "fig_12_impactos_eutrofizacion_terrestre_etapa.png",
        "Eutrofización terrestre EF 3.1 por etapa y escenario.",
    )
    document.add_heading("5.3.1 Resultados totales y comparación entre escenarios", level=3)
    totals = results_source.total_impact_summary()
    table_6 = counters.table + 1
    table_resources = counters.table + 2
    table_7 = counters.table + 3
    table_8 = counters.table + 4
    figure_6 = counters.figure + 1
    add_text(
        document,
        [
            f"La Tabla {table_6} presenta la magnitud anual y la Tabla {table_resources} separa el cambio climático del manejo, la electricidad y el diésel. La Tabla {table_7} muestra los indicadores por unidad funcional. La Tabla {table_8} y la Figura {figure_6} presentan la comparación entre escenarios bajo la misma base funcional.",
        ],
    )
    table_6 = add_dataframe(
        document,
        profile,
        counters,
        "Impactos ambientales anuales por escenario.",
        totals.iloc[:, :4],
        decimals=4,
    )
    table_resources = add_dataframe(
        document,
        profile,
        counters,
        "Contribuciones al cambio climático del manejo y los recursos operativos.",
        climate_contribution_table(),
        decimals=4,
    )
    normalized_totals = totals[[totals.columns[0], *totals.columns[4:]]].copy()
    normalized_totals = normalized_totals.rename(
        columns={
            totals.columns[4]: "Cambio climático (kg CO₂-eq/kg)",
            totals.columns[5]: "Eutrofización terrestre (mol N-eq/kg)",
            totals.columns[6]: "Eutrofización marina (kg N-eq/kg)",
        }
    )
    table_7 = add_dataframe(
        document,
        profile,
        counters,
        "Impactos ambientales normalizados por kilogramo de estiércol fresco manejado.",
        normalized_totals,
        decimals=4,
    )
    comparisons = results_source.comparison_summary()
    table_8 = add_dataframe(
        document,
        profile,
        counters,
        "Comparación de impactos ambientales entre escenarios.",
        comparisons,
        decimals=4,
        column_formats={
            "Diferencia porcentual B respecto a A": NumberFormat(
                decimal_places=1, scientific_below=None
            )
        },
    )
    figure_6 = add_figure(
        document,
        counters,
        "fig_17_comparacion_diferencia_porcentual.png",
        "Diferencia porcentual del Escenario B respecto al Escenario A por categoría de impacto.",
    )

    document.add_heading("5.4 Contraste bibliográfico de A2", level=2)
    benchmark = results_source.a2_benchmark_summary()
    table_9 = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {table_9} contrasta las estimaciones oficiales de A2: Lombricompostaje con Jjagwe et al. (2019) sobre una base material armonizada. El contraste apoya la interpretación, pero no sustituye el inventario oficial ni constituye una validación formal del modelo.",
            "La fuente presenta una inconsistencia interna para N₂O: el resumen imprime 3,943 × 10⁻⁵ g/kg de materia seca, equivalentes matemáticamente a 0,03943 mg/kg, mientras la sección de resultados informa aproximadamente 40 mg/kg. La escala de la Figura 3 y el potencial de calentamiento global publicado de 324 kg CO₂-eq/t de residuo, calculado por los autores con factores de 1, 28 y 265 para CO₂, CH₄ y N₂O, respectivamente, son coherentes con el orden de decenas de miligramos. Conforme a la decisión metodológica vigente, el contraste conserva 39,43 mg/kg; esta selección documenta una inconsistencia editorial interna de la fuente y no modifica el inventario productivo de A2.",
        ],
    )
    table_9 = add_dataframe(
        document,
        profile,
        counters,
        "Contraste bibliográfico de A2 sobre materia seca de entrada.",
        benchmark,
        decimals=4,
    )

    document.add_heading("5.5 Resultados de la verificación independiente Python–SimaPro", level=2)
    document.add_heading("5.5.1 Comprobación de factores y casos unitarios", level=3)
    add_text(
        document,
        [
            "Se inspeccionaron las nueve combinaciones activas de factores EF 3.1 y se ejecutaron cinco procesos unitarios. Estos cinco procesos produjeron siete resultados de categoría observables, porque NH₃ y NOx contribuyen tanto a eutrofización terrestre como marina. Seis resultados recibieron clasificación A por concordancia dentro de la precisión mostrada. El resultado terrestre de NH₃ fue visible como 13,5 mol N-eq frente al factor 13,47 mol N-eq/kg NH₃ y recibió clasificación B por redondeo de presentación. No quedó ninguna discrepancia científica sin resolver.",
            "Los factores de CO₂ fósil y CH₄ fósil coincidieron en la inspección directa, aunque no contaron con procesos unitarios independientes. El Apéndice F, Trazabilidad de la verificación independiente Python–SimaPro, presenta las nueve combinaciones sin confundirlas con nueve procesos ejecutados.",
        ],
    )
    document.add_heading("5.5.2 Comparación agregada PROVISIONAL M1–M2", level=3)
    simapro_table_number = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {simapro_table_number} compara los seis subtotales obtenidos con Python y observados en SimaPro. Las diferencias se calcularon como SimaPro menos Python; las seis comparaciones recibieron clasificación A por concordancia dentro de la precisión mostrada.",
            "En cambio climático, la comparación no utiliza el total publicado del ACV. Utiliza el subtotal verificable mediante EF 3.1, compuesto por los flujos elementales del manejo y las emisiones fósiles del diésel. La contribución eléctrica agregada del IMN está excluida de ambos lados de esta comprobación; por tanto, estos valores climáticos no deben compararse ni sustituirse por el total climático que aparece en las tablas principales del ACV.",
        ],
    )
    simapro_table_number = add_dataframe(
        document,
        profile,
        counters,
        "Comparación agregada de la caracterización EF 3.1 entre Python y SimaPro.",
        simapro_aggregate_academic_table(),
        decimals=4,
        font_size_pt=8.5,
        column_widths_inches=[0.55, 1.65, 1.35, 1.05, 1.45, 0.55],
    )
    add_table_note(
        document,
        "Resultados de la sesión del 7 de octubre de 2026. El subtotal de cambio climático excluye la electricidad agregada del IMN y no equivale al cambio climático total publicado por el ACV. Python y SimaPro se presentan redondeados a la precisión observada; por ello, ambos pueden verse idénticos aunque la diferencia calculada con precisión completa sea distinta de cero. Esa diferencia se conserva en la columna correspondiente y siempre representa SimaPro menos Python.",
    )

    document.add_heading("5.6 Resultados de la sensibilidad determinística", level=2)
    acv_sensitivity, critical_mcf = acv_sensitivity_summary()
    sensitivity_table_number = counters.table + 1
    sensitivity_figure_number = counters.figure + 1
    add_text(
        document,
        [
            f"La Tabla {sensitivity_table_number} presenta los resultados climáticos de los casos evaluados y la Figura {sensitivity_figure_number} muestra la diferencia B menos A. El caso central reprodujo los impactos oficiales con precisión numérica interna.",
            f"El MCF crítico para la comparación climática fue {significant(critical_mcf, 4)} %. Por debajo de ese umbral matemático, el escenario B presentó menor cambio climático; por encima, el escenario A presentó menor cambio climático. El valor no constituye una medición del sistema ni una estimación empírica del MCF correspondiente a tres días.",
            "La variación de B₀ en ±15 % modificó el cambio climático, pero no invirtió la clasificación de los escenarios. Como MCF y B₀ intervienen únicamente en la estimación de CH₄, los resultados de eutrofización terrestre y marina permanecieron invariantes en todos estos casos.",
        ],
    )
    add_dataframe(
        document,
        profile,
        counters,
        "Sensibilidad determinística del cambio climático a MCF y B₀.",
        acv_sensitivity,
        decimals=4,
        font_size_pt=8.0,
    )
    add_table_note(
        document,
        "Resultados PROVISIONAL M1–M2. Los casos extremos del dominio de MCF son exploratorios y no representan valores experimentales validados para la residencia operativa de tres días. B₀ se varió de forma coherente en todas las etapas que consumen el parámetro.",
    )
    add_figure(
        document,
        counters,
        ACV_SENSITIVITY_FIGURE,
        "Influencia de MCF y B₀ sobre la diferencia climática entre escenarios.",
    )

    add_chapter(document, "6. Discusión provisional")
    document.add_heading("6.1 Interpretación de la comparación", level=2)
    add_text(
        document,
        [
            f"Bajo la unidad funcional común, el {result_context['cg_comparison'].higher_label} presentó el mayor cambio climático y el {result_context['cg_comparison'].lower_label} el menor. La diferencia B menos A fue {fixed(result_context['cg_percentage'], 1)} % respecto al Escenario A.",
            f"En eutrofización terrestre, el {result_context['et_comparison'].higher_label} presentó el mayor indicador; en eutrofización marina, el {result_context['eu_comparison'].higher_label} presentó el mayor indicador. Estas comparaciones corresponden a categorías distintas y no se agregan entre sí.",
            "La concentración del impacto en etapas distintas confirma que la interpretación debe considerar la estructura de cada alternativa. El predominio climático de A3 y B1 coincide con la concentración de CH₄ en el almacenamiento líquido; el predominio de eutrofización marina de A4 y B2 coincide con las pérdidas de NO₃⁻ de la aplicación al suelo. Para eutrofización terrestre, las emisiones atmosféricas de NH₃ y NOx permiten interpretar la importancia relativa de A1 y B2 sin atribuir causalidad fuera de las relaciones de caracterización aplicadas.",
            f"Los dos escenarios incorporaron el mismo consumo anual de {fixed(resource_context['electricity_kwh'], 2)} kWh de electricidad y {fixed(resource_context['diesel_l'], 1)} L de diésel. Por ello, sus contribuciones operativas al cambio climático fueron iguales: {significant(resource_context['electricity_climate'], 4)} kg CO₂-eq/año por electricidad y {significant(resource_context['diesel_climate'], 4)} kg CO₂-eq/año por diésel. Estas cargas comunes no explican la diferencia entre escenarios, que se mantiene asociada con las emisiones del manejo dentro de la frontera estudiada.",
            "La evidencia provisional no permite generalizar una superioridad universal fuera de la lechería y de las condiciones modeladas.",
        ],
    )
    document.add_heading(
        "6.1.1 Interpretación del contraste experimental del nitrógeno", level=3
    )
    add_text(
        document,
        nitrogen_discussion_paragraphs(nitrogen_context),
    )
    document.add_heading("6.2 Contraste con la literatura", level=2)
    add_text(
        document,
        [
            "El contraste con Jjagwe et al. (2019) mostró que las diferencias entre la estimación IPCC y la referencia experimental no siguieron una dirección uniforme para CH₄ y N₂O directo. Las diferencias de especie de lombriz, acondicionamiento, alimentación, humedad, duración, clima, escala y frecuencia de medición impiden interpretar esa comparación como equivalencia física entre sistemas.",
            "Las referencias de Komakech et al. (2016), Møller et al. (2004) y VanderZaag et al. (2013), junto con las directrices IPCC y EMEP/EEA, permiten trazar la selección y la interpretación de los factores empleados, pero no demuestran equivalencia física entre sus sistemas de origen y el sistema estudiado. En particular, el factor de NH₃ de Komakech procede de reactores pequeños en Kampala, con residuo predominantemente ganadero, concentraciones gaseosas medidas y un flujo de aire estimado mediante el índice respirométrico dinámico; su aplicación a la masa húmeda inferida de entrada a A2 es una aproximación experimental aprobada y una extrapolación con diferencias de escala, alimentación, clima, duración y operación. Estas limitaciones no convierten su selección en una decisión abierta para la fase pre-M3.",
        ],
    )
    document.add_heading("6.3 Sensibilidad y consistencia", level=2)
    sensitivity, maximum_change = sensitivity_summary()
    table_10 = counters.table + 1
    add_text(
        document,
        [
            f"La evaluación determinística confirmó que la comparación climática es sensible al MCF común asignado a A3 y B1. El umbral de {significant(critical_mcf, 4)} % demuestra una inversión dentro del dominio matemático de 0–100 %; no demuestra que el MCF real de la operación se encuentre cerca de ese valor ni permite asignarle una probabilidad. La referencia de 38 % queda suficientemente por encima del umbral dentro del modelo provisional, pero su procedencia mensual y la ausencia de una medición específica para tres días impiden afirmar robustez empírica.",
            "La clasificación climática permaneció estable ante la incertidumbre de ±15 % de B₀ indicada por el IPCC. Este resultado describe sensibilidad paramétrica local bajo las demás entradas fijas; no es un intervalo de confianza, no incorpora variabilidad temporal y no constituye un análisis probabilístico de incertidumbre.",
            f"Como comprobación complementaria de aseguramiento de la calidad, el factor de N₂-N de A2 se varió entre 0 y 0,30 respecto al TAN. Frente al caso central de 0,30, el cambio máximo del N total remanente equivalió a {fixed(maximum_change, 1)} % del N total de entrada. La Tabla {table_10} documenta esa comprobación del balance, que no sustituye la sensibilidad de impactos realizada para MCF y B₀.",
            "Los resultados continúan siendo PROVISIONAL M1–M2. La incorporación de M3 puede modificar las características de sólidos volátiles y, por tanto, las magnitudes y el umbral calculado; la evaluación deberá repetirse sobre la corrida definitiva sin reinterpretar estos casos como incertidumbre empírica.",
        ],
    )
    table_10 = add_dataframe(
        document,
        profile,
        counters,
        "Comprobación existente de sensibilidad del factor de N₂ en A2.",
        sensitivity,
        decimals=4,
        column_formats={
            "Factor de N₂-N respecto al TAN": NumberFormat(
                decimal_places=2, scientific_below=None
            ),
            "Cambio respecto al caso central (% del N de entrada)": NumberFormat(
                decimal_places=1, scientific_below=None
            ),
        },
    )

    document.add_heading("6.4 Alcance de la verificación Python–SimaPro", level=2)
    add_text(
        document,
        [
            "La concordancia observada permite afirmar únicamente que, para los flujos, compartimentos y categorías comprobados, la caracterización EF 3.1 implementada en Python fue consistente con la caracterización observada de forma independiente en SimaPro dentro de la precisión disponible. La diferencia del caso terrestre de NH₃, visible como 13,5 frente a 13,47, se explica por la presentación redondeada del resultado unitario: el factor 13,47 fue observado directamente y no se identificó una diferencia metodológica.",
            "Esta comprobación no valida el inventario, la exactitud de los factores IPCC o EMEP/EEA, la representatividad experimental, la contribución eléctrica agregada del IMN, los procesos de fondo ni la superioridad general de un escenario. Tampoco comprende M3. Su alcance es exclusivamente la consistencia de la caracterización EF 3.1 de los flujos incluidos en la corrida PROVISIONAL M1–M2.",
        ],
    )

    add_chapter(document, "7. Conclusiones provisionales")
    add_text(
        document,
        [
            "Las siguientes conclusiones corresponden exclusivamente a la integración PROVISIONAL M1–M2. M3 puede modificar las magnitudes, las etapas dominantes y la comparación; por tanto, estas conclusiones no representan el cierre experimental del TFG.",
        ],
    )
    conclusions = conclusion_items()
    for index, item in enumerate(conclusions, start=1):
        paragraph = document.add_paragraph(style="Normal")
        paragraph.add_run(f"Conclusión provisional {index}. ").bold = True
        paragraph.add_run(item["text"])
    paragraph = document.add_paragraph(style="Normal")
    paragraph.add_run(f"Conclusión provisional {len(conclusions) + 1}. ").bold = True
    paragraph.add_run(nitrogen_conclusion_text(nitrogen_context))
    add_text(
        document,
        [
            "Como comprobación complementaria, la caracterización EF 3.1 implementada en Python presentó concordancia con la verificación independiente mediante SimaPro para los flujos examinados y dentro de la precisión disponible. Este resultado no sustituye las conclusiones ambientales del ACV ni amplía el alcance provisional M1–M2.",
            f"La sensibilidad determinística PROVISIONAL M1–M2 identificó una inversión de la comparación climática a un MCF común de {significant(critical_mcf, 4)} % para A3 y B1, mientras la variación de ±15 % de B₀ no alteró la clasificación. El umbral es matemático y no constituye evidencia experimental sobre el MCF de la residencia operativa de tres días.",
            "El Apéndice A, Correspondencia entre objetivos, resultados y conclusiones provisionales, sintetiza la relación entre los objetivos del estudio y la evidencia presentada sin duplicar los resultados numéricos de las tablas principales.",
        ],
    )

    add_chapter(document, "8. Recomendaciones")
    add_text(
        document,
        [
            "Las recomendaciones se organizan en tres ámbitos: las comprobaciones pendientes para concluir el estudio actual, las líneas de investigación que permitirían ampliar la evidencia disponible y las prácticas de manejo que conviene evaluar experimentalmente en la lechería.",
        ],
    )
    document.add_heading(
        "8.1 Comprobaciones necesarias para concluir el estudio actual", level=2
    )
    add_text(
        document,
        [
            "Completar la caracterización analítica de M3 e integrar únicamente las determinaciones comparables con M1 y M2 constituye una actividad pendiente del TFG, no una línea de investigación posterior. Con la integración completa se deben volver a estimar los parámetros experimentales, las emisiones y los indicadores de impacto, y comprobar si se mantienen las etapas dominantes y la comparación entre escenarios.",
            "La primera evaluación determinística de MCF y B₀ debe repetirse después de integrar M3, porque los parámetros experimentales definitivos pueden modificar las magnitudes y el umbral climático. Antes de formular las conclusiones definitivas también se debe decidir, con rangos plausibles y documentados, si se amplía la sensibilidad a la relación inicial entre nitrógeno amoniacal total y N total, los factores de A2 y los factores de las aplicaciones A4 y B2. Un análisis probabilístico más amplio corresponde a una investigación posterior.",
        ],
    )

    document.add_heading("8.2 Recomendaciones para futuras investigaciones", level=2)
    add_text(
        document,
        [
            "Como primera prioridad experimental, se recomienda cuantificar directamente las emisiones de CH₄ durante ciclos completos de acumulación y descarga en A3: Almacenamiento de aguas verdes y B1: Almacenamiento de purines, bajo distintas condiciones climáticas. Las variables principales son el flujo de CH₄, el volumen almacenado, el tiempo de residencia y el contenido de sólidos volátiles; la temperatura y las condiciones de mezcla constituyen variables explicativas complementarias. Estas mediciones permitirían contrastar la estimación basada en un MCF de 38 %, no determinado para la residencia operativa aproximada de tres días. La prioridad se fundamenta en que A3 aportó 53,9 % del cambio climático del Escenario A y B1 aportó 82 % del correspondiente al Escenario B.",
            "Como segunda prioridad, se recomienda medir las pérdidas de N asociadas con las etapas que dominaron la eutrofización. Las variables principales son la volatilización de NH₃ en A1: Precomposteo y B2: Aplicación de purines en campo de pastoreo, y la pérdida de NO₃⁻ por lixiviación o escorrentía en A4: Aplicación de aguas verdes en campos de pastoreo y B2. Las emisiones de N₂O y NOx, el N residual del suelo y la absorción por el pasto aportarían información complementaria para interpretar los mecanismos y detectar posibles transferencias entre categorías de impacto.",
            "Se recomienda además construir balances experimentales emparejados de masa y N. En A1 y A2: Lombricompostaje deben pesarse y caracterizarse los mismos lotes a la entrada y a la salida, incluido el lombricompost terminado; en A3 y B1 las muestras deben vincularse con volúmenes o masas reales de descarga. La masa total, el N total y el nitrógeno amoniacal total son las variables principales; la especiación del N y la caracterización del producto final son complementarias. Este diseño permitiría investigar las diferencias modelo menos referencia de +36,2 % en A1, +58,3 % en aguas verdes y +195,7 % en purines sin asignarlas de antemano a mecanismos específicos.",
            "Con datos directos de emisiones y balances emparejados, investigaciones posteriores podrían desarrollar un análisis probabilístico de incertidumbre que integre variabilidad temporal, incertidumbre paramétrica y correlaciones entre variables. Su finalidad sería estimar la probabilidad de que cambien las etapas dominantes o el orden relativo de los escenarios y evaluar la transferibilidad de los resultados a otras condiciones de manejo, sin sustituir la repetición determinística requerida sobre la corrida definitiva.",
        ],
    )

    document.add_heading("8.3 Evaluación de posibles mejoras de manejo", level=2)
    add_text(
        document,
        [
            "Los resultados provisionales justifican continuar la comparación de la separación de las fracciones sólidas y líquidas del Escenario A frente al manejo conjunto del Escenario B, pero no sustentan todavía la selección definitiva de uno de ellos. Una decisión de manejo debe considerar los resultados finales del ACV junto con la factibilidad operativa y el desempeño agronómico observados en la lechería.",
            "En el almacenamiento líquido conviene ensayar alternativas que modifiquen el tiempo efectivo bajo condiciones anaerobias o que permitan contener y aprovechar el CH₄, de acuerdo con su viabilidad técnica y de seguridad. Los ensayos deben comparar cada alternativa con la operación actual mediante las variables principales definidas para CH₄ y mediante las pérdidas de N; el consumo energético, la frecuencia de vaciado y las exigencias operativas completan la evaluación de posibles transferencias de impacto.",
            "En la aplicación al campo conviene evaluar un plan basado en la concentración medida de N, la demanda del suelo y del pasto, la calibración del caudal y las condiciones meteorológicas y de humedad del suelo. Los ensayos en parcelas deben comparar la práctica actual con aplicaciones que eviten suelos saturados y periodos con alta probabilidad de lluvia intensa, utilizando como respuestas principales NH₃ y NO₃⁻ y, como respuestas complementarias, el N residual del suelo y la producción o absorción de N del pasto. Esta línea se sustenta en que A4 aportó 70,6 % de la eutrofización marina del Escenario A, mientras B2 aportó 93,1 % de la eutrofización marina y 62,9 % de la eutrofización terrestre del Escenario B.",
            "En A1 conviene evaluar de forma controlada el tiempo de precomposteo, la humedad, la aireación y el volteo. La comparación debe priorizar las pérdidas de NH₃ y el balance de N, y complementar estas respuestas con N₂O, aptitud del sustrato para las lombrices y calidad del producto final. A1 concentró 47,4 % de la eutrofización terrestre del Escenario A; por ello, la selección de una condición operativa requiere evidencia experimental local.",
        ],
    )

    add_chapter(document, "9. Referencias")
    add_text(
        document,
        [
            "La bibliografía reúne las fuentes citadas para sustentar el contexto, la metodología y la interpretación de los resultados.",
        ],
    )
    for entry in references:
        paragraph = document.add_paragraph(entry["reference"], style="Normal")
        paragraph.paragraph_format.first_line_indent = Inches(-0.25)
        paragraph.paragraph_format.left_indent = Inches(0.25)

    add_chapter(
        document,
        "Apéndice A. Correspondencia entre objetivos, resultados y conclusiones provisionales",
    )
    traceability = pd.DataFrame(
        [
            [
                "Objetivo general",
                "Metodología ACV, comparación bajo unidad funcional común y evaluación por etapa",
                "Impactos por etapa, totales y comparación provisional M1–M2",
                "Conclusión provisional 5",
            ],
            [
                "Objetivo específico 1",
                "Caracterización, flujos, balances y construcción del inventario",
                "Caracterización, flujos, emisiones y contraste provisional del nitrógeno",
                "Conclusiones provisionales 1 y 6",
            ],
            [
                "Objetivo específico 2",
                "Caracterización EF 3.1 y agregación por etapa y escenario",
                "Cambio climático y eutrofización por etapa, escenario y unidad funcional",
                "Conclusiones provisionales 2 a 4",
            ],
        ],
        columns=["Objetivo", "Respuesta metodológica", "Evidencia integrada", "Conclusión relacionada"],
    )
    table_11 = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {table_11} muestra cómo la metodología, los resultados y las conclusiones provisionales responden a los objetivos invariantes del estudio.",
        ],
    )
    table_11 = add_dataframe(
        document,
        profile,
        counters,
        "Correspondencia entre objetivos, resultados y conclusiones provisionales.",
        traceability,
        decimals=2,
    )

    add_oriented_section(document, WD_ORIENT.LANDSCAPE)
    add_chapter(
        document,
        "Apéndice B. Matriz detallada de procedencia de los datos del inventario",
        first=True,
    )
    provenance_appendix_table = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {provenance_appendix_table} conserva la trazabilidad detallada por familia sin convertir los cálculos derivados en una nueva categoría de fuente.",
        ],
    )
    provenance_appendix_table = add_dataframe(
        document,
        profile,
        counters,
        "Matriz detallada de procedencia y tratamiento de los datos del inventario.",
        methodology_source.provenance_detail(),
        decimals=2,
        font_size_pt=9,
        column_widths_inches=[1.25, 0.70, 0.95, 0.85, 1.00, 1.15, 1.40, 1.75],
        body_alignment=WD_ALIGN_PARAGRAPH.LEFT,
    )

    add_chapter(
        document,
        "Apéndice C. Matriz detallada de trazabilidad metodológica por etapa A1–B2",
    )
    methodology_detail = methodology_source.methodological_detail()
    calculation_columns = [
        "Escenario",
        "Etapa del sistema",
        "Fase metodológica",
        "Proceso o fenómeno modelado",
        "Variable o flujo calculado",
        "Ecuación",
        "Relación de cálculo",
    ]
    source_columns = [
        "Escenario",
        "Etapa del sistema",
        "Ecuación",
        "Dato de actividad",
        "Parámetro o factor",
        "Procedencia del dato o factor",
        "Fuente metodológica",
        "Salida o uso posterior",
    ]
    methodology_calculation_table = counters.table + 1
    methodology_source_table = counters.table + 2
    add_text(
        document,
        [
            f"Las Tablas {methodology_calculation_table} y {methodology_source_table} presentan dos vistas complementarias de la misma matriz. La primera identifica el proceso, la variable y la relación de cálculo; la segunda enlaza cada ecuación con sus datos de actividad, factores, procedencia, fuente y uso posterior. La clave formada por escenario, etapa y ecuación permite leer ambas vistas de manera conjunta. Las relaciones corresponden al método aplicado en el estudio y no constituyen un modelo paralelo.",
        ],
    )
    methodology_calculation_table = add_dataframe(
        document,
        profile,
        counters,
        "Procesos, variables y relaciones de cálculo por etapa A1–B2.",
        methodology_detail[calculation_columns],
        decimals=2,
        font_size_pt=9,
        column_widths_inches=[0.65, 1.10, 1.00, 1.50, 1.40, 0.65, 2.75],
        body_alignment=WD_ALIGN_PARAGRAPH.LEFT,
    )
    add_table_note(
        document,
        "La columna Ecuación contiene el identificador estable que vincula esta vista con la tabla siguiente; la división es exclusivamente editorial y conserva las 66 relaciones de la matriz canónica.",
    )
    methodology_source_table = add_dataframe(
        document,
        profile,
        counters,
        "Datos, factores, fuentes y uso posterior por etapa A1–B2.",
        methodology_detail[source_columns],
        decimals=2,
        font_size_pt=9,
        column_widths_inches=[0.65, 1.10, 0.65, 1.20, 1.20, 1.10, 1.45, 1.70],
        body_alignment=WD_ALIGN_PARAGRAPH.LEFT,
    )
    add_table_note(
        document,
        "Cada fila corresponde a la misma combinación de escenario, etapa y ecuación presentada en la tabla anterior; no se han agregado, eliminado ni recalculado relaciones metodológicas.",
    )

    add_oriented_section(document, WD_ORIENT.PORTRAIT)
    add_chapter(
        document,
        "Apéndice D. Trazabilidad experimental de las campañas M1–M2",
        first=True,
    )
    campaign_appendix_table = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {campaign_appendix_table} documenta el diseño físico ejecutado en M1 y M2, la relación entre muestras compartidas o independientes y la condición de uso de cada determinación. La tabla resume la evidencia necesaria para reproducir el diseño sin reemplazar los registros analíticos primarios.",
        ],
    )
    campaign_appendix_table = add_dataframe(
        document,
        profile,
        counters,
        "Diseño de muestreo y distribución analítica de las campañas M1–M2.",
        experimental_campaign_table(),
        decimals=2,
    )
    parameter_appendix_table = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {parameter_appendix_table} reúne los resultados experimentales intermedios necesarios para seguir la construcción de los parámetros del modelo. Los valores corresponden a la integración provisional M1–M2 y se presentan redondeados solo para lectura; los cálculos conservan la precisión interna de sus fuentes.",
        ],
    )
    parameter_appendix_table = add_dataframe(
        document,
        profile,
        counters,
        "Resultados experimentales esenciales y función en el modelo.",
        experimental_parameter_table(),
        decimals=4,
    )
    add_table_note(
        document,
        "Cuando se dispone de dos campañas comparables, el resultado se presenta como media ± desviación estándar entre campañas; esta dispersión descriptiva no constituye una incertidumbre expandida. Los resultados líquidos procedentes solo de M2 conservan cuatro decimales para evitar que valores físicamente distintos de cero desaparezcan por redondeo.",
    )

    add_oriented_section(document, WD_ORIENT.LANDSCAPE)
    add_chapter(
        document,
        "Apéndice E. Balances intermedios y emisiones desagregadas",
        first=True,
    )
    nitrogen_appendix_table = counters.table + 1
    add_text(
        document,
        [
            "Las tres vistas de este apéndice se leen de manera secuencial y cumplen funciones distintas: primero se presenta la propagación contable en base N, después se detallan las pérdidas físicas también en base N y, por último, se muestran las emisiones expresadas como las especies moleculares utilizadas por el inventario.",
            f"La Tabla {nitrogen_appendix_table} permite seguir la propagación del N total y del TAN entre las etapas conectadas. En A4 y B2, la columna de transferencia presenta el N retornado al suelo según EMEP; el N residual después de las pérdidas directas se conserva por separado y no lo sustituye.",
        ],
    )
    nitrogen_appendix_table = add_dataframe(
        document,
        profile,
        counters,
        "Propagación anual de N total y TAN por etapa.",
        nitrogen_propagation_table(),
        decimals=4,
    )
    nitrogen_loss_table = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {nitrogen_loss_table} expresa sobre una base común de N las pérdidas directas que permiten conciliar el N de entrada con la transferencia o el remanente de cada etapa. El N₂ se conserva en el balance físico, aunque no recibe caracterización en las categorías evaluadas.",
        ],
    )
    nitrogen_loss_table = add_dataframe(
        document,
        profile,
        counters,
        "Pérdidas físicas anuales de N por etapa.",
        nitrogen_direct_loss_table(),
        decimals=4,
    )
    emissions_appendix_table = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {emissions_appendix_table} desagrega las emisiones que explican los impactos por etapa. Los valores proceden de la tabla canónica de emisiones; la vista no añade rutas ni recalcula factores.",
        ],
    )
    emissions_appendix_table = add_dataframe(
        document,
        profile,
        counters,
        "Emisiones anuales desagregadas por etapa y ruta.",
        detailed_emission_table(),
        decimals=4,
    )

    add_chapter(
        document,
        "Apéndice F. Trazabilidad de la verificación independiente Python–SimaPro",
    )
    simapro_appendix_table = counters.table + 1
    add_text(
        document,
        [
            f"La Tabla {simapro_appendix_table} resume las nueve combinaciones activas inspeccionadas y distingue los resultados unitarios de la inspección directa de factores. La evidencia gráfica completa de la sesión se conserva separadamente como respaldo del aseguramiento de la calidad y no se reproduce en el manuscrito.",
        ],
    )
    simapro_appendix_table = add_dataframe(
        document,
        profile,
        counters,
        "Factores y resultados unitarios de la verificación EF 3.1.",
        simapro_unit_academic_table(),
        decimals=4,
        font_size_pt=8,
        column_widths_inches=[0.75, 1.15, 1.10, 1.15, 2.10, 0.85, 1.65],
        body_alignment=WD_ALIGN_PARAGRAPH.LEFT,
    )
    add_table_note(
        document,
        "La clasificación A indica concordancia exacta o dentro de la precisión mostrada; B indica una diferencia explicable por precisión o redondeo. En CO₂ fósil y CH₄ fósil la clasificación se limita al factor inspeccionado porque no se ejecutó un proceso unitario independiente.",
    )
    populate_acronym_list(document, acronym_marker)
    configure_page_numbering(document)
    finalize_document_format(document, profile)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    document.save(OUT_DOCX)
    return counters.table, counters.figure, counters.equation, len(references)


def all_document_text(document: Document) -> str:
    paragraphs = [paragraph.text for paragraph in document.paragraphs]
    cells = [cell.text for table in document.tables for row in table.rows for cell in row.cells]
    return "\n".join(paragraphs + cells)


def body_elements(document: Document) -> list[dict[str, object]]:
    elements: list[dict[str, object]] = []
    for child in document.element.body.iterchildren():
        text = "".join(node.text or "" for node in child.iter(qn("w:t"))).strip()
        has_math = any(True for _ in child.iter(qn("m:oMath")))
        elements.append(
            {
                "tag": child.tag,
                "text": text,
                "image": any(True for _ in child.iter(qn("a:blip"))),
                "math": has_math,
                "formal_math": has_math and bool(re.fullmatch(r"\s*\(\d+\)", text)),
            }
        )
    return elements


def acronym_scope(document: Document) -> list[str]:
    """Texto académico visible, sin la lista ni las referencias bibliográficas."""
    paragraphs = [paragraph.text.strip() for paragraph in document.paragraphs]
    list_start = paragraphs.index("Lista de siglas y abreviaturas")
    body_start = next(
        index
        for index, value in enumerate(paragraphs[list_start + 1 :], start=list_start + 1)
        if value == "1. Introducción"
    )
    references_start = next(
        index
        for index, value in enumerate(paragraphs[body_start + 1 :], start=body_start + 1)
        if value == "9. Referencias"
    )
    visible = paragraphs[:list_start] + paragraphs[body_start:references_start]
    visible.extend(
        cell.text
        for table in document.tables
        for row in table.rows
        for cell in row.cells
    )
    return visible


def acronym_list_state(document: Document) -> tuple[list[str], list[str]]:
    paragraphs = [paragraph.text.strip() for paragraph in document.paragraphs]
    list_start = paragraphs.index("Lista de siglas y abreviaturas")
    body_start = next(
        index
        for index, value in enumerate(paragraphs[list_start + 1 :], start=list_start + 1)
        if value == "1. Introducción"
    )
    listed = [
        text.split(" — ", 1)[0]
        for text in paragraphs[list_start + 1 : body_start]
        if " — " in text
    ]
    return listed, acronym_scope(document)


def first_mentions_are_valid(scope: list[str]) -> bool:
    """Comprueba automáticamente cada entrada gobernada realmente utilizada."""
    scope_text = "\n".join(scope)
    for entry in ACRONYMS:
        if not acronym_is_used(scope_text, entry.code):
            continue
        first_paragraph = next(
            (value for value in scope if acronym_is_used(value, entry.code)),
            "",
        )
        if entry.spanish_name.casefold() not in first_paragraph.casefold():
            return False
        escaped_code = re.escape(entry.code)
        if entry.requires_english_notice:
            expected = rf"\({escaped_code}, por sus siglas en inglés(?:[;)])"
        else:
            expected = rf"\({escaped_code}\)"
        if not re.search(expected, first_paragraph):
            return False
        if not entry.requires_english_notice and re.search(
            rf"\({escaped_code}, por sus siglas en inglés",
            first_paragraph,
        ):
            return False
    return True


def validate_editorial_order(
    document: Document, tables: int, figures: int, equations: int
) -> bool:
    elements = body_elements(document)
    for label, count in (("Tabla", tables), ("Figura", figures)):
        for number in range(1, count + 1):
            pattern = re.compile(rf"\b{label}s?\b[^.!?]{{0,80}}\b{number}\b")
            caption_index = next(
                i
                for i, element in enumerate(elements)
                if str(element["text"]) == f"{label} {number}"
            )
            if not any(pattern.search(str(element["text"])) for element in elements[:caption_index]):
                return False
            if label == "Tabla":
                if not any(element["tag"] == qn("w:tbl") for element in elements[caption_index + 1 :]):
                    return False
            elif not any(bool(element["image"]) for element in elements[caption_index + 1 :]):
                return False

    equation_indexes = [
        i for i, element in enumerate(elements) if bool(element["formal_math"])
    ]
    if len(equation_indexes) != equations:
        return False
    for index in equation_indexes:
        previous = elements[index - 1] if index else {}
        if not str(previous.get("text", "")).strip() or bool(previous.get("math")):
            return False
    return True


def validate_document(
    master_hash_before: str,
    master_hash_after: str,
    expected_tables: int,
    expected_figures: int,
    expected_equations: int,
    expected_references: int,
) -> None:
    with zipfile.ZipFile(OUT_DOCX) as archive:
        bad_member = archive.testzip()
        if bad_member:
            raise RuntimeError(f"El DOCX contiene un miembro ZIP corrupto: {bad_member}")

    document = Document(str(OUT_DOCX))
    text = all_document_text(document)
    toc_instruction_texts = [
        node.text or ""
        for paragraph in document.paragraphs
        for node in paragraph._p.iter(qn("w:instrText"))
        if "TOC" in (node.text or "")
    ]
    update_fields = document.settings.element.find(qn("w:updateFields"))
    toc_title_paragraphs = [
        paragraph
        for paragraph in document.paragraphs
        if paragraph.text.strip() == "Contenido"
    ]
    footer_instruction_texts: list[str] = []
    footer_parts_seen: set[str] = set()
    for section in document.sections:
        footer = section.footer
        footer_part = str(footer.part.partname)
        if footer_part in footer_parts_seen:
            continue
        footer_parts_seen.add(footer_part)
        footer_instruction_texts.extend(
            node.text or ""
            for paragraph in footer.paragraphs
            for node in paragraph._p.iter(qn("w:instrText"))
        )
    first_page_footer_has_page = any(
        (node.text or "").strip() == "PAGE"
        for paragraph in document.sections[0].first_page_footer.paragraphs
        for node in paragraph._p.iter(qn("w:instrText"))
    )
    first_page_header_text = "\n".join(
        paragraph.text for paragraph in document.sections[0].first_page_header.paragraphs
    )
    listed_acronyms, acronym_paragraphs = acronym_list_state(document)
    non_list_text = "\n".join(acronym_paragraphs)
    academic_text = non_list_text
    campaign_unit_corruptions = find_campaign_unit_corruptions(text)
    expected_acronyms = [entry.code for entry in used_acronyms(non_list_text)]
    first_mentions_ok = first_mentions_are_valid(acronym_paragraphs)
    unknown_acronyms = unregistered_acronym_candidates(acronym_paragraphs)
    document_paragraphs = document.paragraphs
    formal_math_indexes = [
        index
        for index, paragraph in enumerate(document_paragraphs)
        if paragraph._p.xpath(".//m:oMath")
        and re.fullmatch(r"\s*\(\d+\)", paragraph.text)
    ]
    formal_math_paragraphs = [
        document_paragraphs[index] for index in formal_math_indexes
    ]
    definition_paragraphs = [
        document_paragraphs[index + 1]
        for index in formal_math_indexes
        if index + 1 < len(document_paragraphs)
    ]
    omml_count = len(formal_math_paragraphs)
    inline_omml_count = len(document.element.body.xpath(".//m:oMath")) - omml_count
    equation_texts = [
        "".join(node.text or "" for node in paragraph._p.iter(qn("m:t")))
        for paragraph in formal_math_paragraphs
    ]
    normalized_equations = [re.sub(r"\s+", "", value).casefold() for value in equation_texts]
    equation_corpus = "\n".join(normalized_equations)
    traceability = pd.read_csv(
        ROOT / "outputs" / "tablas_tesis" / "tabla_11_trazabilidad_metodologica_a1_b2.csv",
        encoding="utf-8-sig",
    )
    trace_ids = set(traceability["identificador_ecuacion"].astype(str))
    mass_source = (ROOT / "scripts" / "compute_masa_etapas_escenarios.py").read_text(encoding="utf-8")
    dry_source = (ROOT / "scripts" / "acv_masa_seca.py").read_text(encoding="utf-8")
    nitrogen_source = (ROOT / "scripts" / "reactive_n_ledger.py").read_text(encoding="utf-8")
    operational_source = (ROOT / "scripts" / "compute_operational_inventory.py").read_text(encoding="utf-8")
    imn_source = (ROOT / "scripts" / "imn_operational_factors.py").read_text(encoding="utf-8")
    boundary_svg = SYSTEM_BOUNDARY_SVG.read_text(encoding="utf-8")
    state_index = next(i for i, paragraph in enumerate(document.paragraphs) if paragraph.text == "Estado del documento")
    cover_manual_blanks = [
        paragraph
        for paragraph in document.paragraphs[:state_index]
        if not paragraph.text.strip() and not paragraph._p.xpath('.//w:br[@w:type="page"]')
    ]
    cover_paragraphs = document.paragraphs[:state_index]
    cover_page_breaks = [
        index
        for index, paragraph in enumerate(cover_paragraphs)
        if paragraph._p.xpath('.//w:br[@w:type="page"]')
    ]
    cover_nonempty = [paragraph for paragraph in cover_paragraphs if paragraph.text.strip()]
    cover_spacing_pt = sum(
        (paragraph.paragraph_format.space_before.pt if paragraph.paragraph_format.space_before else 0)
        + (paragraph.paragraph_format.space_after.pt if paragraph.paragraph_format.space_after else 0)
        for paragraph in cover_nonempty
    )
    grammar_regressions = (
        "el referencia",
        "el mismo secuencia",
        "El balance secuencial fue secuencial",
        "el reserva",
        "los reservas",
        "el aproximación",
        "del aproximación",
        "un aproximación",
    )
    paragraph_texts = [paragraph.text for paragraph in document.paragraphs]
    list_index = paragraph_texts.index("Lista de siglas y abreviaturas")
    body_intro_index = next(
        index
        for index, value in enumerate(paragraph_texts[list_index + 1 :], start=list_index + 1)
        if value == "1. Introducción"
    )
    references_index = next(
        index
        for index, value in enumerate(paragraph_texts[body_intro_index + 1 :], start=body_intro_index + 1)
        if value == "9. Referencias"
    )
    recommendations_index = next(
        index
        for index, value in enumerate(
            paragraph_texts[body_intro_index + 1 :], start=body_intro_index + 1
        )
        if value == "8. Recomendaciones"
    )
    recommendations_text = "\n".join(
        paragraph_texts[recommendations_index:references_index]
    )
    appendix_index = next(
        index
        for index, value in enumerate(paragraph_texts[references_index + 1 :], start=references_index + 1)
        if value.startswith("Apéndice A.")
    )
    body_before_appendices = "\n".join(paragraph_texts[body_intro_index:references_index])
    appendix_mentions = {
        "Apéndice A": "Correspondencia entre objetivos, resultados y conclusiones provisionales",
        "Apéndice B": "Matriz detallada de procedencia de los datos del inventario",
        "Apéndice C": "Matriz detallada de trazabilidad metodológica por etapa A1–B2",
        "Apéndice D": "diseño ejecutado",
        "Apéndice E": "rutas de N₂O directo e indirecto",
        "Apéndice F": "nueve combinaciones sin confundirlas con nueve procesos ejecutados",
    }
    reference_registry = read_reference_registry()
    visible_references = visible_reference_entries(reference_registry)
    expected_reference_texts = [entry["reference"] for entry in visible_references]
    candidate_reference_texts = [
        entry["reference"]
        for entry in reference_registry
        if entry["key"] in INTERNAL_CANDIDATE_REFERENCE_KEYS
    ]
    bibliography_paragraphs = [
        value
        for value in paragraph_texts[references_index + 1 : appendix_index]
        if value and not value.startswith("La bibliografía reúne ")
    ]
    content_index = paragraph_texts.index("Contenido")
    scenario_definition_index = next(
        index
        for index, value in enumerate(paragraph_texts)
        if "Los códigos A1–A4 y B1–B2 identifican etapas productivas" in value
    )
    theoretical_model_index = paragraph_texts.index(
        "2.4 Modelado de emisiones del manejo del estiércol"
    )
    campaign_definition_index = next(
        index
        for index, value in enumerate(paragraph_texts)
        if "primera y la segunda campañas experimentales, designadas M1 y M2" in value
    )
    methodology_campaign_index = paragraph_texts.index(
        "4.3.1 Campañas y procedencia física de las muestras"
    )
    manuscript_paragraphs = (
        paragraph_texts[: references_index + 1] + paragraph_texts[appendix_index:]
    )
    manuscript_text = "\n".join(manuscript_paragraphs)
    editorial_process_phrases = (
        "se conserva la formulación de la propuesta",
        "en esta versión integrada",
        "la evidencia reconstruida indica",
        "según la auditoría",
        "productos regenerables de la corrida vigente",
        "documento maestro aprobado se conserva",
        "ruta editorial única",
        "registro integral versionado",
        "esta integración documental no recalculó",
    )
    math_paragraphs = formal_math_paragraphs
    table_headers = [cell.text.strip() for table in document.tables for cell in table.rows[0].cells]
    appendix_c_calculation_tables = [
        table
        for table in document.tables
        if table.rows
        and [cell.text.strip() for cell in table.rows[0].cells]
        == [
            "Escenario",
            "Etapa del sistema",
            "Fase metodológica",
            "Proceso o fenómeno modelado",
            "Variable o flujo calculado",
            "Ecuación",
            "Relación de cálculo",
        ]
    ]
    appendix_c_source_tables = [
        table
        for table in document.tables
        if table.rows
        and [cell.text.strip() for cell in table.rows[0].cells]
        == [
            "Escenario",
            "Etapa del sistema",
            "Ecuación",
            "Dato de actividad",
            "Parámetro o factor",
            "Procedencia del dato o factor",
            "Fuente metodológica",
            "Salida o uso posterior",
        ]
    ]
    aggregate_academic = simapro_aggregate_academic_table()
    nitrogen_context = nitrogen_contrast_context()
    nitrogen_academic_table = nitrogen_contrast_table(nitrogen_context)
    nitrogen_visible_values = {
        str(value)
        for value in nitrogen_academic_table.to_numpy().flatten()
        if str(value)
    }
    nitrogen_expected_narrative = (
        nitrogen_results_paragraphs(nitrogen_context)
        + nitrogen_discussion_paragraphs(nitrogen_context)
        + [nitrogen_conclusion_text(nitrogen_context)]
    )
    campaign_scenario_mislabel = False
    for value in acronym_paragraphs:
        words = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]+", value)
        if any(
            left.casefold() in {"campaña", "campañas"} and right in {"A", "B"}
            for left, right in zip(words, words[1:])
        ):
            campaign_scenario_mislabel = True
            break
    checks: list[tuple[str, bool]] = [
        ("El DOCX abre como paquete válido", True),
        ("El objetivo general se conserva literalmente", OBJECTIVE_GENERAL in text),
        ("El primer objetivo específico se conserva literalmente", OBJECTIVE_SPECIFIC_1 in text),
        ("El segundo objetivo específico se conserva literalmente", OBJECTIVE_SPECIFIC_2 in text),
        ("La etiqueta PROVISIONAL M1–M2 es visible", PROVISIONAL_LABEL in text),
        (
            "El índice es un campo Word navegable y actualizable con niveles 1–3",
            len(toc_instruction_texts) == 1
            and 'TOC \\o "1-3" \\h \\z \\u' in toc_instruction_texts[0]
            and update_fields is not None
            and update_fields.get(qn("w:val")) == "true"
            and len(toc_title_paragraphs) == 1
            and toc_title_paragraphs[0].style.name == TOC_STYLE_NAME
            and all(
                heading not in paragraph_texts[content_index + 1 : list_index]
                for heading in EXPECTED_HEADINGS
            ),
        ),
        (
            "La numeración de página es continua y la portada no muestra número",
            any(value.strip() == "PAGE" for value in footer_instruction_texts)
            and document.sections[0].different_first_page_header_footer
            and PROVISIONAL_LABEL in first_page_header_text
            and not first_page_footer_has_page,
        ),
        (
            "La portada identifica una fecha editorial provisional coherente",
            f"Versión provisional actualizada en {COVER_VERSION_DATE}" in text
            and "Septiembre de 2026" not in text,
        ),
        (
            "El estado de M3 distingue evidencia parcial, completitud analítica e integración",
            all(
                phrase in manuscript_text
                for phrase in (
                    "trabajo experimental realizado y evidencia parcial disponible",
                    "paquete analítico requerido todavía no está completo ni validado",
                    "M3 no forma parte de los datos, parámetros, ecuaciones ni resultados presentados",
                )
            ),
        ),
        (
            "Las campañas M1, M2 y M3 se definen antes de su desarrollo metodológico",
            campaign_definition_index < content_index < methodology_campaign_index
            and all(
                phrase in manuscript_text
                for phrase in (
                    "primera y la segunda campañas experimentales, designadas M1 y M2",
                    "La tercera campaña experimental (M3) cuenta con actividades de campo y laboratorio realizadas",
                    "M3 corresponde a la tercera campaña, con trabajo experimental realizado y evidencia parcial disponible",
                )
            ),
        ),
        (
            "Los escenarios y las etapas A1–A4 y B1–B2 se presentan antes del marco metodológico",
            content_index < scenario_definition_index < theoretical_model_index
            and all(
                stage in paragraph_texts[scenario_definition_index]
                for stage in (
                    "A1: Precomposteo",
                    "A2: Lombricompostaje",
                    "A3: Almacenamiento de aguas verdes",
                    "A4: Aplicación de aguas verdes en campos de pastoreo",
                    "B1: Almacenamiento de purines",
                    "B2: Aplicación de purines en campo de pastoreo",
                )
            ),
        ),
        (
            "El PCG se define sin remitir a antecedentes posteriores",
            "El potencial de calentamiento global (PCG) expresa" in manuscript_text
            and "PCG) mencionado en los antecedentes" not in manuscript_text,
        ),
        (
            "No queda lenguaje editorial del proceso de elaboración",
            not any(
                phrase.casefold() in manuscript_text.casefold()
                for phrase in editorial_process_phrases
            ),
        ),
        ("Las campañas M2/M3 no se confunden con unidades m²/m³", not campaign_unit_corruptions),
        ("La jerarquía académica prevista está completa", all(title in text for title in EXPECTED_HEADINGS)),
        (
            "Todos los apéndices se mencionan en el cuerpo antes de aparecer",
            all(code in body_before_appendices and description in body_before_appendices for code, description in appendix_mentions.items()),
        ),
        (
            "El Apéndice C se divide en dos vistas completas y enlazadas",
            len(appendix_c_calculation_tables) == 1
            and len(appendix_c_source_tables) == 1
            and (
                len(appendix_c_calculation_tables[0].rows),
                len(appendix_c_calculation_tables[0].columns),
            )
            == (67, 7)
            and (
                len(appendix_c_source_tables[0].rows),
                len(appendix_c_source_tables[0].columns),
            )
            == (67, 8)
            and all(
                phrase in text
                for phrase in (
                    "Procesos, variables y relaciones de cálculo por etapa A1–B2",
                    "Datos, factores, fuentes y uso posterior por etapa A1–B2",
                    "conserva las 66 relaciones de la matriz canónica",
                )
            ),
        ),
        (
            "El Apéndice C usa sección horizontal y el Apéndice D vuelve a vertical",
            [section.orientation for section in document.sections]
            == [WD_ORIENT.PORTRAIT, WD_ORIENT.LANDSCAPE, WD_ORIENT.PORTRAIT, WD_ORIENT.LANDSCAPE],
        ),
        (
            "La referencia IMN conserva la discrepancia editorial verificable",
            all(
                phrase in text
                for phrase in (
                    "16.ª edición de 2026",
                    "páginas interiores 2–10 indican 15.ª edición de 2025",
                    "la identificación interior divergente",
                )
            ),
        ),
        (
            "Las notas de las tablas de factores y emisiones distinguen edición, cero y frontera",
            all(
                phrase in text
                for phrase in (
                    "Los valores y sus unidades permanecen sin cambios",
                    "El valor 0 de CO₂ expresa que esta tabla resume las emisiones del manejo del estiércol",
                    "no representa ausencia de información",
                    "sin añadir CO₂ biogénico",
                )
            ),
        ),
        (
            "La bibliografía visible coincide con las referencias citadas gobernadas",
            bibliography_paragraphs == expected_reference_texts
            and len(bibliography_paragraphs) == expected_references == 42,
        ),
        (
            "Las candidatas internas no aparecen en la bibliografía visible",
            not any(reference in bibliography_paragraphs for reference in candidate_reference_texts),
        ),
        (
            "El registro conserva 45 entradas clasificadas sin claves duplicadas",
            len(reference_registry) == 45
            and len({entry["key"] for entry in reference_registry}) == 45,
        ),
        ("La procedencia y el tratamiento se distinguen", "La procedencia y el tratamiento se registraron por separado" in text),
        ("Los análisis externos del TFG se conservan como fuente primaria", "servicio analítico externo" in text and "Primaria" in text),
        ("No se fuerza una fuente terciaria cuantitativa", "no se asignó a ninguna entrada cuantitativa activa" in text),
        ("No hay marcadores accidentales", not re.search(r"\{\{|\}\}|\bTODO\b|\bTBD\b|Lorem ipsum|\[PENDIENTE\]", text)),
        ("No hay rutas internas visibles", not re.search(r"(?:processed|outputs|scripts|MASTER_escrito)[/\\]|\.csv\b", text, re.IGNORECASE)),
        (
            "No hay etiquetas técnicas internas prohibidas",
            not any(
                token.lower() in text.lower()
                for token in [
                    "dry_lot",
                    "uncovered_anaerobic_lagoon",
                    "composting_invessel",
                    "modelo_calculo",
                    "sistema_manejo_ipcc",
                    "n_ex_pct",
                    "n_ex_fraction",
                    "masa_total_kg_eq",
                    "hardcodeado",
                    "auditado",
                ]
            ),
        ),
        ("No hay errores visibles de codificación", not any(marker in text for marker in ["AnÃ", "metodologÃ", "estiÃ", "nitrÃ", "�"])),
        (
            "No reaparecen errores objetivos de los bloques heredados corregidos",
            not any(
                phrase.casefold() in academic_text.casefold()
                for phrase in ACADEMIC_REGRESSION_PHRASES
            ),
        ),
        (
            "Las citas heredadas corregidas corresponden al registro bibliográfico",
            all(
                citation in academic_text
                for citation in (
                    "Vargas Sarmiento (2023)",
                    "Rojas y Elizondo (2020)",
                    "Komakech et al. (2015)",
                    "International Organization for Standardization, 2006",
                )
            )
            and "Sarmiento (2023)" not in academic_text.replace("Vargas Sarmiento (2023)", "")
            and "Rojas (2020)" not in academic_text
            and "Komakech (2015)" not in academic_text,
        ),
        (
            "La primera mención cuantitativa de Jjagwe advierte la discrepancia sin cambiar el contraste",
            all(
                phrase in academic_text
                for phrase in (
                    "El resumen de Jjagwe et al. (2019) imprime emisiones acumuladas",
                    "La cifra impresa de N₂O no coincide con la escala presentada en los resultados del artículo",
                    "39,43 mg N₂O/kg",
                    "sin tratarla como una validación del modelo",
                )
            ),
        ),
        ("Las unidades anuales conservan la tilde", not re.search(r"/(?:ano|aNo)\b", text)),
        ("No hay etapas con decimales", not re.search(r"\b[AB][1-4][,.]0+\b", text)),
        ("No hay delimitadores visibles de ecuaciones", "\\[" not in text and "\\]" not in text and "$$" not in text),
        ("Las ecuaciones formales seleccionadas son objetos OMML", omml_count == expected_equations == 26),
        (
            "Cada ecuación formal tiene definiciones posteriores con símbolos OMML",
            len(definition_paragraphs) == expected_equations
            and inline_omml_count >= expected_equations
            and all(
                paragraph.text.startswith("Donde:")
                and paragraph._p.xpath(".//m:oMath")
                for paragraph in definition_paragraphs
            ),
        ),
        (
            "Las definiciones matemáticas declaran unidades o naturaleza adimensional",
            all(
                any(
                    marker in paragraph.text
                    for marker in ("kg", "L/", "kWh", "m³", "%", "adimensional")
                )
                for paragraph in definition_paragraphs
            ),
        ),
        (
            "No quedan variables con guion bajo en la prosa de las definiciones",
            all("_" not in paragraph.text for paragraph in definition_paragraphs),
        ),
        ("No hay ecuaciones OMML duplicadas", len(normalized_equations) == len(set(normalized_equations))),
        (
            "Las relaciones obligatorias de masa están cubiertas",
            all(token in equation_corpus for token in ("ma1", "mb1", "ma3", "meq,a4", "meq,b2")),
        ),
        (
            "La transformación A1→A2 conserva cálculo por jornada e integración temporal",
            all(token in equation_corpus for token in ("rj", "r―", "m^a2", "fms,fresco,j", "fcenizas,precompostado,j")),
        ),
        ("La conversión de SV a base húmeda es explícita", "fsv,húmeda" in equation_corpus and "svbaseseca100" in equation_corpus),
        ("La inicialización de N total desde masa fresca es explícita", "ntotal,entrada=mfresca" in equation_corpus and "fn,húmeda" in equation_corpus),
        ("La mineralización antecede al TAN disponible", "nmineralizado" in equation_corpus and "fmin" in equation_corpus),
        ("El cierre conjunto de TAN es explícito", "tansalida=tandisponible" in equation_corpus),
        ("Komakech aparece una sola vez y solo para A2", equation_corpus.count("12,8") == 1 and "mnh3,a2" in equation_corpus),
        ("Las relaciones operativas distinguen electricidad y diésel", all(token in equation_corpus for token in ("pmec", "feimn,elec", "vdiésel", "qdiésel", "10−3"))),
        ("M3 no interviene en las ecuaciones", "m3" not in equation_corpus),
        (
            "La masa equivalente no se usa como base de N",
            not any("meq" in eq and ("ntotal" in eq or "tan" in eq) for eq in normalized_equations),
        ),
        (
            "La cobertura documental se vincula con los identificadores metodológicos vigentes",
            {"M11", "M12", "M13", "M14", "M15", "M16", "M02", "N01", "N02", "N03K", "O01", "O02", "C01"} <= trace_ids,
        ),
        (
            "Las ecuaciones recuperadas conservan correspondencia con las fuentes productivas",
            all(
                (
                    "total_depositado = params.estiercol_recolectado_anual / fraccion_recolectada" in mass_source,
                    "remanente = total_depositado - params.estiercol_recolectado_anual" in mass_source,
                    "params.estiercol_recolectado_anual * factor_a2" in mass_source,
                    "return (float(vs_pct_base_seca) / 100.0) * float(fraccion_masa_seca)" in dry_source,
                    "fresh_n_a1 = float(masses[(\"A\", 1)][\"masa_total_kg_eq\"]) * fresh_fraction" in nitrogen_source,
                    "mineralised = (n_total - tan) * p[\"emep_slurry_mineralisation_fraction\"]" in nitrogen_source,
                    "a2_mass / 1000.0 * p[\"komakech_nh3_factor\"] / 1000.0 / KG_N_TO_NH3" in nitrogen_source,
                    "electricity = pump_input_kw * pump_hours" in operational_source,
                    "diesel = tractor_hours * parameters[\"tractor_diesel_l_per_hour\"]" in operational_source,
                    "quantity * float(factors.loc[ident, \"valor\"]) / grams_per_kg" in imn_source,
                )
            ),
        ),
        ("No queda sintaxis LaTeX fuente visible", not re.search(r"\\(?:frac|mathrm|times|sum|left|right)|_\{", text)),
        ("La lista de siglas y abreviaturas está presente", "Lista de siglas y abreviaturas" in text),
        ("La lista de siglas cierra los preliminares", content_index < list_index < body_intro_index),
        ("La lista de siglas deriva del registro y contiene solo usos reales", listed_acronyms == expected_acronyms),
        ("Todas las entradas utilizadas del registro tienen primera aparición válida", first_mentions_ok),
        ("No hay candidatos reales a sigla sin clasificar", not unknown_acronyms),
        ("TAN se identifica como sigla de origen inglés", acronym_by_code("TAN").first_mention in non_list_text),
        ("CIA se desarrolla como Centro de Investigaciones Agronómicas", acronym_by_code("CIA").first_mention in non_list_text),
        ("CIA no se desarrolla como Ciudad de la Investigación", "Ciudad de la Investigación (CIA)" not in text),
        ("ISO se presenta sin atribuirle siglas inglesas", acronym_by_code("ISO").first_mention in non_list_text and "ISO, por sus siglas en inglés" not in text),
        ("EMEP usa su denominación abreviada oficial sin expansión mecánica", acronym_by_code("EMEP").first_mention in non_list_text and "EMEP, por sus siglas en inglés" not in text),
        ("EEA conserva el tratamiento de sigla inglesa", acronym_by_code("EEA").first_mention in non_list_text),
        (
            "No se usa campaña A/B para las alternativas",
            not campaign_scenario_mislabel,
        ),
        ("No quedan anglicismos editoriales acordados", not re.search(r"\b(?:benchmark|ledger|pool|subpool|default|pipeline|proxy|proxies|QA)\b", non_list_text, re.IGNORECASE)),
        ("No quedan formas planas auditadas de unidades o fórmulas", not re.search(r"(?<![\w])(?:m2|m3|kg\s*CO2|g\s*PO4-?3)(?![\w])", non_list_text)),
        ("Las magnitudes de superficie auditadas usan espacio y superíndice", all(value in non_list_text for value in ("15 m²", "60 m²", "81 m²"))),
        ("No quedan m2 o m3 planos junto a magnitudes", not re.search(r"\d\s*m[23](?![\w])", non_list_text)),
        ("Las potencias científicas negativas usan exponentes compuestos", "1,18 × 10⁻⁸" in non_list_text and "2,17 × 10⁻⁹" in non_list_text and not re.search(r"×\s*10\s*\^?[-−]\s*\d+", non_list_text)),
        ("No queda la forma ortográfica incorrecta húmedad", "húmedad" not in non_list_text),
        ("No quedan regresiones gramaticales del normalizador", not any(phrase.casefold() in non_list_text.casefold() for phrase in grammar_regressions)),
        ("Las etiquetas NOx están en español y con notación química", "NOx as NO2" not in non_list_text and "NOx as NO₂" not in non_list_text and "NOx como NO₂" in non_list_text),
        ("Las fórmulas principales conservan notación científica", all(value in non_list_text for value in ("CO₂", "CH₄", "N₂O", "NH₃", "NO₃⁻", "PO₄³⁻", "m²", "m³"))),
        ("El comité asesor completo procede del MASTER", all(name in text and role in text for name, role in committee_from_master(Document(str(MASTER))))),
        ("La portada no usa párrafos vacíos como separadores", not cover_manual_blanks),
        ("La portada distribuye sus bloques mediante espaciado estructural", cover_spacing_pt >= 250),
        ("La portada conserva un único salto al terminar y una cadena indivisible", cover_page_breaks == [len(cover_paragraphs) - 1] and all(paragraph.paragraph_format.keep_with_next for paragraph in cover_nonempty[:-1])),
        ("La numeración de ecuaciones usa tabulaciones estructurales", all(len(paragraph._p.xpath("./w:pPr/w:tabs/w:tab")) == 2 for paragraph in math_paragraphs)),
        ("La Figura 1 representa emisiones en A1–A4 y B1–B2", boundary_svg.count("Emisiones") >= 6),
        ("La prosa antecede a tablas, figuras y todas las ecuaciones", validate_editorial_order(document, expected_tables, expected_figures, expected_equations)),
        ("El MASTER conserva su hash registrado", master_hash_before == master_hash_after == REGISTERED_REFERENCE_SHA256),
        ("La salida está fuera del directorio protegido", MASTER.parent not in OUT_DOCX.parents),
        ("Las fuentes reproducibles del diagrama de fronteras existen", SYSTEM_BOUNDARY_PNG.exists() and SYSTEM_BOUNDARY_SVG.exists()),
        ("Las figuras fotográficas reproducibles existen", all(path.exists() for path in photographic_source.PHOTOGRAPHIC_FIGURES)),
        ("Las figuras insertadas coinciden con las previstas", len(document.inline_shapes) == expected_figures),
        ("Las tablas insertadas coinciden con las previstas", len(document.tables) == expected_tables),
        ("El Escenario A se identifica como operación habitual", "Escenario A" in text and "operación habitual" in text),
        ("El Escenario B se identifica como materializado temporalmente", "Escenario B" in text and "materializarlo temporalmente" in text),
        ("La tanqueta y el cañón tienen funciones distintas", "La tanqueta almacena" in text and "el cañón aplica" in text),
        ("Se distingue el intervalo previo al muestreo", all(term in text for term in ["jueves por la tarde", "lunes por la mañana", "entradas"])),
        ("M1 y M2 se identifican como campañas experimentales elegibles", all(term in text for term in ["En M1, las fotografías de campo", "En M2, las fotografías documentan", "M1 y M2 recibieron igual peso"])),
        (
            "M3 tiene evidencia gravimétrica parcial, pero permanece fuera de la corrida productiva",
            "M3 cuenta con trabajo experimental realizado y evidencia gravimétrica parcial" in text
            and "el paquete analítico todavía no está completo ni validado" in text
            and "M3 no interviene en los datos, parámetros, ecuaciones o resultados presentados" in text,
        ),
        ("La muestra de precompostado se ubica antes de A2", "representa la salida de A1 y la entrada a A2, no una muestra de lombricompost terminado" in text),
        ("La procedencia física de sólidos y líquidos está documentada", all(term in text for term in ["sala de espera", "pila con mayor tiempo de permanencia", "cinco alícuotas consecutivas", "una misma abertura"])),
        ("La distribución de laboratorios es coherente", all(term in text for term in ["LASA determinó el N total del estiércol fresco", "Para el precompostado, el CIA", "El Laboratorio de Bioenergía determinó humedad, materia seca, cenizas y sólidos volátiles"])),
        ("El protocolo del Laboratorio de Bioenergía conserva condiciones confirmadas", all(term in text for term in ["105 °C durante 16 h", "575 °C durante 4 h", "se enfrió el crisol en desecador", "tres réplicas analíticas por muestra compuesta"])),
        ("La evidencia fotográfica posterior no se atribuye a M1 o M2", all(term in text for term in ["Las fotografías fueron tomadas en octubre de 2026", "no se atribuyen a M1 o M2", "ni se incorporan resultados de M3"])),
        ("La identificación instrumental permanece limitada a lo verificable", all(term in text for term in ["OHAUS PR Series", "inscripción OF-22", "Yamato", "F0810CR", "no se infieren números de serie ni exactitudes instrumentales"])),
        ("La figura de muestreo identifica el recipiente, el rastrillo y la conservación", all(term in text for term in ["vaso de precipitados de 150 mL", "rastrillo utilizado", "conservados con hielo", "no muestra las cinco porciones sucesivas"])),
        ("Leitner sustenta el procedimiento adoptado de sólidos volátiles", all(term in text for term in ["El procedimiento se apoyó en Leitner et al. (2020)", "sin atribuirle el carácter de norma universal", "575 °C durante 4 h"])),
        ("Jjagwe sustenta las condiciones adoptadas de sólidos totales", "también fueron empleadas por Jjagwe et al. (2019) para determinar sólidos totales" in text),
        ("La discusión histórica de seis horas no aparece en el manuscrito", "seis horas" not in text.lower()),
        ("Las bases analíticas del precompostado se mantienen separadas", all(term in text for term in ["80 °C durante 48 h", "no fue una determinación de humedad", "gravimetría independiente del Laboratorio de Bioenergía a 105 °C durante 16 h"])),
        ("El N del precompostado no reinicializa A2", "A2 recibió productivamente el N total y el nitrógeno amoniacal total propagados desde A1" in text),
        ("El muestreo líquido no sustituye la frecuencia anual", "Esta condición específica de campaña se mantuvo separada de la frecuencia operativa anual" in text),
        ("Los datos productivos y de contraste se distinguen", all(term in text for term in ["inicializó el N total en A1, A3 y B1", "se conservó como contraste sin reinicializar las cadenas propagadas"])),
        ("La integración conserva la jerarquía y el peso temporal", all(term in text for term in ["réplica analítica, muestra compuesta, promedio de campaña e integración entre campañas", "M1 y M2 recibieron igual peso"])),
        ("La transformación A1→A2 se calcula primero por campaña", "se calculó primero por campaña" in text and "no se construyó a partir de un promedio global previo" in text),
        ("La trazabilidad experimental del cuerpo está presente", all(header in table_headers for header in ["Material", "Procedencia física", "Determinaciones", "Laboratorio", "Relación con el sistema", "Función metodológica"])),
        ("El apéndice experimental contiene diseño y resultados esenciales", all(title in text for title in ["Diseño de muestreo y distribución analítica de las campañas M1–M2", "Resultados experimentales esenciales y función en el modelo"])),
        (
            "El apéndice de balances permite auditar la propagación de N total y TAN",
            all(
                header in table_headers
                for header in [
                    "N total de entrada (kg N/año)",
                    "TAN de entrada (kg N/año)",
                    "N transferido o retornado según EMEP (kg N/año)",
                    "TAN de salida (kg N/año)",
                ]
            ),
        ),
        (
            "El contraste provisional de N está presente en el cuerpo de resultados",
            "5.1.1 Contraste provisional del nitrógeno experimental con el balance modelado"
            in text
            and all(
                header in table_headers
                for header in [
                    "Contraste",
                    "Referencia experimental o derivada",
                    "Estimación modelada",
                    "Diferencia absoluta (modelo − referencia)",
                    "Diferencia relativa",
                ]
            ),
        ),
        (
            "Los valores visibles del contraste coinciden con los productos responsables",
            all(value in text for value in nitrogen_visible_values)
            and all(paragraph in text for paragraph in nitrogen_expected_narrative),
        ),
        (
            "El contraste de N usa redondeo académico sin perder la precisión interna",
            all(
                term in text
                for term in [
                    "Los cálculos conservaron la precisión interna",
                    "una decimal para masas y diferencias relativas",
                    "cuatro decimales para las concentraciones pequeñas",
                    "no representan mayor precisión analítica formal",
                    "se calcularon con la precisión interna antes del redondeo visible",
                ]
            ),
        ),
        (
            "La metodología define bases, diferencias y denominadores del contraste de N",
            all(
                term in text
                for term in [
                    "Para A1 se comparó el N residual modelado después del precomposteo",
                    "Para A3 y B1 se comparó la concentración de N propagado",
                    "la diferencia absoluta se calculó como estimación modelada menos referencia",
                    "La diferencia relativa utilizó la referencia como denominador",
                    "puntos porcentuales de N",
                ]
            ),
        ),
        (
            "Las referencias derivadas no se presentan como mediciones independientes",
            all(
                term in text
                for term in [
                    "La referencia de A1 es una masa de N derivada",
                    "no fue observada directamente",
                    "mezclas anuales teóricas, no descargas medidas",
                ]
            ),
        ),
        (
            "La discusión interpreta A1, aguas verdes y purines sin atribución causal",
            all(
                term in text
                for term in [
                    "6.1.1 Interpretación del contraste experimental del nitrógeno",
                    "concordancia limitada entre ambas construcciones",
                    "puede relacionarse hipotéticamente",
                    "no demuestra una pérdida gaseosa mayor ni una pérdida real total de N",
                    "no fueron identificadas causalmente por el diseño experimental",
                ]
            ),
        ),
        (
            "El manuscrito separa cierre matemático, plausibilidad y validación experimental",
            all(
                term in text
                for term in [
                    "El cierre del balance demuestra coherencia matemática",
                    "evaluación parcial de plausibilidad",
                    "Una validación experimental completa requeriría",
                    "no permiten validar experimentalmente los factores IPCC–EMEP/EEA",
                ]
            ),
        ),
        (
            "El contraste de N queda conectado con las conclusiones y la trazabilidad",
            "Conclusión provisional 6" in text
            and "Conclusiones provisionales 1 y 6" in text
            and "contraste provisional del nitrógeno" in text,
        ),
        (
            "Las masas gestionadas por etapa son visibles",
            all(
                header in table_headers
                for header in ["Masa gestionada (kg eq/año)", "Significado físico"]
            )
            and all(
                term in text
                for term in [
                    "Estiércol fresco recolectado; masa húmeda anual",
                    "Precompostado de entrada; masa húmeda inferida mediante la transformación A1→A2",
                    "no es masa de estiércol medida ni base de N",
                ]
            ),
        ),
        (
            "Las pérdidas físicas de N permiten conciliar el balance por etapa",
            all(
                header in table_headers
                for header in [
                    "NH₃-N (kg N/año)",
                    "NOx-N (kg N/año)",
                    "N₂-N (kg N/año)",
                    "N₂O-N directo (kg N/año)",
                    "N perdido en agua durante el manejo (kg N/año)",
                    "N por lixiviación o escorrentía (kg N/año)",
                    "Base de TAN para las pérdidas",
                ]
            ),
        ),
        (
            "Las rutas de emisiones se presentan de forma desagregada por etapa",
            all(
                header in table_headers
                for header in [
                    "N₂O directo (kg/año)",
                    "N₂O indirecto por volatilización (kg/año)",
                    "N₂O indirecto por lixiviación (kg/año)",
                    "NH₃ (kg/año)",
                    "NO₃⁻ (kg/año)",
                ]
            ),
        ),
        (
            "Las contribuciones climáticas de manejo, electricidad y diésel permanecen separadas",
            all(
                header in table_headers
                for header in [
                    "Manejo del estiércol (kg CO₂-eq/año)",
                    "Electricidad (kg CO₂-eq/año)",
                    "Diésel (kg CO₂-eq/año)",
                ]
            ),
        ),
        (
            "Las emisiones físicas de la combustión del diésel son visibles",
            all(term in text for term in ["kg/año de CO₂ fósil", "kg/año de CH₄ fósil", "kg/año de N₂O en cada escenario"]),
        ),
        (
            "La inconsistencia interna de N₂O en Jjagwe se declara sin cambiar el valor aprobado",
            all(
                term in text
                for term in [
                    "3,943 × 10⁻⁵ g/kg",
                    "0,03943 mg/kg",
                    "39,43 mg/kg",
                    "no modifica el inventario productivo de A2",
                ]
            ),
        ),
        ("La identificación instrumental no añade modelos no confirmados", all(term in text for term in ["Elementar Vario Macro Cube", "inscripción OF-22", "no se interpreta como fabricante ni como confirmación independiente del modelo", "no se infieren números de serie ni exactitudes instrumentales"])),
        ("A1 se describe sin precisión falsa", "21 días" in text and "tres a cuatro semanas" in text),
        ("A2 se describe como operación regular posterior a A1", "13 semanas" in text and "operación regular" in text and "después de A1" in text),
        ("No se atribuye una muestra de lombricompost terminado", "no muestreó lombricompost terminado" in text),
        ("El MCF se identifica como aproximación no medida a tres días", "MCF de 38 %" in text and "aproximación conservadora del IPCC" in text and "No corresponde a una medición específica" in text),
        ("El marco teórico separa inventario, modelado de emisiones y evaluación de impactos", all(term in text for term in ["El inventario reúne datos de actividad", "El modelado de emisiones relaciona esos datos", "La evaluación de impactos se realiza después"])),
        ("El marco teórico distingue factores metodológicos de datos de actividad", all(term in text for term in ["son datos de actividad", "cumplen una función metodológica", "no constituyen mediciones directas de la lechería"])),
        ("El IPCC se presenta con sus funciones activas", all(term in text for term in ["B₀ expresa", "EF₃ relaciona", "EF₁ cumple", "EF₄ transforma", "EF₅ se aplica", "FracLEACH representa"])),
        ("EMEP/EEA complementa y no sustituye al IPCC", all(term in text for term in ["Esta guía conjunta no sustituye al IPCC", "nitrógeno amoniacal total constituye la base de actividad", "almacenamiento líquido", "aplicación al suelo"])),
        ("Komakech permanece acotado a NH₃ de A2", all(term in text for term in ["A2 constituye una excepción acotada", "masa húmeda de residuo que ingresa a la etapa", "no sustituye las aproximaciones EMEP/EEA", "no reinicializa las reservas propagadas"])),
        ("EF 3.1 se describe como caracterización y no como generación de emisiones", all(term in text for term in ["pertenece a la fase de Evaluación del Impacto del Ciclo de Vida", "flujo elemental por factor de caracterización", "EF 3.1 no estima ni genera las emisiones"])),
        ("Python conserva la responsabilidad de los cálculos del ACV", all(term in text for term in ["Esta relación se implementó de forma reproducible en Python", "Python permaneció como fuente de verdad del inventario"])),
        (
            "SimaPro se limita a la verificación independiente documentada",
            all(
                term in text
                for term in [
                    "SimaPro no se utilizó para construir el inventario ni para sustituir esos cálculos",
                    "nueve combinaciones activas de flujo, compartimento y categoría",
                    "cinco procesos unitarios de 1 kg",
                    "No quedó ninguna discrepancia científica sin resolver",
                ]
            ),
        ),
        (
            "La verificación unitaria conserva su alcance y clasificación",
            all(
                term in text
                for term in [
                    "siete resultados de categoría observables",
                    "Seis resultados recibieron clasificación A",
                    "13,5 mol N-eq frente al factor 13,47 mol N-eq/kg NH₃",
                    "clasificación B por redondeo de presentación",
                ]
            ),
        ),
        (
            "Las seis comparaciones agregadas proceden de los registros estructurados",
            all(
                value in text
                for column in ("Python", "SimaPro", "Diferencia (SimaPro − Python)")
                for value in aggregate_academic[column]
            )
            and simapro_aggregate_comparison()["clasificacion_A_H"].eq("A").all(),
        ),
        (
            "El subtotal climático SimaPro no se confunde con el total del ACV",
            all(
                term in text
                for term in [
                    "el valor climático comparado corresponde exclusivamente al subtotal caracterizable con EF 3.1",
                    "La contribución eléctrica agregada del IMN está excluida de ambos lados",
                    "no equivale al cambio climático total publicado por el ACV",
                ]
            ),
        ),
        (
            "La interpretación de la concordancia permanece delimitada",
            all(
                term in text
                for term in [
                    "permite afirmar únicamente que",
                    "no valida el inventario",
                    "Tampoco comprende M3",
                ]
            ),
        ),
        (
            "Las recomendaciones separan cierre del TFG, investigación futura y evaluación del manejo",
            all(
                term in recommendations_text
                for term in [
                    "8.1 Comprobaciones necesarias para concluir el estudio actual",
                    "constituye una actividad pendiente del TFG, no una línea de investigación posterior",
                    "8.2 Recomendaciones para futuras investigaciones",
                    "8.3 Evaluación de posibles mejoras de manejo",
                ]
            )
            and recommendations_text.index("actividad pendiente del TFG")
            < recommendations_text.index("8.2 Recomendaciones para futuras investigaciones"),
        ),
        (
            "La incertidumbre necesaria para el cierre se distingue del análisis posterior",
            all(
                term in recommendations_text
                for term in [
                    "primera evaluación determinística de MCF y B₀",
                    "debe repetirse después de integrar M3",
                    "análisis probabilístico más amplio corresponde a una investigación posterior",
                    "sin sustituir la repetición determinística requerida sobre la corrida definitiva",
                ]
            ),
        ),
        (
            "La sensibilidad determinística provisional está incorporada y delimitada",
            all(
                term in text
                for term in [
                    "4.9 Evaluación determinística de sensibilidad",
                    "5.6 Resultados de la sensibilidad determinística",
                    "MCF crítico",
                    "no constituye una medición del sistema",
                    "no es un intervalo de confianza",
                    "PROVISIONAL M1–M2",
                ]
            ),
        ),
        (
            "Las propuestas experimentales priorizan variables según impactos e incertidumbres",
            all(
                term in recommendations_text
                for term in [
                    "Como primera prioridad experimental",
                    "Las variables principales son el flujo de CH₄",
                    "Como segunda prioridad",
                    "Las variables principales son la volatilización de NH₃",
                    "La masa total, el N total y el nitrógeno amoniacal total son las variables principales",
                    "A3 aportó 53,9 %",
                    "B1 aportó 82 %",
                    "A4 aportó 70,6 %",
                    "B2 aportó 93,1 %",
                    "62,9 % de la eutrofización terrestre",
                    "A1 concentró 47,4 %",
                ]
            ),
        ),
        (
            "La comparación de escenarios no prescribe prematuramente una alternativa",
            all(
                term in recommendations_text
                for term in [
                    "continuar la comparación",
                    "no sustentan todavía la selección definitiva de uno de ellos",
                    "debe considerar los resultados finales del ACV",
                ]
            )
            and "conviene conservar la separación" not in recommendations_text,
        ),
        (
            "Las recomendaciones no contienen tareas informáticas o editoriales",
            not any(
                term.casefold() in recommendations_text.casefold()
                for term in [
                    "Python",
                    "SimaPro",
                    "repositorio",
                    "pipeline",
                    "tablas, figuras y documentos",
                    "portada",
                    "PDF de entrega",
                ]
            ),
        ),
        ("SimaPro no sustituye ni reconstruye el ACV calculado en Python", all(term in text for term in ["no como fuente sustitutiva del inventario o de los resultados calculados en Python", "Tampoco reconstruyó las etapas A1–A4 y B1–B2"])),
        ("Los factores IMN conservan funciones diferenciadas", all(term in text for term in ["Para la electricidad se utiliza un factor agregado de consumo", "Para el diésel se emplean factores físicos de combustión", "sí se caracterizan posteriormente con EF 3.1"])),
        ("No se presenta 3,5 días como parámetro canónico", "3,5 días" not in text and "3.5 días" not in text),
    ]

    labels = [
        paragraph.text.strip()
        for paragraph in document.paragraphs
        if re.fullmatch(r"(?:Tabla|Figura) \d+", paragraph.text.strip())
    ]
    checks.append(("No hay rótulos duplicados", len(labels) == len(set(labels))))
    checks.append(("La numeración global de tablas es continua", sorted(int(x.split()[1]) for x in labels if x.startswith("Tabla")) == list(range(1, expected_tables + 1))))
    checks.append(("La numeración global de figuras es continua", sorted(int(x.split()[1]) for x in labels if x.startswith("Figura")) == list(range(1, expected_figures + 1))))
    equation_numbers = [
        int(match.group(1))
        for paragraph in document.paragraphs
        if paragraph._p.xpath(".//m:oMath")
        and (match := re.fullmatch(r"\s*\((\d+)\)", paragraph.text))
    ]
    checks.append(("La numeración global de ecuaciones es continua", equation_numbers == list(range(1, expected_equations + 1))))
    checks.append(("Las tablas no duplican columnas de etapa", not ({"Etapa", "Nombre de etapa"} <= set(table_headers))))

    paragraph_text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    clause_text = re.split(r"(?<=[.!?])\s+", paragraph_text)
    table_rows = [" ".join(cell.text for cell in row.cells) for table in document.tables for row in table.rows]
    clauses_without_b = [
        re.sub(r"\bB[12]:.*$", "", clause, flags=re.IGNORECASE)
        for clause in clause_text + table_rows
    ]
    scenario_a_mislabel = any(
        re.search(r"\bA[1-4]:", clause)
        and re.search(r"\bpur[ií]n(?:es)?\b", clause, flags=re.IGNORECASE)
        for clause in clauses_without_b
    )
    checks.append(("No se asocian purines con etapas del Escenario A", not scenario_a_mislabel))

    numeric_scope = manuscript_text + "\n" + "\n".join(table_rows)
    figure_numeric_text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted(FIG_DIR.glob("*.svg"))
    )
    checks.extend(
        [
            (
                "La política científica evita decimales excesivos no justificados",
                not re.search(r"\d+,\d{7,}", numeric_scope),
            ),
            (
                "Los resultados pequeños no nulos permanecen visibles en notación científica",
                "5,955 × 10⁻⁴" in manuscript_text
                and "−1,99 × 10⁻⁵" in numeric_scope,
            ),
            (
                "No se muestran ceros negativos",
                not re.search(r"(?<!\d)[−-]0(?:,0+)?(?:\s|$)", numeric_scope),
            ),
            (
                "La dispersión experimental se identifica sin presentarla como incertidumbre expandida",
                "media ± desviación estándar entre campañas" in numeric_scope
                and "no constituye una incertidumbre expandida" in numeric_scope,
            ),
            (
                "La comparación Python–SimaPro conserva la precisión observada y diferencias no nulas",
                "3\u00a0167,9045" in numeric_scope
                and "−1,99 × 10⁻⁵" in numeric_scope
                and not re.search(r"\d+[,.]\d{8,}", "\n".join(aggregate_academic.astype(str).to_numpy().flatten())),
            ),
            (
                "Los ejes de las figuras usan coma decimal en sus etiquetas numéricas",
                not re.search(r">\s*[−-]?\d+\.\d+\s*<", figure_numeric_text),
            ),
            (
                "Años, campañas y códigos de etapa permanecen como identificadores exactos",
                all(value in numeric_scope for value in ("2025", "2026", "M1", "M2", "A1", "B2")),
            ),
        ]
    )

    failures = [name for name, passed in checks if not passed]
    status = "PASS" if not failures else "FAIL"
    lines = [
        "# Validación del documento integral provisional",
        "",
        f"- Estado general: **{status}**.",
        f"- Documento: `{OUT_DOCX.name}`.",
        f"- Tablas con numeración global: {expected_tables}.",
        f"- Figuras con numeración global: {expected_figures}.",
        f"- Ecuaciones con numeración global: {expected_equations}.",
        f"- Entradas conservadas en el registro bibliográfico: {len(reference_registry)}.",
        f"- Referencias citadas incluidas en la bibliografía visible: {expected_references}.",
        f"- SHA-256 del MASTER antes: `{master_hash_before}`.",
        f"- SHA-256 del MASTER después: `{master_hash_after}`.",
        "",
        "## Comprobaciones",
        "",
    ]
    lines.extend(f"- {'PASS' if passed else 'FAIL'} — {name}." for name, passed in checks)
    lines.extend(
        [
            "",
            "## Auditoría de siglas y abreviaturas",
            "",
            f"- Entradas registradas y utilizadas: {len(expected_acronyms)}.",
            f"- Candidatos no registrados: {', '.join(unknown_acronyms) if unknown_acronyms else 'ninguno'}.",
            f"- Exclusiones clasificadas disponibles: {len(IGNORED_ACRONYM_CANDIDATES)}.",
            "",
            "## Alcance de la validación",
            "",
            "- La validación comprueba estructura, objetivos, identificación provisional, integridad del paquete, numeración editorial, rutas visibles, figuras, tablas e integridad del MASTER.",
            "- La validación comprueba además la política de precisión numérica: ausencia de decimales excesivos, cero negativo y pérdida de magnitudes pequeñas; tratamiento explícito de la dispersión experimental; coherencia Python–SimaPro; identificadores exactos; y coma decimal en figuras.",
            "- La revisión visual y la validación científica supervisora permanecen separadas de estas comprobaciones programáticas.",
            "- La bibliografía visible contiene únicamente las referencias citadas; las candidatas no utilizadas permanecen gobernadas en el registro integral.",
        ]
    )
    OUT_VALIDATION.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if failures:
        raise RuntimeError(f"Falló la validación del documento integral: {failures}")


def main() -> None:
    require_manuscript_inputs(PROVISIONAL_LABEL)
    validate_inputs()
    master_hash_before = sha256_file(MASTER)
    table_count, figure_count, equation_count, reference_count = build_document()
    master_hash_after = assert_reference_docx_intact(MASTER, master_hash_before)
    validate_document(
        master_hash_before,
        master_hash_after,
        table_count,
        figure_count,
        equation_count,
        reference_count,
    )
    results_source.write_readme(master_hash_before, master_hash_after)
    results_source.write_ef31_validation(master_hash_before, master_hash_after)
    print(f"Documento integral generado: {OUT_DOCX.relative_to(ROOT)}")
    print(f"Validación generada: {OUT_VALIDATION.relative_to(ROOT)}")
    print(f"MASTER sin cambios: {master_hash_after}")


if __name__ == "__main__":
    main()
