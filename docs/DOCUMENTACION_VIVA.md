# Registro de documentación viva y generada

## Propósito

Este registro identifica la función, responsabilidad y disparador de revisión de
la documentación versionada del repositorio. Es un índice de orientación: no
duplica las reglas, decisiones ni resultados contenidos en cada fuente.
Representa el estado actual del repositorio y evoluciona con él: los documentos
pueden incorporarse, integrarse, reclasificarse o retirarse según cambien sus
funciones y responsabilidades.

Las categorías son:

- **A. Documento vivo canónico:** gobierna o describe el estado general vigente.
- **B. Documento especializado vivo:** describe un componente concreto.
- **C. Manifiesto generado:** lo escribe un generador o validador y debe corresponder a sus artefactos.
- **D. Revisión pendiente:** conserva información única que aún requiere una decisión y no se interpreta como estado vigente.

## Regla de mantenimiento

Todo documento versionado que describa el estado vigente de un componente debe
formar parte de la revisión de cierre cuando ese componente cambie. La selección
es contextual: este registro orienta la búsqueda, pero no sustituye la inspección
de referencias y documentación específica del componente afectado.

Los manifiestos generados se actualizan mediante su generador y se validan contra
los artefactos de la misma corrida. Una revisión puntual no se conserva como
auditoría histórica cuando sus hallazgos ya fueron resueltos y la información
permanente reside en su fuente responsable: Git permite recuperar ese estado si
fuera necesario. Si contiene una decisión todavía abierta, se mantiene solo
hasta resolverla y nunca se interpreta como fuente del estado vigente.

## Documentos vivos

| Documento | Función | Clasificación | Fuente responsable | Se revisa cuando cambia | Mantenimiento | Estado |
|---|---|---|---|---|---|---|
| `README.md` | Estado y ejecución del pipeline canónico | A | Pipeline vigente | Arquitectura, secuencia, fronteras, parámetros activos, outputs o validadores | Manual | Vigente |
| `AGENTS.md` | Reglas obligatorias para agentes | A | Gobernanza de agentes | Reglas operativas, académicas, documentales o de validación | Manual | Vigente |
| `CHATGPT_CODEX_WORKFLOW.md` | Coordinación Mateo–ChatGPT–Codex | A | Flujo de coordinación | Objetivos, cierre, reportes, Git o transiciones de contexto | Manual | Vigente |
| `DECISIONES_METODOLOGICAS_TFG.md` | Decisiones científicas aprobadas | A | Investigador | Metodología sustantiva, supuestos, sistemas IPCC o integración estadística aprobada | Manual, con aprobación | Vigente |
| `README_METODOLOGIA.md` | Explicación técnica detallada del método y pipeline | B | Implementación metodológica | Ingestión, integración, ecuaciones, parámetros, orden de ejecución o salidas | Manual | Vigente; ruta heredada de anualización por 3,5 días retirada |
| `DICCIONARIO_TRAZABILIDAD_VARIABLES.md` | Mapa de variables, taxonomía académica de procedencia y tratamiento, fuentes, fórmulas y salidas | B | Capas de datos y cálculo | Variables, unidades, clasificación de procedencia, tratamiento, fuentes canónicas, fórmulas o consumidores | Manual | Vigente; incluye trazabilidad física, temporal y de procedencia de A1–B2 |
| `docs/REGLAS_FORMATO_WORD.md` | Especificación de documentos Word y política de precisión numérica científica | B | Generadores, utilidad compartida de presentación y validación documental | Formato, nomenclatura, cifras significativas, redondeo, captions, ecuaciones o validadores Word | Manual | Vigente |
| `docs/PLAN_CIERRE_TFG.md` | Roadmap operativo de cierre y transición de provisional a definitivo | B | Estado académico y dependencias de cierre | Unidad activa, dependencia principal, hitos o condiciones de cierre | Manual | Vigente |
| `docs/CONTRATO_EXPERIMENTAL_M3.md` | Diseño, checklist, trazabilidad física y criterios de completitud para ejecutar e incorporar M3 | B | Pipeline canónico, evidencia M1/M2 y decisiones metodológicas vigentes | Diseño de M3, métodos, identificadores, fuentes esperadas, ingestión o criterios de incorporación | Manual; antes y después de ejecutar M3 | Vigente como diseño, checklist histórico y contrato de completitud; M3 integrado y promovido al ACV |
| `docs/PROTOCOLO_QA_QC_SIMAPRO_EF31.md` | Metodología, alcance, registro presencial y comparación Python–SimaPro de EF 3.1 | B | Factores e inventario elemental activos, decisiones EF/IMN y evidencia presencial | Factores, identidades de flujo, versión EF, arquitectura IMN, protocolo o resultados de la verificación | Manual; insumos numéricos generados | Vigente; evidencia externa M1–M2 y control interno de subtotales M3 |
| `docs/REFERENCIAS_TFG.md` | Registro bibliográfico integral mínimo | B | Referencias utilizadas y candidatas del TFG | Citas, capítulos, metodología, fuentes o estado de verificación | Manual | Vigente; verificación bibliográfica final pendiente |
| `Academic_documents/registro_evidencia_experimental_primaria.md` | Registro factual del muestreo, operación observada y procedimientos experimentales ejecutados | B | Confirmaciones del investigador y evidencia primaria de campo/laboratorio | Se incorpora una jornada, se confirma o corrige un procedimiento, o cambia una incertidumbre experimental | Manual, con contraste contra fuentes primarias | Vigente. Incluye el cierre de elegibilidad M3-04B y la confirmación retrospectiva del lavado y del rebalse extraordinario de purines M2 |
| `docs/DOCUMENTACION_VIVA.md` | Índice de responsabilidad documental | A | Gobernanza documental | Se crea, retira, reclasifica o cambia de responsable un documento relevante | Manual | Vigente |

