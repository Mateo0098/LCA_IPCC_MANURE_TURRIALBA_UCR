"""Ensamblaje reproducible de los capítulos académicos de la corrida M3."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from docx.table import Table
from docx.text.paragraph import Paragraph

import generate_conclusions_docx as conclusions_source
import generate_integral_photographic_figures as photographic_source
import generate_methodology_docx as methodology_source
import generate_results_docx as results_validation
import m3_results_content as results_source
from academic_acronyms import ACRONYMS, acronym_is_used, unregistered_acronym_candidates, used_acronyms
from academic_text_utils import clean_academic_label, find_campaign_unit_corruptions
from academic_word_math import add_symbol_definitions, latex_to_omml
from acv_experimental_inputs import require_manuscript_inputs
from m3_document_validation import (
    CHAPTERS, INTEGRAL_FILENAME, INTEGRAL_VALIDATION, write_document_index,
)
from master_word_format import apply_master_format, finalize_document_format
from reference_docx_utils import assert_reference_docx_intact, get_reference_docx_path, sha256_file
from scientific_numeric_presentation import significant


ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "MASTER_escrito" / "TFG_ACV_Estiercol_MASTER.docx"
REFERENCES = ROOT / "docs" / "REFERENCIAS_TFG.md"
OUT_DIR = ROOT / "outputs" / "documentos_tfg"
OUT_DOCX = OUT_DIR / INTEGRAL_FILENAME
OUT_VALIDATION = OUT_DIR / INTEGRAL_VALIDATION
VERSION_LABEL = "Versión con M3 en revisión académica"
EXPECTED_HEADINGS = (
    "1. Introducción",
    "2. Marco teórico y antecedentes",
    "3. Objetivos",
    "4. Metodología",
    "5. Resultados",
    "6. Discusión",
    "7. Conclusiones",
    "8. Recomendaciones",
    "9. Referencias",
    "Apéndices",
)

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
    "NRCS2013",
    "RojasElizondo2020",
    "Salazar2012",
    "SanchezBrenes2026",
    "VargasSarmiento2023",
    "VanderZaag2013",
    "VanderZaag2018",
    "Zhou2017",
} | methodology_source.REFERENCE_KEYS | set(results_source.REFERENCE_KEYS)


INTERNAL_CANDIDATE_REFERENCE_KEYS = {
    "Anton2004",
    "Cordero2013",
    "Ecobilan1999",
    "Komakech2014",
}


# El MASTER es una referencia protegida y no se corrige directamente. Estos
# reemplazos recogen las correcciones académicas y bibliográficas del integral.
MASTER_PARAGRAPH_OVERRIDES = {
    28: (
        "El Instituto Nacional de Estadística y Censos (INEC, 2024) estimó que en 2023 el hato bovino "
        "de Costa Rica era de 1\u00a0510\u00a0563 cabezas. El ganado de leche y el de doble propósito "
        "representaban en conjunto el 40,2 % del hato. Una estimación de la Cámara Nacional de "
        "Productores de Leche, difundida por Garza (2021), situaba en unas 26\u00a0000 las fincas vinculadas "
        "al sector lácteo."
    ),
    29: (
        "En las lecherías con pastoreo, solo una parte de las heces y la orina que el ganado excreta a "
        "lo largo del día se recoge en las instalaciones. Esa fracción depende del tiempo que los "
        "animales permanecen en ellas antes y durante el ordeño. El agua de lavado y la lluvia que se "
        "incorporan a las excretas aumentan el volumen de purín que debe manejarse (Salazar Sperberg, "
        "2012)."
    ),
    30: (
        "El purín también puede contener restos de alimento balanceado y material de cama (Rojas-Molina "
        "y Elizondo-Salazar, 2020). Su aplicación en pasturas permite aprovechar los nutrientes de las "
        "excretas. En la región Pacífico Central de Costa Rica, el Ministerio de Agricultura y "
        "Ganadería (MAG, 2018) documentó el diseño de sistemas de riego con purines en fincas lecheras "
        "de Monteverde y un aumento en la oferta de pasto asociado a su uso."
    ),
    31: (
        "El Instituto Meteorológico Nacional (IMN, 2021) documentó que los productores de leche de "
        "Costa Rica recurrían cada vez más al riego de pasturas con purines. Durante el almacenamiento "
        "de purines bovinos y porcinos se emiten amoníaco y gases de efecto invernadero (GEI), en "
        "cantidades que varían según las condiciones de almacenamiento (Kupper et al., 2020)."
    ),
    32: (
        "La técnica de aplicación también influye en las pérdidas de nitrógeno. Hou et al. (2015) "
        "compararon medidas de mitigación en distintas etapas del manejo del estiércol y observaron "
        "menores emisiones de amoníaco con la aplicación en bandas que con la aplicación superficial de "
        "referencia. En ensayos de campo, los suelos fertilizados con estiércol emitieron, en promedio, "
        "más óxido nitroso que los que recibieron únicamente fertilizante nitrogenado sintético (Zhou "
        "et al., 2017)."
    ),
    33: (
        "Además de las emisiones atmosféricas, la aplicación directa de estiércol y el compostaje al "
        "aire libre pueden contribuir a la contaminación del suelo y de las aguas subterráneas y a la "
        "eutrofización. Baek et al. (2020) señalan estos riesgos al presentar su estudio sobre la "
        "producción de metano mediante codigestión anaerobia."
    ),
    34: (
        "Otra opción para aprovechar la fracción sólida es el lombricompostaje. Garro Alfaro (2017) "
        "recomienda precompostar la mezcla de estiércol y residuos vegetales y dejarla enfriar antes de "
        "alimentar a las lombrices. El humus resultante aporta nutrientes y su actividad microbiana "
        "favorece la disponibilidad de minerales para las plantas. En Uganda, Komakech et al. (2016) "
        "midieron concentraciones de metano, óxido nitroso y amoníaco en reactores de lombricompostaje "
        "y estimaron los factores de emisión de estos gases."
    ),
    35: (
        "En Costa Rica, la gestión del estiércol aportó 206,6 de los 2\u00a0962,8 Gg de CO₂ equivalente "
        "emitidos por el sector agrícola en 2017, es decir, el 7,0 % de las emisiones de GEI del "
        "sector. Ese año, el ganado de leche aportó 0,214 de los 1,841 Gg de CH₄ emitidos por la "
        "gestión del estiércol de todas las especies ganaderas, lo que representó el 11,6 % del metano "
        "de esa categoría (IMN, 2021)."
    ),
    36: (
        "El costo de alimentar al ganado motiva la búsqueda de alternativas para producir forraje. "
        "Según una estimación de instituciones y universidades públicas divulgada por Barrantes "
        "Calderón (2019), la alimentación representaba el 52 % de los costos de producción de leche. En "
        "la Finca Santa Lucía de la Universidad Nacional, se transformaban las excretas en abono para "
        "los pastos (Barrantes Calderón, 2019). En Turrialba, Fernández Mora (2014) informó que la "
        "finca comercial del Centro Agronómico Tropical de Investigación y Enseñanza redujo en un 50 % "
        "la factura de fertilizantes químicos en las áreas con fertirriego."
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
        "El Ministerio de Medio Ambiente y Medio Rural y Marino (2010) caracteriza las excretas "
        "ganaderas por su contenido de materia seca (MS), materia orgánica (MO), macronutrientes y "
        "micronutrientes, así como por la posible presencia de metales pesados y pesticidas. La "
        "composición varía con la especie, la edad del animal, la alimentación y la limpieza de las "
        "instalaciones. El contenido de MS condiciona la elección del sistema de manejo y "
        "almacenamiento."
    ),
    51: (
        "En las explotaciones lecheras, el diseño del alojamiento, la cantidad y el tipo de material de "
        "cama y la frecuencia de limpieza influyen en la consistencia de las excretas. Su fluidez "
        "condiciona la forma de retirarlas, transportarlas y almacenarlas (Callejo Ramos, 2020)."
    ),
    52: (
        "El Servicio de Conservación de Recursos Naturales de los Estados Unidos "
        "(NRCS, por sus siglas en inglés; 2013, apartado 651.1101) distingue cuatro consistencias "
        "del estiércol según su comportamiento durante el manejo. El estiércol puede ser sólido, "
        "semisólido, en forma de purín o líquido. En el material semisólido, el contenido de sólidos "
        "totales puede variar del 10 % a cerca del 22 % según la especie. Este intervalo orienta la "
        "selección de equipos de manejo y no define los límites de las rutas del ACV."
    ),
    53: (
        "Callejo Ramos (2020) distingue el estiércol sólido del purín por su fluidez. El estiércol "
        "sólido comprende heces y orina, con o sin restos de cama, que no fluyen por gravedad ni "
        "admiten bombeo. El purín es una mezcla líquida de heces y orina que puede incluir agua y "
        "restos de cama. Según esta definición, contiene hasta un 12 % de MS, fluye por gravedad y "
        "puede bombearse."
    ),
    54: (
        "Las aguas verdes proceden del lavado de los andenes de la sala de ordeño y del corral de "
        "espera. Su volumen depende de la superficie lavada, del método y el equipo de limpieza y de "
        "las prácticas del personal. Callejo Ramos (2020) señala un intervalo de 2,5 a 4 L/m² de "
        "superficie lavada por ordeño. En este estudio se utilizó el volumen de lavado de la lechería "
        "de Turrialba descrito en la sección 4.8."
    ),
    58: (
        "En el lombricompostaje, las lombrices y los microorganismos transforman los residuos orgánicos "
        "en un abono rico en nutrientes para las plantas. Además del lombricompost, se obtiene biomasa "
        "de lombrices que puede utilizarse como fuente de proteína en la alimentación animal (Komakech "
        "et al., 2016). Entre sus posibles usos se encuentran la alimentación de aves y la acuicultura "
        "(Jjagwe et al., 2019)."
    ),
    61: (
        "Rojas-Molina y Elizondo-Salazar (2020) evaluaron el uso de purines como fuente de nutrientes "
        "para el pasto Taiwán en la Estación Experimental Alfredo Volio Mata, en Ochomogo, Cartago. En "
        "ese ensayo extrajeron los purines de un tanque de recolección. En otros sistemas de manejo, el "
        "bombeo permite trasladar el purín de fosas interiores a depósitos exteriores (Callejo Ramos, "
        "2020). Esta operación de trasvase es distinta de la aplicación por riego en pasturas descrita "
        "para Costa Rica (IMN, 2021). En la lechería de Turrialba, el escenario A comprende la "
        "aplicación de aguas verdes y el escenario B representa la alternativa de aplicar purines."
    ),
    64: (
        "La perspectiva «de la cuna a la tumba» abarca desde la obtención de las materias primas hasta "
        "el destino final de los residuos (Curran, 2013). Al considerar juntas las etapas del ciclo de "
        "vida se puede reconocer cuándo la reducción de una carga ambiental en una etapa desplaza parte "
        "de esa carga a otra (Scientific Applications International Corporation, 2006)."
    ),
    65: (
        "La Organización Internacional de Normalización (ISO) distingue cuatro fases interrelacionadas "
        "en la norma ISO 14040 (International Organization for Standardization, 2006a). La norma ISO "
        "14044 establece requisitos y orientaciones para desarrollarlas (International Organization for "
        "Standardization, 2006b)."
    ),
    66: (
        "En la primera fase se definen el objetivo y el alcance. La unidad funcional cuantifica la "
        "función que se compara y los límites del sistema determinan qué procesos se incluyen (European "
        "Commission, 2010, apartados 6.4 y 6.6). En Turrialba, la unidad funcional es 1 kg de estiércol "
        "fresco manejado. La comparación comienza con el depósito del estiércol en la sala y comprende "
        "el manejo de los sólidos y líquidos hasta la aplicación de estos últimos en pasturas, con "
        "el bombeo del agua de lavado y el uso del tractor que acciona el cañón de riego. Se excluyen "
        "la producción de leche, la construcción de infraestructura, el transporte vial y los efectos "
        "agronómicos posteriores a la aplicación."
    ),
    67: (
        "En la segunda fase, el análisis del inventario del ciclo de vida (ICV) cuantifica las entradas "
        "de materiales, agua y energía y las salidas de productos, residuos y emisiones dentro de esos "
        "límites (Scientific Applications International Corporation, 2006). En el manejo del estiércol, "
        "por ejemplo, el inventario registra la masa de metano emitida en cada etapa."
    ),
    68: (
        "La tercera fase, la evaluación del impacto del ciclo de vida (EICV), requiere seleccionar las "
        "categorías de impacto, sus indicadores y los modelos de caracterización. La clasificación "
        "asigna cada flujo del inventario a las categorías pertinentes. La caracterización aplica los "
        "factores correspondientes y suma las contribuciones a cada indicador. Así, la masa de metano "
        "contribuye al indicador de cambio climático en equivalentes de dióxido de carbono. La "
        "normalización respecto a un valor de referencia externo y la ponderación son opcionales "
        "(European Commission, 2010, apartados 6.7 y 8)."
    ),
    69: (
        "En la cuarta fase se interpretan los resultados a la luz del objetivo y de las limitaciones del "
        "estudio. El análisis de sensibilidad por escenarios permite comprobar si las conclusiones "
        "cambian al variar supuestos concretos. El análisis probabilístico de incertidumbre, en cambio, "
        "propaga distribuciones de los datos de entrada para estimar la distribución de los resultados "
        "(European Commission, 2010, apartado 9.3.3 y anexo 16). En este estudio se evaluó la "
        "sensibilidad mediante variaciones determinísticas, como se describe en la sección 4.21."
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
    79: (
        "El compostaje y el lombricompostaje permiten recuperar nutrientes de los residuos orgánicos, "
        "pero ambos emiten gases de efecto invernadero. Lim et al. (2016) señalan que la aireación "
        "intermitente y la incorporación de materiales estructurantes pueden reducir las emisiones del "
        "compostaje. En el lombricompostaje también influye la abundancia de lombrices."
    ),
    80: (
        "Komakech et al. (2015) compararon tratamientos para ciudades del África subsahariana desde la "
        "recepción de una tonelada de residuo biodegradable libre de impurezas hasta la aplicación del "
        "abono en campo. En el escenario I, la digestión anaeróbica (DA) presentó los menores valores en "
        "los tres indicadores. Las diferencias calculadas a partir de la tabla 6 "
        "del artículo (p. 109), expresadas como lombricompostaje menos DA, fueron de +104,0 kWh/t en "
        "uso neto de energía, +28,6 kg CO₂-eq/t en potencial de calentamiento global y "
        "+126,4 g PO₄³⁻-eq/t en eutrofización."
    ),
    81: (
        "Los saldos negativos de energía y calentamiento global de la DA reflejan los créditos por "
        "sustituir electricidad generada con combustible pesado por electricidad del biogás y "
        "fertilizantes minerales por nutrientes del digestato. Con pérdidas elevadas de metano, la DA "
        "perdió su ventaja climática frente al lombricompostaje. Los autores destacaron la facilidad de "
        "implementar el compostaje y su menor impacto climático frente al depósito en vertedero "
        "(Komakech et al., 2015)."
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
        "En una jornada de abril de 2014, Komakech et al. (2016) tomaron muestras de gas en cada uno de "
        "los tres reactores de lombricompostaje de Uganda a las 09:00 y las 11:00, antes de la "
        "alimentación del mediodía, y a las 14:00 y las 17:00, después de ella. Midieron las "
        "concentraciones de CH₄, N₂O y NH₃. El flujo de aire era demasiado bajo para medirlo "
        "directamente, por lo que infirieron el caudal a partir del índice de respiración dinámica."
    ),
    84: (
        "A partir de las concentraciones medidas y del caudal estimado, los autores calcularon factores "
        "de emisión de 10,8 g de CH₄, 62,3 g de N₂O y 12,8 g de NH₃ por megagramo de residuos "
        "orgánicos. El lombricompostaje mostró un desempeño favorable en cambio climático y "
        "eutrofización, aunque la disposición inadecuada del abono podía aumentar el riesgo de "
        "eutrofización. Los cuatro muestreos de un solo día no permitieron determinar cómo variaban las "
        "emisiones entre las etapas del ciclo en esos reactores."
    ),
    86: (
        "El resumen de Jjagwe et al. (2019) imprime emisiones acumuladas de 102 g CO₂/kg de residuo, "
        "7,6 g CH₄/kg de residuo y 3,943 × 10⁻⁵ g N₂O/kg de residuo en base seca, además de indicar que "
        "no se detectó NH₃. La cifra impresa de N₂O no coincide con la escala presentada en los "
        "resultados del artículo. Las secciones 4.20 y 6.1 explican la discrepancia y la elección de "
        "39,43 mg N₂O/kg de materia seca para el contraste, sin tratarla como una "
        "validación del modelo. En comparación con otros métodos de manejo, el lombricompostaje mostró "
        "potencial para conservar nutrientes y reducir emisiones de gases de efecto invernadero. Estos "
        "resultados son relevantes porque los datos de emisiones y distribución de nutrientes pueden "
        "ser útiles para gestores de residuos, especialistas ambientales y responsables de políticas "
        "públicas, así como para la aplicación de la metodología de ACV."
    ),
    87: (
        "En Noruega, Macktoobian (2024) evaluó la producción de 1 kg de lombricompost a partir de "
        "material digerido. Los límites declarados abarcaron desde el transporte del material de una "
        "planta de biogás hasta la entrega del producto envasado en la finca. Por la proximidad de las "
        "instalaciones, el cálculo omitió los transportes. Con el método ReCiPe de punto medio, el autor "
        "estimó un potencial de calentamiento global de 0,10999 kg CO₂-eq por kilogramo de producto. La "
        "comparación con un fertilizante mineral por masa de producto no demuestra que ambos aporten la "
        "misma cantidad de nutrientes disponibles para el cultivo."
    ),
    100: (
        "La lechería de la Sede del Atlántico se ubicó aproximadamente a 630 m s. n. m., en las "
        "coordenadas 9°54'12,5\" N y 83°40'16,6\" O del sistema WGS84. Para la región de Turrialba, "
        "Calderón Araya y Chaves Solera (2020) informaron una precipitación total anual promedio "
        "de 2\u00a0375,6 mm en el período 2016–2019. Las medias mensuales de temperatura máxima "
        "en abril, mayo y junio fueron de 28,2 °C, 28,5 °C y 28,3 °C, respectivamente. "
        "Estos promedios regionales no describen las condiciones de cada jornada de muestreo. "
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


def master_text(document: Document, index: int) -> str:
    value = document.paragraphs[index].text.strip()
    if not value:
        raise RuntimeError(f"El párrafo {index} esperado del MASTER está vacío.")
    return value


def add_text(document: Document, paragraphs: list[str]) -> None:
    for value in paragraphs:
        document.add_paragraph(clean_academic_label(value), style="Normal")


def add_master_paragraphs(document: Document, master: Document, indexes: range | list[int]) -> None:
    for index in indexes:
        original = master.paragraphs[index].text.strip()
        value = MASTER_PARAGRAPH_OVERRIDES.get(index, original)
        if index in MASTER_PARAGRAPH_OVERRIDES and value == original:
            raise RuntimeError(
                f"La corrección académica gobernada del párrafo {index} no produjo cambios."
            )
        if index == 74:
            value = value.replace(
                "Directrices del IPCC",
                "Directrices del Grupo Intergubernamental de Expertos sobre el Cambio Climático "
                "(IPCC, por sus siglas en inglés)",
                1,
            )
        elif index == 85:
            value = value.replace(
                "Jjagwe et al. (2019) realizaron mediciones a lo largo de todo un ciclo de compostaje "
                "con una duración de 12 semanas.",
                "Para estudiar esa variación, Jjagwe et al. (2019) midieron los gases al final de las "
                "semanas 4, 8 y 12 de cada uno de cuatro ciclos de lombricompostaje.",
                1,
            )
        value = re.sub(r"(?<=\d)%", " %", value)
        if index == 85:
            before, species, after = clean_academic_label(value).partition("Eudrilus euginea")
            if not species:
                raise RuntimeError("Cambió el nombre de la lombriz en el pasaje de Jjagwe.")
            paragraph = document.add_paragraph(before, style="Normal")
            paragraph.add_run("Eudrilus eugeniae").italic = True
            paragraph.add_run(after)
        elif value:
            add_text(document, [value])


def add_chapter(document: Document, title: str) -> None:
    heading = document.add_heading(title, level=1)
    heading.paragraph_format.page_break_before = True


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
    first_page_header.paragraphs[0].text = VERSION_LABEL
    first_page_header.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    first_page_footer = first_section.first_page_footer
    first_page_footer.is_linked_to_previous = False
    first_page_footer.paragraphs[0].clear()

    first_footer = first_section.footer
    first_footer.is_linked_to_previous = False
    add_page_field(first_footer.paragraphs[0])
    for section in document.sections[1:]:
        section.different_first_page_header_footer = False
        section.footer.is_linked_to_previous = True


def generate_system_boundary_figure(destination: Path) -> None:
    """Reconstruye las fronteras vigentes de ambos escenarios desde código."""

    def box(axis, x, y, width, height, text, *, facecolor="#EAF2F8", fontsize=9):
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
        axis.text(0.045, 0.955, title, ha="left", va="center", fontsize=11, fontweight="bold")
        axis.text(0.965, 0.955, "Frontera del sistema", ha="right", va="center", fontsize=8.5, color="#2E75B6")

    context = methodology_source.methodology_context()
    reference = context["flujo_referencia"]
    fresh = significant(reference, 5)
    collected = significant(reference * context["fraccion_recolectada"], 5)
    residual = significant(reference * context["fraccion_remanente"], 5)
    fig, axes = plt.subplots(2, 1, figsize=(9, 8.4), height_ratios=(1.25, 1))

    ax = axes[0]
    prepare_axis(ax, "Escenario A: ruta sólida y ruta de aguas verdes")
    box(ax, 0.35, 0.77, 0.30, 0.09, f"Flujo común de estiércol fresco\n{fresh} kg/año", facecolor="#F3F6F8")
    ax.text(0.50, 0.69, "Separación física durante la limpieza", ha="center", va="center", fontsize=8, fontstyle="italic")
    box(ax, 0.20, 0.49, 0.20, 0.10, "A1: Precomposteo")
    box(ax, 0.20, 0.21, 0.20, 0.10, "A2: Lombricompostaje")
    box(ax, 0.60, 0.49, 0.20, 0.10, "A3: Almacenamiento\nde aguas verdes")
    box(ax, 0.59, 0.20, 0.22, 0.12, "A4: Aplicación de aguas\nverdes en campos\nde pastoreo")
    for x, edge, label in (
        (0.30, 0.335, f"Fracción paleada\n{collected} kg/año"),
        (0.70, 0.665, f"Fracción remanente\n{residual} kg/año"),
    ):
        ax.plot([edge, x], [0.815, 0.815], color="#263238", lw=1.2)
        arrow(ax, (x, 0.821), (x, 0.605))
        ax.text(0.18 if x < 0.5 else 0.82, 0.80, label, ha="center", va="center", fontsize=8.5)
        arrow(ax, (x, 0.475), (x, 0.335))
    # Márgenes independientes de las conexiones verticales de cada ruta.
    arrow(ax, (0.185, 0.54), (0.045, 0.54), style="--")
    ax.text(0.11, 0.445, "Drenaje a suelo\nagrícola o\nmatorral", ha="center", va="center", fontsize=8.5)
    arrow(ax, (0.955, 0.51), (0.815, 0.51))
    ax.text(0.89, 0.445, "Agua de\nlavado", ha="center", va="center", fontsize=8.5)
    ax.text(0.89, 0.64, "Electricidad", ha="center", va="center", fontsize=8.5)
    arrow(ax, (0.955, 0.57), (0.815, 0.57))
    ax.text(0.70, 0.11, "Diésel", ha="center", va="center", fontsize=8.5)
    arrow(ax, (0.70, 0.13), (0.70, 0.185))
    ax.text(0.30, 0.11, "Lombricompost", ha="center", va="center", fontsize=8.5)
    arrow(ax, (0.30, 0.195), (0.30, 0.13))
    for y in (0.54, 0.26):
        arrow(ax, (0.415, y), (0.495, y), style="--")
        arrow(ax, (0.575, y), (0.505, y), style="--")
        ax.text(0.50, y + 0.04, "Emisiones", ha="center", va="center", fontsize=8.5)

    ax = axes[1]
    prepare_axis(ax, "Escenario B: almacenamiento y aplicación de purines")
    box(ax, 0.07, 0.54, 0.25, 0.12, f"Flujo común de\nestiércol fresco\n{fresh} kg/año", facecolor="#F3F6F8")
    box(ax, 0.40, 0.54, 0.22, 0.12, "B1: Almacenamiento\nde purines")
    box(ax, 0.70, 0.54, 0.24, 0.12, "B2: Aplicación de purines\nen campo de pastoreo")
    arrow(ax, (0.335, 0.60), (0.385, 0.60))
    arrow(ax, (0.635, 0.60), (0.685, 0.60))
    arrow(ax, (0.51, 0.80), (0.51, 0.66), text="Agua de lavado", text_offset=(0.09, 0.0))
    ax.text(0.46, 0.43, "Electricidad", ha="center", va="center", fontsize=7.5)
    arrow(ax, (0.46, 0.46), (0.46, 0.54))
    ax.text(0.77, 0.43, "Diésel", ha="center", va="center", fontsize=7.5)
    arrow(ax, (0.77, 0.46), (0.77, 0.54))
    ax.text(0.50, 0.22, "Se cuantifican emisiones de manejo y consumos operativos dentro de la frontera.", ha="center", va="center", fontsize=8)
    arrow(ax, (0.57, 0.54), (0.57, 0.31), text="Emisiones", text_offset=(0.065, 0.0), style="--")
    arrow(ax, (0.85, 0.525), (0.85, 0.31), text="Emisiones", text_offset=(0.065, 0.0), style="--")

    fig.subplots_adjust(left=0.03, right=0.97, top=0.98, bottom=0.03, hspace=0.01)
    fig.savefig(destination, dpi=300, bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)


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
                "reference": cells[1].replace("`", ""),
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
    committee = []
    for name, role in committee_from_master(master):
        committee_paragraph = document.add_paragraph(style="Portada centrada")
        committee_paragraph.add_run(name).bold = True
        committee_paragraph.add_run(f"\n{role}")
        committee.append(committee_paragraph)
    status = document.add_paragraph(style="Portada centrada")
    run = status.add_run(VERSION_LABEL)
    run.bold = True
    status.paragraph_format.space_before = Pt(18)
    # Espaciado estructural de los bloques de portada. La cadena keep-with-next
    # conserva el conjunto en una página sin párrafos vacíos ni saltos internos.
    for paragraph in title_paragraphs[:2]:
        paragraph.paragraph_format.space_after = Pt(4)
    title_paragraphs[-1].paragraph_format.space_after = Pt(24)
    title_paragraph.paragraph_format.space_before = Pt(20)
    title_paragraph.paragraph_format.space_after = Pt(30)
    author.paragraph_format.space_before = Pt(8)
    author.paragraph_format.space_after = Pt(24)
    for committee_paragraph in committee:
        committee_paragraph.paragraph_format.space_after = Pt(12)
    status.paragraph_format.space_before = Pt(44)
    status.paragraph_format.space_after = Pt(8)
    location = document.add_paragraph("Turrialba, Costa Rica", style="Portada centrada")
    location.paragraph_format.space_before = Pt(20)
    for paragraph in document.paragraphs[:-1]:
        paragraph.paragraph_format.keep_with_next = True


def add_preliminaries(document: Document):
    add_chapter(document, "Estado del documento")
    add_text(document, [
        "Este trabajo final de graduación (TFG) presenta el análisis de ciclo de vida (ACV) con la "
        "tercera campaña experimental (M3) incorporada al inventario y a la evaluación de impactos. "
        "Los sólidos comparables integran M1, M2 y M3. El nitrógeno total de los líquidos integra las "
        "determinaciones Kjeldahl de M2 y M3. La especiación de M1 se conserva como evidencia de trazabilidad.",
        "El manuscrito se encuentra en revisión académica. La caracterización de M3 se comprobó internamente.",
    ])
    add_native_table_of_contents(document)
    marker = document.add_paragraph("__LISTA_SIGLAS__")
    marker.paragraph_format.page_break_before = True
    return marker


def populate_acronym_list(document: Document, marker) -> list[str]:
    body_text = "\n".join(acronym_scope(document))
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


def add_opening_chapters(document, master):
    add_chapter(document, "1. Introducción")
    document.add_heading("1.1 Justificación", level=2)
    add_master_paragraphs(document, master, range(28, 37))
    document.add_paragraph(
        "En la lechería de la Sede del Atlántico de la Universidad de Costa Rica (UCR), la pregunta "
        "es cómo cambia el impacto ambiental del manejo de las excretas cuando se separan los sólidos "
        "para el lombricompostaje o se manejan conjuntamente con el agua de lavado. La comparación "
        "requiere conocer los flujos de cada alternativa en esta lechería. Las cifras económicas de "
        "los otros casos no forman parte de esa evaluación."
    )
    document.add_heading("1.2 Delimitación del problema", level=2)
    add_master_paragraphs(document, master, [39, 40])
    add_text(
        document,
        [
            "El estudio aplicó el análisis de ciclo de vida (ACV) a dos alternativas de manejo del estiércol en la lechería. El escenario A representa la operación habitual y comprende A1: Precomposteo, A2: Lombricompostaje, A3: Almacenamiento de aguas verdes y A4: Aplicación de aguas verdes en campos de pastoreo. El escenario B representa el manejo conjunto de los residuos líquidos y sólidos y comprende B1: Almacenamiento de purines y B2: Aplicación de purines en campo de pastoreo. Los códigos A1–A4 y B1–B2 identifican etapas productivas y no campañas experimentales.",
            "La evaluación abarcó cambio climático, eutrofización terrestre y eutrofización marina. M1, M2 y M3 corresponden a la primera, segunda y tercera campañas de muestreo. La integración dio el mismo peso temporal a cada campaña elegible para cada determinación.",
        ],
    )

    add_chapter(document, "2. Marco teórico y antecedentes")
    inherited_theoretical_blocks = [
        ("2.1 Generación de excreta bovina", range(50, 55)),
        ("2.2 Métodos para el manejo de la excreta bovina", []),
        ("2.2.1 Lombricompostaje", [58]),
        ("2.2.2 Enmienda agrícola", [61]),
        ("2.3 Análisis de ciclo de vida e impacto ambiental", range(64, 70)),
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
            "Para las rutas de N, EF₃ relaciona el N que ingresa al sistema de manejo con el N₂O-N directo; EF₁ cumple la función equivalente para entradas orgánicas al suelo; EF₄ transforma en N₂O-N indirecto la deposición derivada de las pérdidas explícitas de NH₃-N y NOₓ-N; y EF₅ se aplica al N perdido por lixiviación o escorrentía. La fracción de lixiviación y escorrentía representa la fracción de N que sigue la ruta hídrica una vez que el N ha llegado al suelo. Las fracciones específicas de drenaje del manejo se mantienen separadas de esta última ruta. Así, los factores describen fenómenos y bases de actividad diferentes y se aplican únicamente en las etapas donde la ruta física está representada.",
        ],
    )
    document.add_heading("2.4.2 Emisiones de N reactivo y guía europea de inventarios atmosféricos", level=3)
    add_text(
        document,
        [
            "En los establos lecheros, la transformación de la urea de la orina sobre el piso "
            "favorece la liberación de NH₃. La fracción que puede volatilizarse depende, entre "
            "otros factores, del pH (Monteny y Erisman, 1998). Las excretas animales son una fuente "
            "importante de NH₃ atmosférico. Tras su emisión y transporte, el nitrógeno retorna a la "
            "superficie principalmente por deposición seca de NH₃ y deposición húmeda de amonio "
            "(Asman et al., 1998).",
            "El marco del IPCC se complementó con la Guía de inventarios de emisiones atmosféricas 2023 del Programa cooperativo de seguimiento y evaluación del transporte a larga distancia de contaminantes atmosféricos en Europa (EMEP) y la Agencia Europea de Medio Ambiente (EEA, por sus siglas en inglés) para representar rutas de N reactivo que el modelo vigente calcula de forma explícita (European Environment Agency, 2023). Esta guía conjunta no sustituye al IPCC: aporta factores de NH₃-N, NO-N o NOₓ-N y N₂-N, además de la mineralización previa del N orgánico en el almacenamiento líquido, mientras el IPCC conserva las rutas de CH₄, N₂O directo e indirecto y las pérdidas hídricas que le corresponden.",
            "El nitrógeno amoniacal total constituye la base de actividad para las pérdidas atmosféricas de almacenamiento y manejo cuando así lo establece EMEP/EEA. En A1 se utilizan relaciones para almacenamiento sólido; en A3 y B1 se representan el almacenamiento líquido y la mineralización previa; y en A4 y B2 se distinguen los factores propios de aplicación al suelo. Las masas explícitas de NH₃-N y NOₓ-N alimentan después la ruta indirecta de N₂O del IPCC mediante EF₄. El N₂ se conserva como pérdida física del balance de N, pero no recibe caracterización ambiental en las categorías evaluadas.",
            "A2 constituye una excepción acotada. Komakech et al. (2016) aportan la aproximación experimental adoptada para estimar NH₃ a partir de la masa húmeda de residuo que ingresa a la etapa. Esta relación no sustituye las aproximaciones EMEP/EEA utilizadas para NO y N₂, no se extiende a otras rutas o etapas y no reinicializa las reservas propagadas de N total y nitrógeno amoniacal total.",
        ],
    )
    document.add_heading("2.5 Evaluación de impactos y factores nacionales", level=2)
    document.add_heading("2.5.1 Método de Huella Ambiental 3.1", level=3)
    add_text(
        document,
        [
            "El método de Huella Ambiental 3.1 (EF 3.1, por sus siglas en inglés) pertenece a la fase de Evaluación del Impacto del Ciclo de Vida. Su función es aplicar factores de caracterización que relacionan la masa de cada flujo elemental, su compartimento ambiental y una categoría de impacto con un indicador común (Andreasi Bassi et al., 2023). En este TFG se utilizan únicamente cambio climático, eutrofización terrestre y eutrofización marina, expresadas respectivamente en kg CO₂-eq, mol N-eq y kg N-eq. El potencial de calentamiento global (PCG) expresa, en una base común de CO₂ equivalente, la contribución relativa de los gases de efecto invernadero al cambio climático durante el horizonte temporal definido por el método.",
            "La secuencia conceptual es flujo elemental por factor de caracterización igual a contribución a la categoría de impacto. Emitir una masa de CH₄, N₂O, NH₃, NOx o NO₃⁻ pertenece al inventario modelado; convertirla en una contribución potencial a cambio climático o eutrofización pertenece a la caracterización. EF 3.1 no estima ni genera las emisiones. Esta relación se implementó de forma reproducible en Python a partir de la identidad del flujo, el compartimento y la categoría. La sección 6.3 describe el alcance de la comprobación.",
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
    add_text(document, [
        (
            "Arfelli et al. (2023) estudiaron un sistema que integra la DA de residuos agrícolas y "
            "ganaderos, la cogeneración de electricidad y calor con el biogás y el lombricompostaje del "
            "digestato sólido. La unidad funcional fue una tonelada de acondicionador de suelo "
            "producido y envasado, listo para comercializar. Por esa unidad, el potencial de "
            "calentamiento global del sistema de referencia fue aproximadamente 397 kg CO₂-eq menor que "
            "el de la alternativa con turba y manejo tradicional de los residuos, y 165 kg CO₂-eq menor "
            "que el de la alternativa que destinó el biogás a producir biometano en lugar de cogenerar "
            "energía. El sistema de referencia recibió créditos por desplazar electricidad de la red "
            "con la producción fotovoltaica y la cogeneración."
        ),
        (
            "Komakech et al. (2015) compararon tratamientos por masa de residuo de entrada. Los "
            "estudios de Komakech et al. (2016) y Jjagwe et al. (2019) aportan mediciones para "
            "interpretar las emisiones del lombricompostaje. En cambio, Macktoobian (2024) y "
            "Arfelli et al. (2023) expresan los impactos por masa de producto. Para relacionarlos con "
            "el manejo de 1 kg de estiércol fresco en Turrialba habría que conocer el rendimiento de "
            "cada proceso y armonizar los límites del sistema y los créditos por sustitución. Estas "
            "diferencias impiden comparar directamente los indicadores o usarlos para validar las "
            "estimaciones de la lechería."
        ),
    ])

    add_chapter(document, "3. Objetivos")
    document.add_heading("3.1 Objetivo general", level=2)
    document.add_paragraph(master_text(master, 91), style="Normal")
    document.add_heading("3.2 Objetivos específicos", level=2)
    document.add_paragraph(master_text(master, 93), style="Normal")
    document.add_paragraph(master_text(master, 94), style="Normal")


def institutional_citation(entry, text: str) -> bool:
    """Reconoce el desarrollo completo con la sigla y el año en un solo paréntesis."""
    return entry.code in {"INEC", "IMN", "MAG"} and bool(re.search(
        re.escape(entry.first_mention.removesuffix(")")) + r", \d{4}\)", text
    ))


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
        if not re.search(expected, first_paragraph) and not institutional_citation(entry, first_paragraph):
            return False
        if not entry.requires_english_notice and re.search(
            rf"\({escaped_code}, por sus siglas en inglés",
            first_paragraph,
        ):
            return False
    return True


METHODOLOGY_LABELS = {
    **{f"Tabla {n}": f"Tabla {n}" for n in range(1, 7)},
    **{f"Tabla {n}": f"Tabla {n + 13}" for n in range(7, 12)},
    **{f"Figura {n}": f"Figura {n + 1}" for n in range(1, 5)},
    **{f"Apéndice interno {letter}": f"Apéndice {letter}" for letter in "ABCDE"},
}
RESULTS_LABELS = {
    **{f"Tabla {n}": f"Tabla {n + 6}" for n in range(1, 14)},
    **{f"Tabla {label}": f"Tabla {n}" for n, label in enumerate(
        ("A1", "B1", "B2", "B3", "C1", "C2"), 25)},
    "Figura 1": "Figura 6",
    "Figura 2": "Figura 7",
    **{f"Apéndice {old}": f"Apéndice {new}" for old, new in zip("ABC", "FGH", strict=True)},
    "ecuación (1)": "ecuación (27)",
    "sección 2.": "sección 5.2.",
}


def renumber(text, labels):
    """Aplica cada correspondencia una vez, incluso si coincide con otro rótulo de origen."""
    alternatives = sorted(labels, key=len, reverse=True)
    pattern = r"(?<!\w)(?:" + "|".join(map(re.escape, alternatives)) + r")(?!\w)"
    return re.sub(pattern, lambda match: labels[match[0]], text)


def format_chapter_content(document, start, labels, *, chapter=None, offset=0):
    for paragraph in document.paragraphs[start:]:
        for node in paragraph._p.xpath(".//w:t"):
            node.text = renumber(node.text or "", labels)
        if chapter and paragraph.style.name in {"Heading 2", "Heading 3"}:
            heading = re.match(r"^(\d+)(?:\.(\d+))?\.? (.+)", paragraph.text)
            if heading:
                number, subheading, title = heading.groups()
                prefix = f"{chapter}.{int(number) - offset}"
                if subheading:
                    prefix += f".{subheading}"
                paragraph.text = f"{prefix} {title}"


def acronym_scope(document):
    visible = []
    in_list = False
    in_bibliography = False
    for node in document.element.body:
        if node.tag == qn("w:tbl"):
            if not in_list and not in_bibliography:
                visible.extend(Paragraph(p, document).text for p in node.xpath(".//w:p"))
            continue
        value = Paragraph(node, document).text.strip() if node.tag == qn("w:p") else ""
        if value in {"__LISTA_SIGLAS__", "Lista de siglas y abreviaturas"}:
            in_list = True
        elif value == EXPECTED_HEADINGS[0]:
            in_list = False
        elif value == "9. Referencias":
            in_bibliography = True
        elif value == "Apéndices":
            in_bibliography = False
        if not in_list and not in_bibliography and value:
            visible.append(value)
    return visible


def introduce_unexpanded_acronyms(document):
    """Desarrolla siglas en su primer uso cuando el capítulo de origen lo hacía después."""
    paragraphs = []
    bibliography = False
    for paragraph in document.paragraphs:
        if paragraph.text == "9. Referencias":
            bibliography = True
        elif paragraph.text == "Apéndices":
            bibliography = False
        if not bibliography:
            paragraphs.append(paragraph)
    for entry in ACRONYMS:
        first = next((p for p in paragraphs if acronym_is_used(p.text, entry.code)), None)
        if first is None:
            continue
        # Una cita puede añadir el año dentro del paréntesis o dividirse entre varios runs.
        base = re.escape(entry.first_mention.removesuffix(")"))
        if institutional_citation(entry, first.text) or re.search(base + r"(?=[;)])", first.text, re.IGNORECASE):
            continue
        for node in first._p.xpath(".//w:t"):
            value = node.text or ""
            if not acronym_is_used(value, entry.code):
                continue
            pattern = rf"(?<!\w){re.escape(entry.code)}(?!\w)"
            node.text = re.sub(pattern, lambda _: entry.first_mention, value, count=1)
            break


EQUATION_INTRODUCTIONS = {
    4: "La ecuación (4) extrapola la carga de contraste a partir de la fracción húmeda.",
    6: "La ecuación (6) obtiene la masa seca de precompostado con la fracción de cenizas del material.",
    7: "La ecuación (7) expresa la proporción de materia seca remanente.",
    8: "La ecuación (8) integra las retenciones de masa húmeda calculadas por campaña.",
    11: "La ecuación (11) cuantifica las masas teóricas de mezcla en aplicación.",
    22: "La ecuación (22) expresa la intensidad de metano por unidad de materia seca de entrada.",
    23: "La ecuación (23) expresa la intensidad del óxido nitroso directo en la misma frontera material.",
    24: "La ecuación (24) relaciona el óxido nitroso directo con el nitrógeno inicial de contraste.",
}
DEFINITION_NOTATION = {
    "mₛ": "m_s", "mₕ": "m_h", "Cz": "C_z", "mi": "m_i", "mz": "m_z",
    "pN,h": "p_{N,h}", "pN,c": "p_{N,c}", "fN,h": "f_{N,h}", "MS de A2": "MS_{A2}",
    "N de referencia": r"N_{\mathrm{ref}}", "fr": "f_r", "MR": "M_R", "MD": "M_D", "MU": "M_U",
    "Ic": "I_c", "ic": "i_c", "fMS": r"f_{\mathrm{MS}}", "fSV": r"f_{\mathrm{SV}}",
    "B₀": "B_0", "ρCH₄": r"\rho_{\mathrm{CH_4}}", "Ne": "N_e", "Te": "T_e", "Td": "T_d",
    "fm": "f_m", "Ns": "N_s", "Ts": "T_s", "Na": "N_a", "Ta": "T_a",
    "EF₁": "EF_1", "fl": "f_l", "HN": "H_N", "Nv": "N_v", "Nl": "N_l",
    "EF₄": "EF_4", "EF₅": "EF_5", "Vd": "V_d", "Pb": "P_b", "nb": "n_b",
    "tb": "t_b", "qd": "q_d", "tv": "t_v", "dv": "d_v", "CFi,c": "CF_{i,c}",
    "FEIMN": r"FE_{\mathrm{IMN}}", "I de CH₄": r"I_{\mathrm{CH_4}}",
    "I de N₂O directo": r"I_{\mathrm{N_2O,directo}}", "sA": "s_A", "sB": "s_B", "Δp": r"\Delta_p",
    "R de cada campaña j": "R_j", "ρ": r"\rho", "Δ(0)": r"\Delta(0)", "Δ(100)": r"\Delta(100)",
    "factor de materia seca remanente": r"F_{\mathrm{MS,remanente}}",
    "cociente": r"F_{\mathrm{N_2O-N/N}}",
}


def format_equation_context(document):
    paragraphs = document.paragraphs
    symbols = re.compile(r"(?<!\w)(" + "|".join(map(re.escape, DEFINITION_NOTATION)) + r")(?!\w)")
    for i, equation in enumerate(paragraphs):
        match = re.fullmatch(r"\((\d+)\)", equation.text.strip())
        if not match or not equation._p.xpath("./m:oMath"):
            continue
        number = int(match[1])
        if number in EQUATION_INTRODUCTIONS:
            introduction = equation.insert_paragraph_before(EQUATION_INTRODUCTIONS[number])
        else:
            introduction = paragraphs[i - 1]
        introduction.paragraph_format.keep_with_next = True
        if number in {5, 6, 21, 27}:
            definitions = {
                5: [(r"m_{\mathrm{cenizas,fresco}}", "es la masa anual de cenizas (kg/año)"),
                    (r"m_{\mathrm{MS,fresco}}", "es la masa seca anual de estiércol fresco (kg/año)"),
                    (r"f_{\mathrm{cenizas,fresco}}", "es la fracción de cenizas sobre materia seca")],
                6: [(r"m_{\mathrm{MS,precompostado}}", "es la masa seca anual inferida del precompostado (kg/año)"),
                    (r"f_{\mathrm{cenizas,precompostado}}", "es su fracción de cenizas sobre materia seca")],
                21: [(r"m_{\mathrm{MS,A2}}", "es la masa seca anual de entrada de A2 (kg/año)"),
                     (r"m_{\mathrm{húmeda,A2}}", "es la masa anual húmeda de entrada (kg/año)"),
                     (r"f_{\mathrm{MS,A2}}", "es la fracción gravimétrica de materia seca en esa entrada")],
                27: [("R", "es la reducción respecto del escenario B, en porcentaje"),
                     ("I_A", "es el impacto del escenario A en las unidades de la categoría"),
                     ("I_B", "es el impacto del escenario B en las mismas unidades")],
            }
            definition = add_symbol_definitions(document, definitions[number])
            equation._p.addnext(definition._p)
        else:
            definition = paragraphs[i + 1]
            value = definition.text.removeprefix("Donde: ")
            if number == 8:
                value = value.replace("R de cada campaña j es", "R de cada campaña j, para la campaña j, es")
            definition.clear()
            definition.add_run("Donde: ").bold = True
            for index, part in enumerate(symbols.split(value)):
                if index % 2:
                    definition._p.append(latex_to_omml(DEFINITION_NOTATION[part]))
                else:
                    definition.add_run(part)
        equation.paragraph_format.keep_with_next = True


def reference_sort_key(entry):
    """Ordena sin distinguir tildes en las vocales y conserva la ñ."""
    return entry["reference"].casefold().translate(str.maketrans("áéíóúü", "aeiouu"))


def add_references(document):
    add_chapter(document, "9. Referencias")
    style = document.styles.add_style("Referencia bibliográfica", WD_STYLE_TYPE.PARAGRAPH)
    style.base_style = document.styles["Normal"]
    style.paragraph_format.first_line_indent = Inches(-0.25)
    style.paragraph_format.left_indent = Inches(0.25)
    style.paragraph_format.keep_together = True
    entries = visible_reference_entries(read_reference_registry())
    for entry in sorted(entries, key=reference_sort_key):
        paragraph = document.add_paragraph(style=style)
        for index, fragment in enumerate(entry["reference"].split("*")):
            paragraph.add_run(fragment).italic = bool(index % 2)


def add_conclusions_and_recommendations(document):
    add_chapter(document, "7. Conclusiones")
    document.add_paragraph("El Apéndice I vincula los objetivos de la investigación con la evidencia "
                           "obtenida y con las cuatro conclusiones.")
    for _, _, _, conclusion in conclusions_source.m3_conclusions():
        document.add_paragraph(conclusion)
    add_chapter(document, "8. Recomendaciones")
    for index, (title, recommendation) in enumerate(conclusions_source.RECOMMENDATIONS, 1):
        document.add_heading(f"8.{index} {title}", level=2)
        document.add_paragraph(recommendation)


def add_objective_trace(document):
    document.add_heading("Apéndice I. Correspondencia entre objetivos, evidencia y conclusiones", level=2)
    rows = [
        ["OE1", "Secciones 5.1 y 5.2. Caracterización, transformación, flujos y balances.", "C1"],
        ["OE2", "Sección 5.3. Impactos por etapa y contribución de sustancias.", "C2"],
        ["OG y OE2", "Sección 5.3. Totales anuales y comparación por unidad funcional.", "C3"],
        ["OG y OE2", "Secciones 6.1 y 6.2. Sensibilidades y alcance de la clasificación.", "C4"],
    ]
    results_source.table(
        document, "La Tabla 31 relaciona el objetivo general (OG) y los objetivos específicos "
        "(OE1 y OE2) con las secciones de evidencia y la posición de cada conclusión en el capítulo 7.",
        "Tabla 31. Correspondencia entre objetivos, evidencia y conclusiones.",
        ("Objetivo", "Evidencia", "Conclusión"), rows, compact=True,
    )


def add_appendices(document, ledger, liquid, thresholds):
    add_oriented_section(document, WD_ORIENT.LANDSCAPE)
    start = len(document.paragraphs)
    methodology_source.add_methodology_appendices(document)
    title = document.paragraphs[start]
    title.text = "Apéndices"
    title.style = "Heading 1"
    format_chapter_content(document, start, METHODOLOGY_LABELS)
    add_oriented_section(document, WD_ORIENT.PORTRAIT)
    start = len(document.paragraphs)
    results_source.appendices(document, ledger, liquid, thresholds)
    format_chapter_content(document, start, RESULTS_LABELS)
    add_objective_trace(document)


def keep_object_introductions_with_captions(document):
    previous = None
    for paragraph in document.paragraphs:
        if previous is not None and paragraph.style.name == "Rótulo académico":
            if re.search(rf"\b{re.escape(paragraph.text)}\b", previous.text):
                previous.paragraph_format.keep_with_next = True
        previous = paragraph


SIMAPRO_SCOPE = (
    "El 7 de octubre de 2026 se contrastó en SimaPro la caracterización EF 3.1 del inventario M1–M2. "
    "Los seis subtotales coincidieron con los calculados en Python a la precisión mostrada. "
    "Al incorporar M3 cambiaron las cantidades emitidas y se conservaron las correspondencias entre flujos, "
    "las unidades, los factores y el procedimiento de caracterización. "
    "Los seis subtotales de M3 se comprobaron internamente con los factores registrados en octubre. "
    "El inventario integrado con M3 no se ejecutó en SimaPro."
)


def build_document(destination: Path, assets: Path) -> None:
    master = Document(MASTER)
    document = Document()
    document.core_properties.title = "Análisis de ciclo de vida del manejo de estiércol bovino en Turrialba"
    document.core_properties.subject = VERSION_LABEL
    document.core_properties.version = "M3"
    profile = apply_master_format(document, MASTER)
    header = document.sections[0].header.paragraphs[0]
    header.text = VERSION_LABEL
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_title_page(document, profile, master)
    acronym_marker = add_preliminaries(document)
    add_opening_chapters(document, master)
    add_chapter(document, "4. Metodología")
    photo_paths = tuple(assets / spec.output.name for spec in photographic_source.FIGURE_SPECS)
    for spec, path in zip(photographic_source.FIGURE_SPECS, photo_paths, strict=True):
        photographic_source.generate_figure(replace(spec, output=path))
    boundary = assets / "fronteras_sistema_integral.png"
    generate_system_boundary_figure(boundary)
    start = len(document.paragraphs)
    methodology_source.add_methodology_body(document, photo_paths)
    format_chapter_content(document, start, {
        **METHODOLOGY_LABELS,
        "secciones 17 y 18": "secciones 4.17 y 4.18",
        "Figura 3 y el potencial": (
            "figura 3 del artículo de Jjagwe et al. (2019, sección 3.3) y el potencial"
        ),
        "La selección de 39,43 mg/kg constituye una resolución explícita de esa discrepancia.": (
            "En los resultados, los autores comunican aproximadamente 40 mg N₂O/kg de materia seca."
        ),
        "dos porciones destinadas a incineración": "dos porciones (BI31 y BI32) destinadas a incineración",
        methodology_source.CHARACTERIZATION_CHECK:
            "La sección 6.3 describe el control interno de los subtotales de M3 y el alcance del contraste histórico.",
    }, chapter=4)
    sensitivity = next(p for p in document.paragraphs[start:] if p.text.startswith("4.21 "))
    rationale = document.add_paragraph(
        "Para evaluar la estabilidad de las conclusiones se comprobó si cambiaba el orden de los "
        "escenarios al variar los supuestos de mayor influencia. El manual del ILCD "
        "(European Commission, 2010, apartado 9.3.3, p. 295) vincula esta comprobación con la "
        "interpretación del ACV en la norma ISO 14044:2006 (International Organization for "
        "Standardization, 2006b). Se evaluaron variaciones individuales y conjuntas del MCF y de B₀, "
        "un régimen alternativo de bombeo y cambios en la generación diaria de estiércol y en su concentración de N. "
        "Las cargas líquidas se examinaron por separado en un diagnóstico sin cierre del balance de N."
    )
    sensitivity._p.addnext(rationale._p)
    lab_intro = next(p for p in document.paragraphs[start:]
                     if p.text.startswith("Los datos de entrada del ICV"))
    lab_intro.add_run(" El Centro de Investigaciones Agronómicas (CIA) aportó determinaciones de nitrógeno.")
    site = next(p for p in document.paragraphs[start:] if p.text == "4.2 Sitio de estudio")
    following = site._p.getnext().getnext()
    first_site_addition = len(document.paragraphs)
    add_master_paragraphs(document, master, range(100, 103))
    for paragraph in document.paragraphs[first_site_addition:]:
        following.addnext(paragraph._p)
        following = paragraph._p
    frontier = next(p for p in document.paragraphs[start:] if p.text == "4.5 Fronteras del sistema")
    methods_end = len(document.paragraphs)
    document.add_paragraph("La Figura 1 sitúa las rutas de manejo y los recursos asignados a cada escenario.")
    methodology_source.add_figure(document, boundary, "Figura 1. Fronteras del sistema de los escenarios evaluados.")
    anchor = frontier._p.getnext().getnext()
    for paragraph in document.paragraphs[methods_end:]:
        anchor.addnext(paragraph._p)
        anchor = paragraph._p
    add_chapter(document, "5. Resultados")
    start = len(document.paragraphs)
    ledger, liquid, comparisons, thresholds = results_source.result_inputs()
    benchmark, a2_experimental_n = results_source.add_results_body(document, ledger)
    format_chapter_content(document, start, RESULTS_LABELS, chapter=5)
    add_chapter(document, "6. Discusión")
    document.add_paragraph("Los resultados centrales de la sección 5.3 describen el inventario de referencia. "
                           "La discusión examina la sensibilidad de la comparación y el alcance de los contrastes experimentales.")
    start = len(document.paragraphs)
    results_source.add_discussion_body(document, ledger, liquid, comparisons, thresholds, benchmark, a2_experimental_n)
    format_chapter_content(document, start, {
        **RESULTS_LABELS,
        "Los decimales adicionales de las medias en la metodología permiten reproducir el cálculo.": (
            "Las Tablas 1 y 20 presentan medias integradas. Para reproducir las cargas de M2 y M3 "
            "por separado se necesitan las medias sin redondear de los registros electrónicos de cada "
            "campaña. La Tabla 29 impresa por sí sola no permite reconstruirlas."
        ),
        results_source.CHARACTERIZATION_LIMIT:
            "El alcance del control de caracterización se detalla en la sección 6.3.",
    }, chapter=6, offset=3)
    document.add_heading("6.3 Alcance de la verificación externa", level=2)
    document.add_paragraph(SIMAPRO_SCOPE)
    add_conclusions_and_recommendations(document)
    add_references(document)
    add_appendices(document, ledger, liquid, thresholds)
    introduce_unexpanded_acronyms(document)
    populate_acronym_list(document, acronym_marker)
    format_equation_context(document)
    keep_object_introductions_with_captions(document)
    configure_page_numbering(document)
    finalize_document_format(document, profile)
    document.save(destination)


def validate_inputs() -> Path:
    reference = get_reference_docx_path(ROOT)
    require_manuscript_inputs("M3")
    methodology_source.validate_inputs()
    photographic_source.validate_sources()
    return reference


def assets_by_label(document):
    """Relaciona rótulos académicos con sus objetos nativos y sección editorial."""
    result = {}
    section = ""
    pending = None
    for node in document.element.body:
        if node.tag == qn("w:p"):
            paragraph = Paragraph(node, document)
            if paragraph.style.name.startswith("Heading"):
                section = paragraph.text
            if paragraph.style.name == "Rótulo académico":
                pending = paragraph.text
            if node.xpath("./m:oMath") and re.fullmatch(r"\(\d+\)", paragraph.text.strip()):
                result[f"Ecuación {paragraph.text.strip()}"] = (section, node.xpath("./m:oMath")[0])
            if drawing := node.xpath(".//a:blip/@r:embed"):
                result[pending] = (section, document.part.related_parts[drawing[0]].blob)
                pending = None
        elif node.tag == qn("w:tbl"):
            result[pending] = (section, Table(node, document))
            pending = None
    return result


def table_contents(table):
    return [tuple(cell.text for cell in row.cells) for row in table.rows]


def math_contents(element):
    return element.tag, element.text, tuple(sorted(element.attrib.items())), tuple(map(math_contents, element))


def validate_chapter_assets(actual, chapters):
    for chapter, labels, equation_offset in (
        ("Metodología", METHODOLOGY_LABELS, 0),
        ("Resultados y discusión", RESULTS_LABELS, 26),
    ):
        expected = assets_by_label(chapters[chapter])
        for label, (_, source) in expected.items():
            if label.startswith("Ecuación"):
                number = int(re.search(r"\d+", label)[0]) + equation_offset
                target = f"Ecuación ({number})"
                equivalent = math_contents
            else:
                target = labels[label]
                equivalent = table_contents if label.startswith("Tabla") else bytes
            if target not in actual or equivalent(actual[target][1]) != equivalent(source):
                raise RuntimeError(f"{chapter}: el contenido de {label} no coincide con {target} del integral.")
    return True


# Formas de autor que difieren de la entrada bibliográfica en las citas del manuscrito.
CITATION_ALIASES = {
    "Intergovernmental Panel on Climate Change": "IPCC",
    "European Environment Agency": "EMEP/EEA",
    "Instituto Meteorológico Nacional": "IMN",
    "Instituto Nacional de Estadística y Censos": "INEC",
    "Ministerio de Agricultura y Ganadería": "MAG",
    "Natural Resources Conservation Service": "NRCS",
}


def uncited_references(references, visible):
    """Busca autor y año en prosa, tablas y apéndices, fuera de la lista bibliográfica."""
    missing = []
    for reference in references:
        authors, _, publication = reference.partition(". (")
        author = authors.split(",", 1)[0]
        year = re.match(r"(\d{4}[ab]?)\b", publication)
        # En las referencias de dos autores se exigen ambos apellidos tal como
        # figuran en el registro, incluidos espacios, tildes y guiones.
        if authors.count(",") == 3 and ", & " in authors:
            second = authors.split(", & ")[1].split(",", 1)[0]
            name = rf"{re.escape(author)} (?:y|&) {re.escape(second)}"
        else:
            names = {author, CITATION_ALIASES.get(author, author)}
            name = rf"(?:{'|'.join(map(re.escape, names))})"
            if ", & " in authors:
                name += r" et al\."
        pattern = rf"\b{name}(?:, por sus siglas en inglés)?\)?[,;]? \(?"
        if not year or not re.search(pattern + year[1] + r"\b", visible):
            missing.append(reference)
    return missing


def section_text(paragraphs, number):
    start = next((i for i, text in enumerate(paragraphs) if text.startswith(number + " ")), None)
    if start is None:
        return ""
    end = next((i for i in range(start + 1, len(paragraphs))
                if re.match(r"^\d+\.(?:\d+\.?)* ", paragraphs[i])), len(paragraphs))
    return "\n".join(paragraphs[start + 1:end])


def validate_document(path: Path, chapters, master: Path = MASTER):
    with ZipFile(path) as package:
        intact = package.testzip() is None
    document = Document(path)
    paragraphs = [p.text for p in document.paragraphs]
    scope = acronym_scope(document)
    visible = "\n".join(scope)
    assets = assets_by_label(document)
    tables = results_validation.table_title_diagnostics(path)
    figures = results_validation.figure_title_diagnostics(path)
    xml = results_validation.extract_docx_xml(path)
    labels = [p.text for p in document.paragraphs if p.style.name == "Rótulo académico"]
    appendix_headings = [p.text for p in document.paragraphs if p.style.name == "Heading 2"
                         and p.text.startswith("Apéndice ")]
    appendix_letters = [heading.split()[1][0] for heading in appendix_headings]
    toc = document.element.body.xpath(".//w:instrText/text()")
    first_mentions = first_mentions_are_valid(scope)
    unknown_acronyms = unregistered_acronym_candidates(scope)
    expected_acronyms = [entry.code for entry in used_acronyms(visible)]
    listed_acronyms = [
        p.split(" — ", 1)[0] for p in paragraphs[
            paragraphs.index("Lista de siglas y abreviaturas") + 1:paragraphs.index("1. Introducción")
        ] if " — " in p
    ]
    result_tables = {original: assets[RESULTS_LABELS[original]][1]
                     for original in ("Tabla 1", "Tabla A1", "Tabla 12", "Tabla C1")
                     if RESULTS_LABELS[original] in assets}
    simapro_mentions = [p for p in paragraphs if "simapro" in p.casefold()]
    expected_conclusions = [text for _, _, _, text in conclusions_source.m3_conclusions()]
    entries = read_reference_registry()
    active = visible_reference_entries(entries)
    expected_references = [entry["reference"].replace("*", "")
                           for entry in sorted(active, key=reference_sort_key)]
    references = [p.text for p in document.paragraphs if p.style.name == "Referencia bibliográfica"]
    missing_citations = uncited_references(references, visible)
    justification = section_text(paragraphs, "1.1")
    framework = section_text(paragraphs, "2.3")
    ammonia = section_text(paragraphs, "2.4.2")
    background = section_text(paragraphs, "2.6")
    contrast = section_text(paragraphs, "4.20")
    sensitivity = section_text(paragraphs, "4.21")
    consistency = section_text(paragraphs, "2.1")
    loads = section_text(paragraphs, "6.2.1")
    scientific_markers = (
        "1 kg de estiércol fresco manejado", "47,5 %", "35,8 %", "56,1 %", "95,8 %",
        "2,638 %", "38 %", "39,43 mg", "0,005", "BI31 y BI32",
        "hora exacta de retiro del horno no quedó registrada", "rebalse extraordinario",
        "M2 y M3", "especiación de M1",
    )
    equations = [p for p in document.paragraphs
                 if p._p.xpath("./m:oMath") and re.fullmatch(r"\(\d+\)", p.text.strip())]
    math_definitions = [p for p in document.paragraphs if p.text.startswith("Donde:")]
    table_labels = [label for label in labels if label.startswith("Tabla")]
    figure_labels = [label for label in labels if label.startswith("Figura")]
    intro_failures = []
    for i, p in enumerate(document.paragraphs):
        if p.style.name == "Rótulo académico":
            # Algunas llamadas introducen el objeto más de un párrafo antes de mostrarlo.
            if not any(re.search(rf"\b{re.escape(p.text)}\b", previous) for previous in paragraphs[:i]):
                intro_failures.append(p.text)
    checks = {
        "Paquete Word íntegro y versión académica M3": intact and document.core_properties.version == "M3"
            and VERSION_LABEL in paragraphs,
        "Portada con comité del MASTER y objetivos literales": all(
            f"{name}\n{role}" in paragraphs for name, role in committee_from_master(Document(master))
        ) and all(paragraphs.count(objective) == 1 for objective in conclusions_source.M3_OBJECTIVES.values()),
        "Contenido nativo, automático y con hipervínculos": toc == [TOC_INSTRUCTION]
            and document.settings.element.xpath("./w:updateFields/@w:val") == ["true"],
        "Paginación continua y portada sin número": document.sections[0].different_first_page_header_footer
            and not document.sections[0].first_page_footer._element.xpath(".//w:instrText")
            and all(s.footer._element.xpath(".//w:instrText/text()") == [" PAGE "] for s in document.sections)
            and not document.element.body.xpath(".//w:pgNumType/@w:start")
            and [s.orientation for s in document.sections] == [WD_ORIENT.PORTRAIT, WD_ORIENT.LANDSCAPE, WD_ORIENT.PORTRAIT],
        "Capítulos, apéndices y llamados completos": all(paragraphs.count(heading) == 1 for heading in EXPECTED_HEADINGS)
            and appendix_letters == list("ABCDEFGHI")
            and all(re.search(rf"\bApéndice {letter}\b", "\n".join(paragraphs[:paragraphs.index("Apéndices")]))
                    for letter in appendix_letters),
        "Material de ambos capítulos conservado con exactitud en tablas, imágenes y ecuaciones":
            validate_chapter_assets(assets, chapters),
        "Tablas nativas, numeración única, encabezados repetibles y bordes horizontales":
            tables["one_caption_per_table"] and not any(v for k, v in tables.items() if k != "one_caption_per_table")
            and table_labels == [f"Tabla {n}" for n in range(1, 32)]
            and results_validation.table_headers_bold(xml) and results_validation.tables_horizontal_only(xml)
            and all(table._tbl.xpath("./w:tr[1]/w:trPr/w:tblHeader") for table in document.tables),
        "Figuras con numeración única y títulos arriba":
            figures["captions_above_images"] and figures["images_have_caption"] and not figures["duplicate_captions"]
            and figure_labels == [f"Figura {n}" for n in range(1, 8)],
        "Tablas y figuras introducidas en prosa": not intro_failures,
        "Ecuaciones editables, numeradas y acompañadas de definiciones":
            [p.text.strip() for p in equations] == [f"({n})" for n in range(1, 28)]
            and all(p.paragraph_format.keep_with_next for p in equations)
            and len(math_definitions) == 27 and all(p._p.xpath("./m:oMath") for p in math_definitions),
        "Encabezados, títulos y rótulos en negro": results_validation.heading_and_caption_colors_black(path),
        "Lista de siglas y primeras apariciones": listed_acronyms == expected_acronyms
            and len(listed_acronyms) == len(set(listed_acronyms)) and first_mentions and not unknown_acronyms,
        "Bibliografía consolidada en orden alfabético sin entradas duplicadas":
            len(set(expected_references)) == len(expected_references)
            and references == expected_references,
        "Cada referencia visible tiene cita de autor y año en el texto, tablas o apéndices":
            not missing_citations,
        "Sin citas de entradas candidatas fuera de la bibliografía":
            all(uncited_references([entry["reference"]], visible)
                for entry in entries if entry["key"] in INTERNAL_CANDIDATE_REFERENCE_KEYS),
        "Autoría del informe EPA de 2006 y alcance del ACV en 2.3":
            framework.count("Scientific Applications International Corporation, 2006") == 2
            and any(ref.startswith("Scientific Applications International Corporation. (2006).")
                    and "EPA/600/R-06/060" in ref for ref in references)
            and not re.search(r"Curran(?:, | \()2006", visible)
            and "Macktoobian" not in framework
            and all(term in framework for term in (
                "Curran, 2013", "1 kg de estiércol fresco manejado", "modelos de caracterización",
                "evaluación del impacto del ciclo de vida (EICV)", "análisis probabilístico",
                "variaciones determinísticas", "sección 4.21",
            )),
        "Fuentes sobre volatilización y deposición en 2.4.2":
            all(term in ammonia for term in ("Monteny y Erisman, 1998", "Asman et al., 1998",
                "deposición seca de NH₃", "deposición húmeda de amonio", "NH₃-N y NOₓ-N", "EF₄"))
            and any(ref.startswith("Asman, W. A. H.,") for ref in references),
        "Tratamientos y diferencias por tonelada de entrada en 2.6":
            all(term in background for term in (
                "Komakech et al. (2015)", "una tonelada de residuo biodegradable libre de impurezas",
                "lombricompostaje menos DA", "+104,0 kWh/t en uso neto de energía",
                "+28,6 kg CO₂-eq/t en potencial de calentamiento global",
                "+126,4 g PO₄³⁻-eq/t en eutrofización", "pérdidas elevadas de metano",
                "implementar el compostaje y su menor impacto climático frente al depósito en vertedero",
            )),
        "Unidades de producto y límites de comparación en 2.6":
            all(term in background for term in (
                "Macktoobian (2024) evaluó la producción de 1 kg de lombricompost",
                "planta de biogás", "el cálculo omitió los transportes", "0,10999 kg CO₂-eq",
                "una tonelada de acondicionador de suelo producido y envasado",
                "397 kg CO₂-eq menor que el de la alternativa con turba",
                "165 kg CO₂-eq menor que el de la alternativa que destinó el biogás a producir biometano",
                "manejo de 1 kg de estiércol fresco en Turrialba", "créditos por sustitución",
            )) and any(run.text == "Eudrilus eugeniae" and run.italic
                       for p in document.paragraphs if "Eudrilus" in p.text for run in p.runs),
        "Justificación con fuentes y ámbitos diferenciados":
            all(term in justification for term in (
                "Ministerio de Agricultura y Ganadería (MAG, 2018)", "Salazar Sperberg, 2012",
                "Barrantes Calderón (2019)", "Finca Santa Lucía de la Universidad Nacional",
                "Fernández Mora (2014)", "factura de fertilizantes químicos en las áreas con fertirriego",
                "aplicación en bandas", "únicamente fertilizante nitrogenado sintético",
                "midieron concentraciones de metano, óxido nitroso y amoníaco",
            )) and justification.count("MAG") == 1 and not any(term in justification for term in (
                "20 vacas", "500 kg", "vertederos", "escorrentía e infiltración",
            )),
        "Muestreo de gases en Uganda y estimación de factores":
            all(term in background for term in (
                "cada uno de los tres reactores", "09:00 y las 11:00, antes de la alimentación",
                "14:00 y las 17:00, después", "concentraciones de CH₄, N₂O y NH₃",
                "infirieron el caudal a partir del índice de respiración dinámica",
                "10,8 g de CH₄, 62,3 g de N₂O y 12,8 g de NH₃ por megagramo",
                "cuatro muestreos de un solo día", "semanas 4, 8 y 12",
            )) and "midieron una sola vez" not in background,
        "Figura 3 externa de Jjagwe y Figura 4 interna de muestreo":
            "figura 3 del artículo de Jjagwe et al. (2019, sección 3.3)" in contrast
            and "Figura 4" not in contrast and "40 mg N₂O/kg de materia seca" in contrast
            and "39,43 mg N₂O/kg de materia seca" in contrast
            and "secciones 4.20 y 6.1" in section_text(paragraphs, "2.6")
            and "La Figura 4 ilustra elementos representativos de la toma" in section_text(paragraphs, "4.9"),
        "Desarrollo único de NRCS y consistencias del capítulo de 2013":
            consistency.count("Servicio de Conservación de Recursos Naturales") == 1
            and consistency.count("NRCS") == consistency.count("por sus siglas en inglés") == 1
            and "2013, apartado 651.1101" in consistency and "cuatro consistencias" in consistency,
        "Sustento de sensibilidad y estabilidad de conclusiones en 4.21":
            "ISO 14040 (International Organization for Standardization, 2006a)" in framework
            and "International Organization for Standardization, 2006b" in framework
            and "European Commission, 2010, apartado 9.3.3 y anexo 16" in framework
            and all(term in sensitivity for term in (
                "ISO 14044:2006", "International Organization for Standardization, 2006b",
                "ILCD", "European Commission, 2010, apartado 9.3.3, p. 295",
                "estabilidad de las conclusiones", "individuales y conjuntas", "diagnóstico sin cierre",
            )),
        "Medias integradas y datos electrónicos de campaña diferenciados en 6.2.1":
            all(term in loads for term in ("Tablas 1 y 20 presentan medias integradas",
                "medias sin redondear", "Tabla 29 impresa por sí sola", "descargas anuales quedaron sin medición")),
        "Narrativa de M3 y atribución climática cotejada con inventario e impactos":
            all(term in visible for term in scientific_markers)
            and results_validation.validate_climate_attribution(paragraphs),
        "Contraste de N líquido cotejado con medias, masas y transferencias vigentes":
            len(result_tables) == 4 and results_validation.validate_liquid_loads(result_tables, paragraphs),
        "Cuatro conclusiones trazadas a OG, OE1 y OE2 y recomendaciones conservadas": all(
            paragraphs.count(text) == 1 for text in expected_conclusions
            + [text for _, text in conclusions_source.RECOMMENDATIONS]),
        "SimaPro limitado a M1–M2 y control interno de M3 documentado":
            simapro_mentions == [SIMAPRO_SCOPE],
        "Sin cifras históricas de comparación, etiquetas internas ni unidades corruptas":
            not find_campaign_unit_corruptions(visible) and not re.search(
            r"PROVISIONAL|3[\u00a0 ]167,9045|26 h 20 min|SimaPro − Python|M3 no forma parte|"
            r"\b(?:dry_lot|uncovered_anaerobic_lagoon|composting_invessel|modelo_calculo|sistema_manejo_ipcc|"
            r"n_ex_pct|n_ex_fraction|masa_total_kg_eq|processed|outputs|scripts|hardcodeado|auditado)\b|"
            r"\.csv\b|�|Ã[¡©³±]|\b(?:kg|L)/ano\b|\bEtapa[^\S\r\n]+[1-6][,.]\d+|"
            r"\bB2: Aplicación de purines en campos\b|(?<!\d)[−-]0(?:,0+)?(?:\s|$)",
            visible, re.IGNORECASE),
    }
    failures = [name for name, passed in checks.items() if not passed]
    if failures:
        raise RuntimeError(f"Falló la validación integral: {failures}. "
                           f"Rótulos sin llamada: {intro_failures}. Siglas sin clasificar: {list(unknown_acronyms)}. "
                           f"Sin cita: {missing_citations}.")
    return checks, assets


def main():
    protected = [get_reference_docx_path(ROOT), *(OUT_DIR / filename for filename, _ in CHAPTERS.values())]
    before = {path: sha256_file(path) for path in protected}
    try:
        master = validate_inputs()
        chapters = {name: Document(OUT_DIR / filename) for name, (filename, _) in CHAPTERS.items()}
        with TemporaryDirectory(prefix="tfg_integral_m3_") as folder:
            assets = Path(folder)
            candidate = assets / OUT_DOCX.name
            build_document(candidate, assets)
            checks, _ = validate_document(candidate, chapters, master)
            assert_reference_docx_intact(master, before[master])
            for path in protected[1:]:
                if sha256_file(path) != before[path]:
                    raise RuntimeError(f"El capítulo autónomo cambió durante el ensamblaje: {path.name}")
            # La edad del archivo ZIP no cambia el contenido ni la huella del Word.
            reproducible = assets / "publicacion.docx"
            with ZipFile(candidate) as source, ZipFile(reproducible, "w", ZIP_DEFLATED) as output:
                for name in source.namelist():
                    output.writestr(ZipInfo(name), source.read(name), compress_type=ZIP_DEFLATED)
            OUT_DOCX.write_bytes(reproducible.read_bytes())
        OUT_VALIDATION.write_text(
            "# Validación del manuscrito integral con M3\n\n"
            f"- Documento: [{INTEGRAL_FILENAME}]({INTEGRAL_FILENAME}).\n"
            f"- SHA-256: `{sha256_file(OUT_DOCX)}`.\n"
            "- Estado: versión con M3 en revisión académica.\n"
            "- Contraste externo en SimaPro con M1–M2 y control interno de caracterización con M3.\n\n"
            "## Controles estructurales y de contenido\n\n"
            + "".join(f"- {name}: Sí.\n" for name in checks)
            + "\n## DOCX de referencia y capítulos autónomos\n\n"
            + "".join(f"- `{path.relative_to(ROOT).as_posix()}`: `{digest}` antes y después.\n"
                      for path, digest in before.items()),
            encoding="utf-8",
        )
        write_document_index()
    finally:
        assert_reference_docx_intact(protected[0], before[protected[0]])
        for path in protected[1:]:
            if sha256_file(path) != before[path]:
                raise RuntimeError(f"El capítulo autónomo cambió durante el ensamblaje: {path.name}")
    print(f"Documento integral generado y validado: {OUT_DOCX.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