## Manifiestos y reportes generados

| Documento | Función | Fuente responsable | Se regenera cuando cambia | Estado |
|---|---|---|---|---|
| `auditoria_integracion_estadistica_interjornada.md` | Reporte de integración experimental definitiva M1–M3 | `scripts/build_sampling_integration.py` | Ingestión, reglas o datos integrados | Generado |
| `outputs/graficos_tesis/README_GRAFICOS.md` | Manifiesto de figuras y tablas fuente | `scripts/generate_thesis_graphics.py` | Figuras, tablas fuente o asignación documental | Generado y sujeto a validación contra outputs |
| `outputs/tablas_tesis/resumen_resultados_para_redaccion.md` | Vistas de caracterización, balances, impactos y sensibilidades para la redacción | `scripts/generate_thesis_tables.py` y `scripts/thesis_sensitivity_presentation.py` | Integración, ACV o sensibilidades vigentes | Generado y cotejado con la corrida M3 |
| `outputs/tablas_tesis/tabla_12_caracterizacion_por_campana.csv` y `outputs/tablas_tesis/tabla_13_transformacion_masa.csv` | Dispersión intrajornada, recuentos por determinación y factores por campaña con su integración | `scripts/generate_thesis_tables.py` | Resumen intrajornada, elegibilidad o integración de masa | Generados a partir de las fuentes experimentales canónicas |
| `outputs/tablas_tesis/tabla_14_balance_n_tan.csv` y `outputs/tablas_tesis/tabla_15_recursos_operativos.csv` | Presentación tabular del balance productivo de N y del inventario operativo | `scripts/generate_thesis_tables.py` | Balance de N/TAN o inventario de recursos | Generados desde las salidas del ACV vigente |
| `outputs/tablas_tesis/tabla_10_procedencia_datos_icv.csv` | Matriz académica por familias sobre procedencia, tratamiento, fuente concreta y uso metodológico de los datos del ICV | `scripts/inventory_data_provenance.py`; `scripts/generate_thesis_tables.py` | Fuentes experimentales, operativas, bibliográficas, factores, convenciones o reglas de clasificación | Generado y validado contra fuentes vigentes |
| `outputs/tablas_tesis/tabla_11_trazabilidad_metodologica_a1_b2.csv` | Matriz académica por etapa que relaciona fenómeno, ecuación vigente, actividad, factor, procedencia, fuente y uso posterior | `scripts/methodological_traceability.py`; `scripts/generate_thesis_tables.py` | Ecuaciones productivas, fuentes responsables, factores, datos de actividad o arquitectura inventario–caracterización | Generado desde fuentes vigentes; no recalcula el modelo científico |
| `outputs/documentos_tfg/README_DOCUMENTOS_GENERADOS.md` | Estado de los capítulos autónomos y del manuscrito integral | `scripts/m3_document_validation.py` con los productores M3 | Transición de capítulos, manuscrito, figuras o formato | Generado con estado por producto |
| `outputs/documentos_tfg/reporte_validacion_documentos.md` | Validación técnica de los capítulos autónomos M3 | `scripts/m3_document_validation.py` con los productores de los capítulos M3 | Capítulos, insumos o reglas documentales | Generado con controles por capítulo |
| `outputs/documentos_tfg/reporte_validacion_documento_integral.md` | Validación del manuscrito integral con M3 | `scripts/generate_integral_tfg_docx.py` | Ensamblador, capítulos aprobados, MASTER, referencias, tablas, figuras o estructura integral | Generado |
| `outputs/documentos_tfg/reporte_formato_master.md` | Perfil aplicado desde el MASTER | `scripts/generate_results_docx.py` | Formato o generadores Word | Histórico M1–M2 |
| `outputs/documentos_tfg/reporte_relacion_apendices.md` | Relación entre prosa y apéndices | `scripts/generate_results_docx.py` | Contenido o estructura de documentos | Histórico M1–M2 |
| `outputs/documentos_tfg/reporte_referencias_factores.md` | Trazabilidad de factores citados | `scripts/generate_results_docx.py` | Factores, referencias o documentos | Histórico M1–M2 |
| `outputs/documentos_tfg/reporte_validacion_provisional_m1_m2.md` | Evidencia de la validación académica provisional | Generador histórico recuperable desde Git | Solo corresponde al manuscrito M1–M2 | Histórico; permanece íntegro hasta la actualización académica |
| `outputs/documentos_tfg/trazabilidad_conclusiones_tfg.md` | Matriz de conclusiones y objetivos | `scripts/generate_conclusions_docx.py` | Conclusiones, objetivos o resultados | Generado |
| `outputs/qa_qc_simapro_ef31/MANIFIESTO_QA_QC.md` | Estado, exclusiones y huellas de los insumos reproducibles para verificación externa EF 3.1 | `scripts/generate_simapro_ef31_qa.py` | Factores EF 3.1, inventario foreground o impactos canónicos | Generado; independiente de la evidencia histórica presencial |
| `outputs/sensibilidad_acv/README.md` | Alcance, parámetros, vigencia y productos de la sensibilidad climática y de eutrofización | `scripts/generate_acv_sensitivity.py` | Inventario, impactos, parámetros explorados o comprobación de vigencia | Generado con la corrida definitiva M3 y el lavado consolidado |

Los manifiestos generados no deben corregirse manualmente cuando la corrección
pueda aplicarse en su generador. Deben pertenecer a la misma corrida que los
outputs que describen.

## Componentes productivos y de QA/QC vigentes

- `scripts/acv_experimental_inputs.py` verifica la vigencia y compatibilidad de
  las entradas de la promoción. `scripts/validate_acv_outputs.py` valida el
  inventario e impactos de la corrida M3. `scripts/validate_academic_consistency.py`
  comprueba tablas y gráficos M3, referencias de sus manifiestos y vigencia
  de las sensibilidades. La validación de dominancia en las conclusiones usa
  los impactos vigentes por etapa. Desde la raíz se ejecutan
  `python scripts/generate_results_docx.py` y
  `python scripts/generate_conclusions_docx.py` para los capítulos autónomos.
  Los productores verifican cada Word candidato antes de guardarlo y actualizan
  el manifiesto y el reporte compartidos. El control de resultados coteja en el
  Word el desglose climático de N₂O, el aporte neto de CH₄ a la brecha y la
  conversión de N líquido a cargas a partir de las medias de cálculo.
  El productor de metodología valida
  además, por regeneración temporal, las tablas que consume y verifica que
  las fotografías se compongan a partir de los originales protegidos.

- `scripts/scientific_numeric_presentation.py`: única utilidad compartida para
  convertir magnitudes canónicas en cifras visibles. Implementa la política
  editorial contextual de cifras significativas, posición decimal, notación
  científica, signo y separadores del español; no participa en los cálculos ni
  modifica archivos canónicos.

- `scripts/reactive_n_ledger.py` y
  `processed/reactive_n_ledger_parameters.csv`: implementación y parámetros
  responsables del ledger productivo de N total y TAN. El orquestador genera
  `processed/reactive_n_ledger.csv` antes de ejecutar las seis etapas. En A4/B2
  distingue el N retornado según EMEP (N aplicado menos NH3-N) del N residual
  contable del suelo después de todas las pérdidas directas modeladas.
- `scripts/reactive_n_ledger_audit.py` y `outputs/auditoria_n_reactivo/`:
  consumidor QA/QC del módulo canónico. Conserva benchmarks de masa,
  concentración y sensibilidad sin duplicar ecuaciones ni constituir una
  segunda fuente de verdad.
- `scripts/methodological_traceability.py`: capa semántica responsable de las
  vistas resumida y detallada A1–B2. Lee y valida fuentes canónicas, reutiliza la
  taxonomía de procedencia y no implementa ecuaciones físicas ni recalcula
  resultados.
- `scripts/generate_acv_sensitivity.py` consume las interfaces productivas de
  CH₄, inventario operativo y caracterización EF 3.1. Reproduce la corrida
  central y evalúa en memoria MCF, B₀, su exploración conjunta y el bombeo.
  Genera las tablas, la figura y el registro de huellas. La comprobación de
  vigencia coteja entradas, código y productos antes de consumir la sensibilidad.
  La opción `--nitrogeno` delega el bloque de eutrofización al módulo
  `scripts/generate_nitrogen_sensitivity.py`, que reutiliza el cálculo de masas,
  el ledger, las emisiones y la caracterización. Sus huellas enlazan además las
  fuentes de las perturbaciones y se comprueban con `--verificar-nitrogeno`.

Estos componentes describen el estado vigente y no constituyen decisiones
pendientes. Cuando una auditoría puntual quede resuelta, su resultado permanente
debe incorporarse en la fuente responsable y la auditoría debe retirarse, sin
crear una carpeta histórica por defecto.

## Selección contextual al cierre

La revisión no parte de una lista fija idéntica para todas las tareas:

- Un cambio metodológico importante exige revisar las decisiones metodológicas,
  la documentación especializada, la configuración y ejecución del pipeline,
  la trazabilidad y los manifiestos o productos regenerados afectados.
- Un cambio exclusivo de generación de figuras exige revisar el generador, el
  manifiesto de gráficos y las reglas documentales aplicables, pero no modifica
  por sí mismo las decisiones metodológicas.

ChatGPT identifica el conjunto documental afectado durante la revisión de
cierre. Codex inspecciona los documentos indicados en el prompt, comprueba sus
referencias inmediatas y reporta cualquier documento adicional que resulte
afectado o potencialmente obsoleto.

## Responsabilidades de recursos operativos IMN

La sección 15 de `DECISIONES_METODOLOGICAS_TFG.md` gobierna el régimen central
de lavado y la selección temporal y sectorial de los factores. El volumen diario
procede de la publicación y la frecuencia diaria de bombeo se parametriza
independientemente del vaciado. `processed/acv_factores_imn_recursos_operativos.csv` es la fuente
manual de factores nacionales por actividad; la tabla EF sigue siendo exclusiva
de caracterización. `scripts/imn_operational_factors.py` valida metadatos y
convierte emisiones físicas dentro del generador operativo existente. LCIA,
tablas, gráficos y documentos consumen sus salidas; no hay otro pipeline.
Al cambiar esta capa se revisan README, metodología, diccionario, generadores
académicos, validación EF/IMN y validación integral. La tabla de supuestos 00
queda a cargo de `scripts/generate_thesis_tables.py`; no se mantiene manualmente.

## Responsabilidad del QA/QC Python–SimaPro

`docs/PROTOCOLO_QA_QC_SIMAPRO_EF31.md` conserva la metodología permanente y
separa la preparación reproducible de la evidencia presencial fechada. El generador
`scripts/generate_simapro_ef31_qa.py` deriva casos unitarios, cantidades reales y
subtotales desde las fuentes canónicas; sus archivos en
`outputs/qa_qc_simapro_ef31/` no son una segunda fuente de verdad. La plantilla
generada permanece vacía y regenerable, y su manifiesto describe solo esos
insumos. La sesión PROVISIONAL M1–M2 del 2026-10-07 se conserva en una carpeta
de evidencia y un registro separados; `scripts/validate_simapro_session_evidence.py`
comprueba por solicitud explícita el inventario y las huellas de cualquier
carpeta de sesión, sin convertirla en dependencia del generador. Los resultados
no se reimportan a Python. El registro agregado fechado conserva únicamente las
seis observaciones de SimaPro respaldadas por los PDF de la sesión M1–M2. El
integral M3 documenta el contraste histórico y el control interno. La prueba
en `tests/test_simapro_ef31_qa.py` utiliza los factores observados para cotejar
en memoria los subtotales canónicos de M3. Los registros históricos permanecen
fuera del cálculo productivo. Un cambio material del método, algoritmo,
factores, unidades o correspondencias exige reevaluar la aplicabilidad del
contraste externo.
